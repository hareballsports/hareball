/* Hareball conference standings with the Big Ten's official tiebreakers (also the stand-in for
   conferences whose own rules haven't been added yet).
   This is a line-for-line copy of hareball/standings.py (the Python version the data job uses),
   so scenario picks on the website are ordered exactly like the real standings.
   The two are tested against each other on thousands of random seasons (tests/standings_check.py).

   Steps for teams tied on conference winning percentage:
     1. head-to-head among the tied teams
     2. walk down the standings from the top: record vs each team (or tied group)
     3. record vs Division I opponents
     4. NCAA NET (only if a rank file is added by hand); otherwise Hareball rating, flagged as unofficial */
(function () {
  'use strict';
  const RATING_NOTE = 'ordered by Hareball rating (the official tiebreaker is the NCAA NET)';
  const DRAW_NOTE = 'ordered by Hareball rating (the official tiebreaker is a coin flip or drawing)';
  const STANDIN_NOTE = "ordered by Hareball rating (this conference's official tiebreakers haven't been added yet)";
  const LAST_NOTES = {net: RATING_NOTE, draw: DRAW_NOTE, standin: STANDIN_NOTE};

  // Winning percentages are compared exactly as fractions: [wins, games]
  const pct = (w, l) => (w + l ? [w, w + l] : null);
  const cmp = (a, b) => a[0] * b[1] - b[0] * a[1];      // > 0 when a is better
  const rec = (w, l) => `${w}-${l}`;
  // Winning percentage where a perfect record with more wins is better (2-0 beats 1-0)
  const perfectPct = (w, l) => (l === 0 ? [1000 + w, 1000] : [w, w + l]);
  const byStr = (a, b) => (a < b ? -1 : a > b ? 1 : 0);   // same order as Python's sorted()

  function Standings(d) {
    // d: {members, names, wins, losses, h2h: {"a|b": [w, l]}, d1, overall, net, ratings, restartTwo}
    this.members = d.members.slice();
    this.names = d.names || {};
    this.wins = Object.assign({}, d.wins);
    this.losses = Object.assign({}, d.losses);
    this.h2h = {};
    for (const k in d.h2h) this.h2h[k] = d.h2h[k].slice();
    this.d1 = {}; this.overall = {};
    for (const t of this.members) {
      this.d1[t] = (d.d1[t] || [0, 0]).slice();
      this.overall[t] = (d.overall[t] || [0, 0]).slice();
    }
    this.net = d.net || {};
    this.ratings = d.ratings || {};
    this.restartTwo = !!d.restartTwo;
    // Other conferences' rules (see standings.py): restart at head-to-head after any split,
    // skip the Division I step, and the last resort (NET or a coin flip / drawing)
    this.restartAlways = !!d.restartAlways;
    this.useD1 = d.useD1 !== false;
    this.lastResort = d.lastResort || 'net';
    // Big 12: head-to-head restarts for groups it leaves tied; conference road record steps
    this.h2hRestart = !!d.h2hRestart;
    this.roadSteps = !!d.roadSteps;
    // SEC: walk down the seeds above one team at a time (ties above already broken)
    this.seedWalk = !!d.seedWalk;
    // American: unequal-games rules in the walk down the standings; Pac-12: road record only (no road walk)
    this.unequalGames = !!d.unequalGames;
    this.roadWalk = d.roadWalk !== false;
    // Missouri Valley: no walk down the standings, uneven mini round-robins; Sun Belt: one seed at a
    // time, skip head-to-head when two tied teams never met; Big West: walk only past teams every tied
    // team played equally often (see standings.py)
    this.noWalk = !!d.noWalk;
    this.evenPool = !!d.evenPool;
    this.oneAtATime = !!d.oneAtATime;
    this.h2hAllPairs = !!d.h2hAllPairs;
    this.equalGamesStop = !!d.equalGamesStop;
    // SoCon: split lower tied groups by their own head-to-head before the walk (see standings.py)
    this.belowH2h = !!d.belowH2h;
    // Teams barred from the conference tournament: listed after every eligible team (see standings.py)
    this.ineligible = new Set(d.ineligible || []);
    // SWAC: point differential among teams head-to-head leaves level, once all those games have
    // final scores (picked games have none, so they skip it; see standings.py)
    this.h2hMargin = !!d.h2hMargin;
    this.margin = {};
    for (const k in (d.margin || {})) this.margin[k] = d.margin[k].slice();
    this.road = {}; this.roadH2h = {};
    for (const t of this.members) this.road[t] = ((d.road || {})[t] || [0, 0]).slice();
    for (const k in (d.roadH2h || {})) this.roadH2h[k] = d.roadH2h[k].slice();
    this.withNotes = true;
    this.notes = {};
    this.unresolved = new Set();
  }

  Standings.prototype = {
    name(t) { return this.names[t] || t; },
    clone() { return new Standings(this); },
    /* Add conference results [[winner, loser, home], ...] (home: the home team's id, or null on a
       neutral court); each also counts as a D-I game. */
    withResults(results) {
      const c = this.clone();
      c.withNotes = this.withNotes;
      for (const [w, l, home] of results) {
        if (home === w || home === l) {
          const away = home === w ? l : w;
          c.road[away][away === w ? 0 : 1]++;
          (c.roadH2h[away + '|' + home] = c.roadH2h[away + '|' + home] || [0, 0])[away === w ? 0 : 1]++;
        }
        c.wins[w]++; c.losses[l]++;
        (c.h2h[w + '|' + l] = c.h2h[w + '|' + l] || [0, 0])[0]++;
        (c.h2h[l + '|' + w] = c.h2h[l + '|' + w] || [0, 0])[1]++;
        c.d1[w][0]++; c.d1[l][1]++;
        c.overall[w][0]++; c.overall[l][1]++;
      }
      return c;
    },
    confPct(t) { return pct(this.wins[t], this.losses[t]) || [1, 2]; },  // 0-0 sorts with .500 teams
    recordVs(t, opponents) {
      let w = 0, l = 0;
      for (const o of opponents) {
        if (o === t) continue;
        const r = this.h2h[t + '|' + o];
        if (r) { w += r[0]; l += r[1]; }
      }
      return [w, l];
    },
    roadVs(t, opponents) {
      let w = 0, l = 0;
      for (const o of opponents) {
        const r = this.roadH2h[t + '|' + o];
        if (r) { w += r[0]; l += r[1]; }
      }
      return [w, l];
    },
    unitName(unit) {
      const names = [...unit].map(t => this.name(t)).sort(byStr);
      return names.length === 1 ? names[0] : 'the tied group of ' + names.join(', ');
    },
    /* A tied group split by head-to-head pct among its own teams (whole if two never met). */
    splitH2h(grp) {
      const games = (a, b) => { const r = this.h2h[a + '|' + b] || [0, 0]; return r[0] + r[1]; };
      if (grp.length < 2 || grp.some(a => grp.some(b => a !== b && games(a, b) === 0))) return [grp.slice()];
      const h2hPct = t => {
        let w = 0, l = 0;
        for (const o of grp) if (o !== t) { const r = this.h2h[t + '|' + o] || [0, 0]; w += r[0]; l += r[1]; }
        return pct(w, l);
      };
      return this.partition(grp, h2hPct);
    },

    /* Split teams into groups with equal value, best first; teams inside a group by id. */
    partition(teams, key) {
      const vals = teams.map(t => ({t, v: key(t)}));
      vals.sort((a, b) => cmp(b.v, a.v));
      const groups = [];
      for (const x of vals) {
        const g = groups[groups.length - 1];
        if (g && cmp(g.v, x.v) === 0) g.teams.push(x.t);
        else groups.push({v: x.v, teams: [x.t]});
      }
      return groups.map(g => g.teams.sort(byStr));
    },
    addNote(t, text) {
      if (!this.withNotes) return;
      this.notes[t] = (this.notes[t] ? this.notes[t] + '; ' : '') + text;
    },

    order() {
      const result = this.orderAll();
      this.places = result.slice();   // every team by record and tiebreakers (where the site lists them)
      if (!this.ineligible.size) return result;
      for (const t of result) if (this.ineligible.has(t)) this.addNote(t, 'Not eligible for the conference tournament');
      return result.filter(t => !this.ineligible.has(t)).concat(result.filter(t => this.ineligible.has(t)));
    },

    orderAll() {
      this.notes = {};
      this.members.forEach(t => { this.notes[t] = ''; });
      this.unresolved = new Set();
      if (!this.members.some(t => this.wins[t] || this.losses[t])) {
        return this.members.slice().sort((a, b) => byStr(this.name(a), this.name(b)));
      }
      const groups = this.partition(this.members, t => this.confPct(t));
      const result = [];
      groups.forEach((grp, i) => {
        if (grp.length === 1) { result.push(grp[0]); return; }
        const w = this.wins[grp[0]], l = this.losses[grp[0]];
        for (const t of grp) {
          const others = grp.filter(o => o !== t).map(o => this.name(o)).sort(byStr).join(', ');
          this.addNote(t, `Tied at ${rec(w, l)} with ${others}`);
        }
        const above = this.seedWalk ? result.map(x => new Set([x])) : groups.slice(0, i).map(g => new Set(g));
        let below = groups.slice(i + 1).map(g => new Set(g));
        if (this.belowH2h) below = groups.slice(i + 1).flatMap(g => this.splitH2h(g)).map(p => new Set(p));
        if (this.oneAtATime && grp.length > 2) result.push(...this.oneAtATimeBrk(grp, above, below));
        else result.push(...this.brk(grp, above, below, 1, 0));
      });
      return result;
    },

    /* Settle only the highest seed of the tied group, remove it, and start over with the rest. */
    oneAtATimeBrk(tied, above, below) {
      const placed = [], rest = tied.slice().sort(byStr);
      const ab = () => above.concat(placed.map(x => new Set([x])));
      while (rest.length > 2) {
        const notes = Object.assign({}, this.notes), unresolved = new Set(this.unresolved);
        const top = this.brk(rest, ab(), below, 1, 0)[0];
        const topNote = this.notes[top], topFlag = this.unresolved.has(top);
        this.notes = notes; this.unresolved = unresolved;
        this.notes[top] = topNote;
        if (topFlag) this.unresolved.add(top);
        placed.push(top);
        rest.splice(rest.indexOf(top), 1);
      }
      return placed.concat(this.brk(rest, ab(), below, 1, 0));
    },

    /* SWAC: point differential in the games among teams head-to-head left level; skipped unless every
       one of those games has a final score. */
    marginStep(tied, above, below) {
      const m = (a, b) => this.margin[a + '|' + b] || [0, 0];
      if (tied.some(a => tied.some(b => a !== b && m(a, b)[1] !== this.games(a, b)))) return this.brk(tied, above, below, 2, 0);
      const diff = {};
      tied.forEach(t => { diff[t] = tied.reduce((s, o) => s + (o === t ? 0 : m(t, o)[0]), 0); });
      const parts = this.partition(tied, t => [diff[t], 1]);
      if (parts.length === 1) return this.brk(tied, above, below, 2, 0);
      const out = [];
      parts.forEach((part, i) => {
        part.forEach(t => this.addNote(t, `point differential among tied teams ${diff[t] >= 0 ? '+' : ''}${diff[t]}`));
        if (part.length === 1) out.push(part[0]);
        else {
          const subAbove = above.concat(out.map(x => new Set([x])));
          const subBelow = parts.slice(i + 1).map(p => new Set(p)).concat(below);
          out.push(...this.brk(part, subAbove, subBelow, this.restartAlways ? 1 : 2, 0));
        }
      });
      return out;
    },

    games(a, b) {
      const r = this.h2h[a + '|' + b];
      return r ? r[0] + r[1] : 0;
    },

    /* Missouri Valley: uneven mini round-robin. A team that played every other tied team twice and won
       (lost) them all is pulled out on top (bottom); null when nobody is. */
    unevenPool(tied, recs) {
      const is = (t, wl) => tied.every(o => o === t || ((r => r && r[0] === wl[0] && r[1] === wl[1])(this.h2h[t + '|' + o])));
      const top = tied.filter(t => is(t, [2, 0])).sort(byStr);
      const bottom = tied.filter(t => is(t, [0, 2])).sort(byStr);
      const middle = tied.filter(t => !top.includes(t) && !bottom.includes(t)).sort(byStr);
      const parts = [top, middle, bottom].filter(p => p.length);
      if (parts.length === 1) return null;
      tied.forEach(t => this.addNote(t, `head-to-head among tied teams ${rec(...recs[t])}`));
      return parts;
    },

    brk(tied, above, below, step, walkFrom) {
      tied = tied.slice();
      if (tied.length === 1) return tied;

      if (step === 1) {
        const tiedSet = new Set(tied), recs = {};
        tied.forEach(t => { recs[t] = this.recordVs(t, tiedSet); });
        if (tied.some(t => recs[t][0] + recs[t][1] === 0)) return this.brk(tied, above, below, 2, 0);
        const pairs = [];
        tied.forEach(a => tied.forEach(b => { if (a < b) pairs.push(this.games(a, b)); }));
        if (this.h2hAllPairs && pairs.some(n => n === 0)) return this.brk(tied, above, below, 2, 0);
        if (this.evenPool && tied.length > 2 && new Set(pairs).size > 1) {
          const ps = this.unevenPool(tied, recs);
          if (!ps) return this.brk(tied, above, below, 4, 0);
          const out = [];
          for (const part of ps) out.push(...(part.length === 1 ? part : this.brk(part, above, below, 1, 0)));
          return out;
        }
        const parts = this.partition(tied, t => pct(...recs[t]));
        if (parts.length === 1) return this.h2hMargin ? this.marginStep(tied, above, below) : this.brk(tied, above, below, 2, 0);
        const out = [];
        parts.forEach((part, i) => {
          part.forEach(t => this.addNote(t, `head-to-head among tied teams ${rec(...recs[t])}`));
          if (part.length === 1) out.push(part[0]);
          else {
            const subAbove = above.concat(out.map(x => new Set([x])));
            const subBelow = parts.slice(i + 1).map(p => new Set(p)).concat(below);
            out.push(...this.brk(part, subAbove, subBelow, (this.restartAlways || (this.h2hRestart && part.length < tied.length)) ? 1 : 2, 0));
          }
        });
        return out;
      }

      if (step === 2 && this.unequalGames) return this.walkUnequal(tied, above, below);

      if (step === 2 && this.noWalk) return this.brk(tied, above, below, 3, 0);

      if (step === 2) {
        const stops = above.concat(below), tiedSet = new Set(tied);
        for (let si = walkFrom; si < stops.length; si++) {
          const unit = new Set([...stops[si]].filter(x => !tiedSet.has(x)));
          if (!unit.size) continue;
          const recs = {};
          tied.forEach(t => { recs[t] = this.recordVs(t, unit); });
          if (tied.some(t => recs[t][0] + recs[t][1] === 0)) continue;
          if (this.equalGamesStop && new Set(tied.map(t => recs[t][0] + recs[t][1])).size > 1) continue;
          const parts = this.partition(tied, t => pct(...recs[t]));
          if (parts.length === 1) continue;
          const out = [];
          for (const part of parts) {
            part.forEach(t => this.addNote(t, `record vs ${this.unitName(unit)} ${rec(...recs[t])}`));
            if (part.length === 1) out.push(part[0]);
            else if (this.restartAlways) out.push(...this.brk(part, above, below, 1, 0));
            else if (part.length === 2 && tied.length > 2 && this.restartTwo) out.push(...this.brk(part, above, below, 1, 0));
            else out.push(...this.brk(part, above, below, 2, si + 1));
          }
          return out;
        }
        return this.brk(tied, above, below, 3, 0);
      }

      if (step === 3 && this.roadSteps) {
        const nxt = this.roadWalk ? 35 : 4;
        const parts = this.partition(tied, t => pct(...this.road[t]) || [0, 1]);
        if (parts.length === 1) return this.brk(tied, above, below, nxt, 0);
        const out = [];
        for (const part of parts) {
          part.forEach(t => this.addNote(t, `conference road record ${rec(...this.road[t])}`));
          if (part.length === 1) out.push(part[0]);
          else if (part.length === 2 && tied.length > 2 && this.restartTwo) out.push(...this.brk(part, above, below, 1, 0));
          else out.push(...this.brk(part, above, below, nxt, 0));
        }
        return out;
      }

      if (step === 35) {   // road record against the standings, top down
        const stops = above.concat(below), tiedSet = new Set(tied);
        for (let si = walkFrom; si < stops.length; si++) {
          const unit = new Set([...stops[si]].filter(x => !tiedSet.has(x)));
          if (!unit.size) continue;
          const recs = {};
          tied.forEach(t => { recs[t] = this.roadVs(t, unit); });
          if (tied.some(t => recs[t][0] + recs[t][1] === 0)) continue;
          const parts = this.partition(tied, t => pct(...recs[t]));
          if (parts.length === 1) continue;
          const out = [];
          for (const part of parts) {
            part.forEach(t => this.addNote(t, `road record at ${this.unitName(unit)} ${rec(...recs[t])}`));
            if (part.length === 1) out.push(part[0]);
            else if (part.length === 2 && tied.length > 2 && this.restartTwo) out.push(...this.brk(part, above, below, 1, 0));
            else out.push(...this.brk(part, above, below, 35, si + 1));
          }
          return out;
        }
        return this.brk(tied, above, below, 4, 0);
      }

      if (step === 3) {
        if (!this.useD1) return this.brk(tied, above, below, 4, 0);
        const parts = this.partition(tied, t => pct(...this.d1[t]) || [0, 1]);
        if (parts.length === 1) return this.brk(tied, above, below, 4, 0);
        const out = [];
        for (const part of parts) {
          part.forEach(t => this.addNote(t, `record vs Division I ${rec(...this.d1[t])}`));
          if (part.length === 1) out.push(part[0]);
          else out.push(...this.brk(part, above, below, 4, 0));
        }
        return out;
      }

      // step 4: NCAA NET if a rank was added by hand, otherwise Hareball rating (flagged)
      if (this.lastResort === 'net' && tied.every(t => this.net[t])) {
        const out = tied.slice().sort((a, b) => this.net[a] - this.net[b]);
        out.forEach(t => this.addNote(t, `NET rank ${this.net[t]}`));
        return out;
      }
      tied.forEach(t => this.unresolved.add(t));
      if (tied.every(t => t in this.ratings)) {
        const out = tied.slice().sort((a, b) => (this.ratings[b] - this.ratings[a]) || byStr(this.name(a), this.name(b)));
        out.forEach(t => this.addNote(t, LAST_NOTES[this.lastResort] || RATING_NOTE));
        return out;
      }
      tied.forEach(t => this.addNote(t, ({net: 'UNRESOLVED: the higher NCAA NET ranking wins this tie (no rating to fall back on)', draw: 'UNRESOLVED: decided by a coin flip or drawing'})[this.lastResort] || 'UNRESOLVED: no rating to fall back on'));
      return tied.slice().sort((a, b) => byStr(this.name(a), this.name(b)));
    },
  };

  /* Does record a = [w, l] beat record b against the same team or group (the American's rules)? */
  function advantage(a, b) {
    const ga = a[0] + a[1], gb = b[0] + b[1];
    if (ga === gb) return a[0] > b[0];
    return a[0] > b[0] + Math.max(0, ga - gb);
  }

  /* Step 2 with the American's unequal-games rules (see standings.py _walk_unequal). */
  Standings.prototype.walkUnequal = function (tied, above, below) {
    const stops = above.concat(below), tiedSet = new Set(tied);
    for (const st of stops) {
      const unit = new Set([...st].filter(x => !tiedSet.has(x)));
      if (!unit.size) continue;
      const recs = {};
      tied.forEach(t => { recs[t] = this.recordVs(t, unit); });
      const adv = (a, b) => advantage(recs[a], recs[b]);
      let top = tied.filter(t => !tied.some(o => o !== t && adv(o, t))).sort(byStr);
      if (!(top.length > 0 && top.length < tied.length && top.every(a => tied.filter(b => !top.includes(b)).every(b => adv(a, b))))) top = [];
      let bottom = tied.filter(t => !tied.some(o => o !== t && adv(t, o))).sort(byStr);
      if (!(bottom.length > 0 && bottom.length < tied.length && tied.filter(a => !bottom.includes(a)).every(a => bottom.every(b => adv(a, b))))) bottom = [];
      const middle = tied.filter(t => !top.includes(t) && !bottom.includes(t)).sort(byStr);
      const parts = [top, middle, bottom].filter(p => p.length);
      if (parts.length === 1) continue;
      tied.forEach(t => this.addNote(t, `record vs ${this.unitName(unit)} ${rec(...recs[t])}`));
      return this.finishParts(parts, above, below);
    }
    // Nothing broke it: back to the top, now with plain winning percentage even for unequal games
    for (const st of stops) {
      const unit = new Set([...st].filter(x => !tiedSet.has(x)));
      if (!unit.size) continue;
      const recs = {};
      tied.forEach(t => { recs[t] = this.recordVs(t, unit); });
      if (tied.some(t => recs[t][0] + recs[t][1] === 0)) continue;
      const parts = this.partition(tied, t => perfectPct(...recs[t]));
      if (parts.length === 1) continue;
      tied.forEach(t => this.addNote(t, `winning pct vs ${this.unitName(unit)} ${rec(...recs[t])}`));
      return this.finishParts(parts, above, below);
    }
    return this.brk(tied, above, below, 4, 0);
  };

  Standings.prototype.finishParts = function (parts, above, below) {
    const out = [];
    for (const part of parts) {
      if (part.length === 1) out.push(part[0]);
      else out.push(...this.brk(part, above, below, 1, 0));
    }
    return out;
  };

  const api = {Standings, RATING_NOTE, DRAW_NOTE, STANDIN_NOTE};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else window.HBStandings = api;
})();
