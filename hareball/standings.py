"""Conference standings with tiebreakers.

The Big Ten's official procedure is coded here. Conferences whose official rules haven't been added
yet use the same steps as a stand-in (see conferences.py), and their pages say so.

How the procedure is applied (from the 2025-26 Big Ten men's basketball seeding rules):

  Teams are ordered by conference winning percentage. Teams with the same percentage are tied,
  and each group of tied teams is separated with these steps, in order:

  1. Head-to-head: each tied team's winning percentage in games against the other tied teams.
     Teams that separate take their places; teams still level move on to step 2 together
     (they do NOT restart head-to-head among themselves).
  2. Walk down the standings from the top. At each stop, compare the tied teams' winning
     percentage against that team, or against a group of tied teams taken together (before
     that group's own tiebreakers). The first stop where the percentages differ separates them.
     A stop is skipped if any tied team didn't play there (2-0 is not better than 0-0).
  3. Winning percentage against all Division I opponents (regular season).
  4. NET ranking from the previous week. We can't download the NET, so the tie is ordered by
     Hareball rating (adjusted efficiency margin) and flagged, with a note that the official
     tiebreaker is the NCAA NET. (A rank file in data/inputs/ is still used if one is ever added.)

Winning percentage decides comparisons even when the number of games differs
(2-0 beats 3-1, but 2-0 does not beat 1-0).
"""

import re
from fractions import Fraction



CONF_TOURNEY = re.compile(r"tournament|championship|playoffs", re.IGNORECASE)


def is_own_tourney(g, conf_id):
    """A game in this conference's own tournament: two members, February to April, with a note
    such as "SEC Tournament - Quarterfinal" or "America East Playoffs"."""
    return (g.get("home_conf_id") == conf_id and g.get("away_conf_id") == conf_id
            and g.get("season_type") != "Postseason" and (g.get("date_local") or "")[5:7] in ("02", "03", "04")
            and bool(CONF_TOURNEY.search(g.get("note", "") or "")))


def is_conference_game(g, members, overrides=None):
    """Does this game count in the conference standings?

    ESPN marks every game between two members as a "conference" game, even when they meet in an
    early-season event (e.g. Maryland vs Oregon at the Players Era Festival, Nov. 2026) or in the
    conference tournament. So:
      - both teams must be members, it must be a regular-season game, and
      - it must not be an early-season event: a game with an event name ("note") on a neutral
        court in November or December. Conference games can carry a name too (the Sunflower
        Showdown, a "Flex Game", the NBA HBCU Classic in February), so a name alone isn't enough.
        Conference tournament games are left out separately (is_own_tourney).
    A game can be forced either way with a row in the Sheet's Overrides tab
    (field "conference_game", value TRUE or FALSE).
    """
    if overrides and g["game_id"] in overrides:
        return overrides[g["game_id"]]
    if g.get("season_type") != "Regular":
        return False
    if g["home_id"] not in members or g["away_id"] not in members:
        return False
    if is_own_tourney(g, g.get("home_conf_id")):
        return False
    early_event = (bool(str(g.get("note", "")).strip()) and bool(g.get("neutral_site"))
                   and (g.get("date_local") or "")[5:7] in ("11", "12"))
    return not early_event

STEP_NAMES = {
    1: "head-to-head",
    2: "record against the standings, top down",
    3: "record against Division I opponents",
    4: "NET ranking",
}

RATING_NOTE = "ordered by Hareball rating (the official tiebreaker is the NCAA NET)"
# Conferences whose last resort is a coin flip or drawing (we can't know it ahead of time)
DRAW_NOTE = "ordered by Hareball rating (the official tiebreaker is a coin flip or drawing)"
# Conferences whose official tiebreakers haven't been added yet (stand-in steps)
STANDIN_NOTE = "ordered by Hareball rating (this conference's official tiebreakers haven't been added yet)"
LAST_NOTES = {"net": RATING_NOTE, "draw": DRAW_NOTE, "standin": STANDIN_NOTE}



def _pct(w, l):
    return Fraction(w, w + l) if w + l else None


def _perfect_pct(w, l):
    """Winning percentage where a perfect record with more wins is better (2-0 beats 1-0)."""
    return Fraction(1000 + w, 1000) if l == 0 else Fraction(w, w + l)


def _rec_text(w, l):
    return f"{w}-{l}"


class ConferenceStandings:
    def __init__(self, games, conf_id, names=None, through_date=None, net_ranks=None, conf_name="",
                 restart_when_two_remain=False, conference_overrides=None, ratings=None,
                 restart_always=False, use_d1=True, last_resort="net", h2h_restart=False, road_steps=False,
                 seed_walk=False, unequal_games=False, road_walk=True, no_walk=False, even_pool=False,
                 one_at_a_time=False, h2h_all_pairs=False, equal_games_stop=False,
                 below_h2h=False, ineligible=None, h2h_margin=False):
        """games: list of game rows for one season. through_date: 'YYYY-MM-DD' or None for all."""
        self.conf_id = conf_id
        # Interpretation switch: when a 3+ team tie is cut down to two teams at step 2 or later,
        # should those two restart at head-to-head? The 2025-26 rules don't say so; default is no.
        self.restart_when_two_remain = restart_when_two_remain
        # Other conferences' rules (set in formats.TIEBREAK_OPTIONS):
        #   restart_always: once a step separates some of the tied teams, each group still tied starts
        #     over at head-to-head (e.g. the ACC: "reapply these steps among the remaining teams")
        #   use_d1: step 3, record against Division I opponents (the Big Ten has it; the ACC doesn't)
        #   last_resort: "net" (NCAA NET, the Big Ten), "draw" (coin flip / drawing, the ACC) or
        #     "standin" (official rules not added yet); all three fall back on Hareball rating
        self.restart_always = restart_always
        self.use_d1 = use_d1
        self.last_resort = last_resort
        #   h2h_restart: when head-to-head among 3+ tied teams splits them, each group still tied starts
        #     over at head-to-head (the Big 12's "second mini round-robin")
        #   road_steps: in place of the Division I step, conference road winning percentage, then road
        #     record against the standings top down (the Big 12)
        self.h2h_restart = h2h_restart
        self.road_steps = road_steps
        #   seed_walk: the walk down the standings compares against each seed above one team at a
        #     time, with ties above already broken (the SEC's "vs the No. 1 seed, No. 2 seed..."),
        #     instead of treating a tied group as one unit
        self.seed_walk = seed_walk
        #   unequal_games: the walk down the standings uses the American's rules for unequal numbers of
        #     games (see _advantage), never skips a stop, and if it reaches the bottom without a break it
        #     goes back to the top comparing plain winning percentage (a perfect record with more wins
        #     is better: 2-0 beats 1-0)
        #   road_walk: with road_steps, follow conference road record with road record against the
        #     standings top down (the Big 12); False = road record only (the Pac-12)
        self.unequal_games = unequal_games
        self.road_walk = road_walk
        #   no_walk: skip the walk down the standings (the Missouri Valley goes from head-to-head to NET)
        #   even_pool: head-to-head among 3+ only counts if every tied team played the others equally
        #     often; otherwise a team that played each of them twice and won (lost) them all is pulled
        #     out on top (bottom) and the rest go to the last step (the Missouri Valley)
        #   one_at_a_time: with 3+ tied, the steps only settle the highest seed; it's removed and the
        #     rest start over (the Sun Belt)
        #   h2h_all_pairs: skip head-to-head when two of the tied teams never played (the Sun Belt)
        #   equal_games_stop: in the walk, skip a team the tied teams didn't all play equally often
        #     (the Big West's "common opponent in which all tied teams played an equal number")
        self.no_walk = no_walk
        self.even_pool = even_pool
        self.one_at_a_time = one_at_a_time
        self.h2h_all_pairs = h2h_all_pairs
        self.equal_games_stop = equal_games_stop
        #   below_h2h: in the walk, a tied group lower in the standings is first split by head-to-head
        #     among its own teams (when they all played each other), so the walk meets them one at a
        #     time (the SoCon: 2026 Wofford, Samford and Mercer compared with Western Carolina alone,
        #     which had beaten Furman twice)
        self.below_h2h = below_h2h
        #   ineligible: teams barred from the conference tournament that season (e.g. Detroit Mercy in the
        #     2026-27 Horizon, APR). They count in the standings and tiebreakers where their record puts
        #     them, then are listed after every eligible team so the seeds skip them.
        self.ineligible = set(ineligible or [])
        #   h2h_margin: when head-to-head leaves teams level, point differential in the games among them
        #     (the SWAC: 2026 Arkansas-Pine Bluff +18 over Jackson State in a split season series). Only
        #     used once every game among them has a final score; simulated or picked games have none, so
        #     until then the step is skipped.
        self.h2h_margin = h2h_margin
        # Games in the conference's own tournament never count (e.g. "Big Ten Tournament - Quarterfinal")
        self.net_ranks = net_ranks or {}
        self.ratings = ratings or {}  # {team_id: Hareball adj. efficiency margin}, NET stand-in
        self.with_notes = True
        self.names = dict(names or {})
        self.warnings = []

        # Members: every team listed in this conference in any game this season
        self.members = set()
        for g in games:
            for side in ("home", "away"):
                if g[f"{side}_conf_id"] == conf_id and g[f"{side}_id"]:
                    self.members.add(g[f"{side}_id"])
                    self.names.setdefault(g[f"{side}_id"], g[f"{side}_team"])

        self.wins = {t: 0 for t in self.members}
        self.losses = {t: 0 for t in self.members}
        self.h2h = {}  # (a, b) -> [wins of a over b, losses of a to b]
        self.d1 = {t: [0, 0] for t in self.members}
        self.overall = {t: [0, 0] for t in self.members}
        self.road = {t: [0, 0] for t in self.members}   # conference games away from home
        self.road_h2h = {}  # (a, b) -> [wins, losses] of a in games AT b
        self.margin = {}  # (a, b) -> [points of a minus points of b, games with a final score]

        for g in games:
            if not g["completed"] or g.get("season_type") != "Regular":
                continue
            if through_date and g["date_local"] > through_date:
                continue
            if str(g["home_score"]) == "" or str(g["away_score"]) == "":
                continue
            if is_own_tourney(g, conf_id):
                continue  # conference tournament games don't count toward any record here
            h, a = g["home_id"], g["away_id"]
            home_won = int(g["home_score"]) > int(g["away_score"])
            winner, loser = (h, a) if home_won else (a, h)

            for t in (h, a):
                if t in self.members:
                    self.overall[t][0 if t == winner else 1] += 1
                    if g["home_d1"] and g["away_d1"]:
                        self.d1[t][0 if t == winner else 1] += 1

            if is_conference_game(g, self.members, conference_overrides):
                self.wins[winner] += 1
                self.losses[loser] += 1
                self.h2h.setdefault((winner, loser), [0, 0])[0] += 1
                self.h2h.setdefault((loser, winner), [0, 0])[1] += 1
                diff = int(g["home_score"]) - int(g["away_score"])
                for x, y, d in ((h, a, diff), (a, h, -diff)):
                    m = self.margin.setdefault((x, y), [0, 0])
                    m[0] += d
                    m[1] += 1
                if not g.get("neutral_site"):
                    self.road[a][0 if a == winner else 1] += 1
                    self.road_h2h.setdefault((a, h), [0, 0])[0 if a == winner else 1] += 1

        self.notes = {t: "" for t in self.members}
        self.unresolved = set()

    # ------------------------------------------------------------ helpers
    def name(self, t):
        return self.names.get(t, t)

    def conf_pct(self, t):
        p = _pct(self.wins[t], self.losses[t])
        return p if p is not None else Fraction(1, 2)  # 0-0 sorts with .500 teams

    def record_vs(self, t, opponents):
        w = l = 0
        for o in opponents:
            if o == t:
                continue
            ww, ll = self.h2h.get((t, o), [0, 0])
            w += ww
            l += ll
        return w, l

    def road_vs(self, t, opponents):
        """Conference road record of t in games at the given opponents."""
        w = l = 0
        for o in opponents:
            ww, ll = self.road_h2h.get((t, o), [0, 0])
            w += ww
            l += ll
        return w, l

    def _unit_name(self, unit):
        names = sorted(self.name(t) for t in unit)
        if len(names) == 1:
            return names[0]
        return "the tied group of " + ", ".join(names)

    @staticmethod
    def _partition(teams, key, reverse=True):
        """Split teams into groups with equal key, best first. Ties broken by name for display only."""
        values = sorted({key(t) for t in teams}, reverse=reverse)
        return [sorted(t for t in teams if key(t) == v) for v in values]

    def _add_note(self, t, text):
        if not self.with_notes:
            return
        self.notes[t] = (self.notes[t] + "; " if self.notes[t] else "") + text

    # ------------------------------------------------------------ ordering
    def order(self):
        """Return team ids in standings order (seed 1 first); teams not eligible for the tournament last."""
        result = self._order_all()
        self.places = list(result)   # every team by record and tiebreakers (where the site lists them)
        if not self.ineligible:
            return result
        for t in result:
            if t in self.ineligible:
                self._add_note(t, "Not eligible for the conference tournament")
        return [t for t in result if t not in self.ineligible] + [t for t in result if t in self.ineligible]

    def _order_all(self):
        """Every team in standings order by record and tiebreakers."""
        self.notes = {t: "" for t in self.members}
        self.unresolved = set()
        if not any(self.wins.values()) and not any(self.losses.values()):
            return sorted(self.members, key=self.name)  # no conference games yet
        groups = self._partition(self.members, self.conf_pct)
        result = []
        for i, grp in enumerate(groups):
            if len(grp) == 1:
                result.append(grp[0])
                continue
            w, l = self.wins[grp[0]], self.losses[grp[0]]
            for t in grp:
                others = ", ".join(sorted(self.name(o) for o in grp if o != t))
                self._add_note(t, f"Tied at {_rec_text(w, l)} with {others}")
            above = [{x} for x in result] if self.seed_walk else [set(g) for g in groups[:i]]
            below = [set(g) for g in groups[i + 1:]]
            if self.below_h2h:
                below = [set(p) for g in groups[i + 1:] for p in self._split_h2h(g)]
            if self.one_at_a_time and len(grp) > 2:
                result += self._one_at_a_time(grp, above, below)
            else:
                result += self._break(grp, above, below, step=1)
        return result

    def _split_h2h(self, grp):
        """A tied group split by head-to-head winning pct among its own teams, best first; left whole
        if any two of them never played."""
        if len(grp) < 2 or any(self._games(a, b) == 0 for a in grp for b in grp if a != b):
            return [list(grp)]

        def pct(t):
            w = sum(self.h2h.get((t, o), [0, 0])[0] for o in grp if o != t)
            l = sum(self.h2h.get((t, o), [0, 0])[1] for o in grp if o != t)
            return _pct(w, l)
        return self._partition(grp, pct)

    def _one_at_a_time(self, tied, above, below):
        """Settle only the highest seed of the tied group, remove it, and start over with the rest.
        Notes from a round are kept only for the team it placed (the last round keeps all of them)."""
        placed, rest = [], sorted(tied)
        while len(rest) > 2:
            notes, unresolved = dict(self.notes), set(self.unresolved)
            top = self._break(rest, above + [{x} for x in placed], below, 1)[0]
            top_note, top_flag = self.notes[top], top in self.unresolved
            self.notes, self.unresolved = notes, unresolved
            self.notes[top] = top_note
            if top_flag:
                self.unresolved.add(top)
            placed.append(top)
            rest.remove(top)
        return placed + self._break(rest, above + [{x} for x in placed], below, 1)

    def _margin_step(self, tied, above, below):
        """Point differential in the games among teams head-to-head left level (the SWAC); skipped
        unless every one of those games has a final score."""
        if any(self.margin.get((a, b), [0, 0])[1] != self._games(a, b) for a in tied for b in tied if a != b):
            return self._break(tied, above, below, 2)
        diff = {t: sum(self.margin.get((t, o), [0, 0])[0] for o in tied if o != t) for t in tied}
        parts = self._partition(tied, lambda t: Fraction(diff[t]))
        if len(parts) == 1:
            return self._break(tied, above, below, 2)
        out = []
        for i, part in enumerate(parts):
            for t in part:
                self._add_note(t, f"point differential among tied teams {diff[t]:+d}")
            if len(part) == 1:
                out.append(part[0])
            else:
                sub_above = above + [{x} for x in out]
                sub_below = [set(p) for p in parts[i + 1:]] + below
                out += self._break(part, sub_above, sub_below, 1 if self.restart_always else 2)
        return out

    def _games(self, a, b):
        w, l = self.h2h.get((a, b), [0, 0])
        return w + l

    def _uneven_pool(self, tied, recs):
        """The Missouri Valley's rule for a mini round-robin where the tied teams didn't play each other
        equally: a team that played every other tied team twice and won (lost) them all is pulled out on
        top (bottom); the rest go to the last step."""
        top = sorted(t for t in tied if all(self.h2h.get((t, o), [0, 0]) == [2, 0] for o in tied if o != t))
        bottom = sorted(t for t in tied if all(self.h2h.get((t, o), [0, 0]) == [0, 2] for o in tied if o != t))
        middle = sorted(t for t in tied if t not in top and t not in bottom)
        parts = [p for p in (top, middle, bottom) if p]
        if len(parts) == 1:
            return None
        for t in tied:
            self._add_note(t, f"head-to-head among tied teams {_rec_text(*recs[t])}")
        return parts

    def _break(self, tied, above, below, step, walk_from=0):
        tied = list(tied)
        if len(tied) == 1:
            return tied

        if step == 1:
            recs = {t: self.record_vs(t, set(tied)) for t in tied}
            if any(w + l == 0 for w, l in recs.values()):
                return self._break(tied, above, below, 2)
            if self.h2h_all_pairs and any(self._games(a, b) == 0 for a in tied for b in tied if a < b):
                return self._break(tied, above, below, 2)
            if self.even_pool and len(tied) > 2 and len({self._games(a, b) for a in tied for b in tied if a < b}) > 1:
                parts = self._uneven_pool(tied, recs)
                if parts is None:
                    return self._break(tied, above, below, 4)
                out = []
                for part in parts:
                    out += part if len(part) == 1 else self._break(part, above, below, 1)
                return out
            parts = self._partition(tied, lambda t: _pct(*recs[t]))
            if len(parts) == 1:
                return self._margin_step(tied, above, below) if self.h2h_margin else self._break(tied, above, below, 2)
            out = []
            for i, part in enumerate(parts):
                for t in part:
                    self._add_note(t, f"head-to-head among tied teams {_rec_text(*recs[t])}")
                if len(part) == 1:
                    out.append(part[0])
                else:
                    sub_above = above + [{x} for x in out]
                    sub_below = [set(p) for p in parts[i + 1:]] + below
                    out += self._break(part, sub_above, sub_below,
                                       1 if (self.restart_always or (self.h2h_restart and len(part) < len(tied))) else 2)
            return out

        if step == 2 and self.unequal_games:
            return self._walk_unequal(tied, above, below)

        if step == 2 and self.no_walk:
            return self._break(tied, above, below, 3)

        if step == 2:
            stops = above + below
            for si in range(walk_from, len(stops)):
                unit = stops[si] - set(tied)
                if not unit:
                    continue
                recs = {t: self.record_vs(t, unit) for t in tied}
                if any(w + l == 0 for w, l in recs.values()):
                    continue
                if self.equal_games_stop and len({w + l for w, l in recs.values()}) > 1:
                    continue
                parts = self._partition(tied, lambda t: _pct(*recs[t]))
                if len(parts) == 1:
                    continue
                out = []
                for part in parts:
                    for t in part:
                        self._add_note(t, f"record vs {self._unit_name(unit)} {_rec_text(*recs[t])}")
                    if len(part) == 1:
                        out.append(part[0])
                    elif self.restart_always:
                        out += self._break(part, above, below, 1)
                    elif len(part) == 2 and len(tied) > 2 and self.restart_when_two_remain:
                        out += self._break(part, above, below, 1)
                    else:
                        out += self._break(part, above, below, 2, walk_from=si + 1)
                return out
            return self._break(tied, above, below, 3)

        if step == 3 and self.road_steps:
            nxt = 35 if self.road_walk else 4
            parts = self._partition(tied, lambda t: _pct(*self.road[t]) or Fraction(0))
            if len(parts) == 1:
                return self._break(tied, above, below, nxt)
            out = []
            for part in parts:
                for t in part:
                    self._add_note(t, f"conference road record {_rec_text(*self.road[t])}")
                if len(part) == 1:
                    out.append(part[0])
                elif len(part) == 2 and len(tied) > 2 and self.restart_when_two_remain:
                    out += self._break(part, above, below, 1)
                else:
                    out += self._break(part, above, below, nxt)
            return out

        if step == 35:   # road record against the standings, top down (same walk as step 2)
            stops = above + below
            for si in range(walk_from, len(stops)):
                unit = stops[si] - set(tied)
                if not unit:
                    continue
                recs = {t: self.road_vs(t, unit) for t in tied}
                if any(w + l == 0 for w, l in recs.values()):
                    continue
                parts = self._partition(tied, lambda t: _pct(*recs[t]))
                if len(parts) == 1:
                    continue
                out = []
                for part in parts:
                    for t in part:
                        self._add_note(t, f"road record at {self._unit_name(unit)} {_rec_text(*recs[t])}")
                    if len(part) == 1:
                        out.append(part[0])
                    elif len(part) == 2 and len(tied) > 2 and self.restart_when_two_remain:
                        out += self._break(part, above, below, 1)
                    else:
                        out += self._break(part, above, below, 35, walk_from=si + 1)
                return out
            return self._break(tied, above, below, 4)

        if step == 3:
            if not self.use_d1:
                return self._break(tied, above, below, 4)
            parts = self._partition(tied, lambda t: _pct(*self.d1[t]) or Fraction(0))
            if len(parts) == 1:
                return self._break(tied, above, below, 4)
            out = []
            for part in parts:
                for t in part:
                    self._add_note(t, f"record vs Division I {_rec_text(*self.d1[t])}")
                out += part if len(part) == 1 else self._break(part, above, below, 4)
            return out

        # step 4: NET ranking (lower is better), only if a rank file was added by hand
        if self.last_resort == "net" and all(self.net_ranks.get(t) for t in tied):
            out = sorted(tied, key=lambda t: self.net_ranks[t])
            for t in out:
                self._add_note(t, f"NET rank {self.net_ranks[t]}")
            return out
        # No NET typed in: order by Hareball rating and flag it, since the NET is the official rule
        for t in tied:
            self.unresolved.add(t)
        if all(t in self.ratings for t in tied):
            out = sorted(tied, key=lambda t: (-self.ratings[t], self.name(t)))
            for t in out:
                self._add_note(t, LAST_NOTES.get(self.last_resort, RATING_NOTE))
            return out
        for t in tied:
            self._add_note(t, {"net": "UNRESOLVED: the higher NCAA NET ranking wins this tie (no rating to fall back on)",
                               "draw": "UNRESOLVED: decided by a coin flip or drawing"}.get(
                                   self.last_resort, "UNRESOLVED: no rating to fall back on"))
        return sorted(tied, key=self.name)

    @staticmethod
    def _advantage(a, b):
        """Does record a = (w, l) beat record b against the same team or group (the American's rules)?
        Same number of games: higher winning percentage. Unequal: more wins only count if the other team
        couldn't reach that many wins even with as many games; fewer losses alone never count
        (2-0 beats 0-1 and 3-1 beats 1-2, but 2-0 doesn't beat 1-0 and 0-1 doesn't beat 0-2)."""
        wa, la = a
        wb, lb = b
        ga, gb = wa + la, wb + lb
        if ga == gb:
            return wa > wb
        return wa > wb + max(0, ga - gb)

    def _walk_unequal(self, tied, above, below):
        """Step 2 with the American's unequal-games rules. At each stop, a team that has the advantage
        over every other tied team (or a set of teams that each beat everyone outside the set) moves
        to the top, and likewise at the bottom; groups still tied start over at head-to-head."""
        stops = above + below
        for unit_all in stops:
            unit = unit_all - set(tied)
            if not unit:
                continue
            recs = {t: self.record_vs(t, unit) for t in tied}
            adv = {(a, b): self._advantage(recs[a], recs[b]) for a in tied for b in tied if a != b}
            top = sorted(t for t in tied if not any(adv[(o, t)] for o in tied if o != t))
            if not (0 < len(top) < len(tied) and all(adv[(a, b)] for a in top for b in tied if b not in top)):
                top = []
            bottom = sorted(t for t in tied if not any(adv[(t, o)] for o in tied if o != t))
            if not (0 < len(bottom) < len(tied) and all(adv[(a, b)] for a in tied if a not in bottom for b in bottom)):
                bottom = []
            middle = sorted(t for t in tied if t not in top and t not in bottom)
            parts = [p for p in (top, middle, bottom) if p]
            if len(parts) == 1:
                continue
            for t in tied:
                self._add_note(t, f"record vs {self._unit_name(unit)} {_rec_text(*recs[t])}")
            return self._finish_parts(parts, above, below)
        # Nothing broke it: back to the top, now with plain winning percentage even for unequal games
        for unit_all in stops:
            unit = unit_all - set(tied)
            if not unit:
                continue
            recs = {t: self.record_vs(t, unit) for t in tied}
            if any(w + l == 0 for w, l in recs.values()):
                continue
            parts = self._partition(tied, lambda t: _perfect_pct(*recs[t]))
            if len(parts) == 1:
                continue
            for t in tied:
                self._add_note(t, f"winning pct vs {self._unit_name(unit)} {_rec_text(*recs[t])}")
            return self._finish_parts(parts, above, below)
        return self._break(tied, above, below, 4)

    def _finish_parts(self, parts, above, below):
        out = []
        for part in parts:
            out += part if len(part) == 1 else self._break(part, above, below, 1)
        return out

    # ------------------------------------------------------------ simulations
    def with_results(self, results):
        """A copy with extra conference results added: [(winner, loser), ...]. Used for
        simulations and scenarios; every conference game also counts toward the D-I record."""
        c = object.__new__(ConferenceStandings)
        c.__dict__.update(self.__dict__)
        c.wins, c.losses = dict(self.wins), dict(self.losses)
        c.h2h = {k: list(v) for k, v in self.h2h.items()}
        c.d1 = {t: list(v) for t, v in self.d1.items()}
        c.overall = {t: list(v) for t, v in self.overall.items()}
        c.road = {t: list(v) for t, v in self.road.items()}
        c.road_h2h = {k: list(v) for k, v in self.road_h2h.items()}
        c.notes, c.unresolved = {t: "" for t in self.members}, set()
        for r in results:
            w, l = r[0], r[1]
            home = r[2] if len(r) > 2 else None   # None = neutral court (or not known)
            if home in (w, l):
                away = l if home == w else w
                c.road[away][0 if away == w else 1] += 1
                c.road_h2h.setdefault((away, home), [0, 0])[0 if away == w else 1] += 1
            c.wins[w] += 1
            c.losses[l] += 1
            c.h2h.setdefault((w, l), [0, 0])[0] += 1
            c.h2h.setdefault((l, w), [0, 0])[1] += 1
            c.d1[w][0] += 1
            c.d1[l][1] += 1
            c.overall[w][0] += 1
            c.overall[l][1] += 1
        return c

    # ------------------------------------------------------------ output
    def table(self):
        """Standings rows in order, with games back and tiebreaker notes."""
        order = self.order()
        if not order:
            return []
        lead = order[0]
        rows = []
        for pos, t in enumerate(order, start=1):
            gb = ((self.wins[lead] - self.wins[t]) + (self.losses[t] - self.losses[lead])) / 2
            rows.append({
                "position": pos,
                "team_id": t,
                "team": self.name(t),
                "conf_w": self.wins[t],
                "conf_l": self.losses[t],
                "conf_pct": f"{float(_pct(self.wins[t], self.losses[t]) or 0):.3f}",
                "games_back": "-" if gb == 0 else (f"{gb:g}"),
                "overall": _rec_text(*self.overall[t]),
                "vs_d1": _rec_text(*self.d1[t]),
                "tiebreaker": self.notes[t],
                "unresolved": t in self.unresolved,
                # barred from the conference tournament: no seed, but listed at its spot by record
                "ineligible": t in self.ineligible,
                "place": self.places.index(t) + 1,
            })
        return rows
