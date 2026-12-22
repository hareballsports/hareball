// Social media graphics for the Posting page (posting.html).
// Each post is drawn as a 1080 x 1350 HTML layout (the approved mockups), then turned into a PNG
// in the browser: nothing extra runs in the hourly data job. HBPosts.png(html) returns a PNG blob.
(function () {
  const W = 1080, H = 1350;
  const BG = '#1B1F2A', HMUTED = '#B8BDC8', CARD = '#F7F7F9', LINE = '#D9DCE2', MUTED = '#5A6170';
  const ORANGE = '#F2A46E', TEAL = '#0E7C7B', DOWN = '#B4541A', LOCKED = '#D9661F';
  // Text in the bottom-right corner of every graphic (change it here, e.g. to the X handle)
  const FOOTER = 'hareballsports.github.io/hareball';
  const MARK = '<svg viewBox="56 18 128 164" width="40" height="51" aria-hidden="true"><g transform="translate(92 70) rotate(-12)"><ellipse rx="16" ry="44" fill="#A98467" stroke="#FFFFFF" stroke-width="7"></ellipse><path d="M-11.4 -31A16 44 0 0 1 11.4 -31Z" fill="#F3F4F6"></path></g><g transform="translate(148 70) rotate(14)"><ellipse rx="16" ry="44" fill="#A98467" stroke="#FFFFFF" stroke-width="7"></ellipse><path d="M-11.4 -31A16 44 0 0 1 11.4 -31Z" fill="#F3F4F6"></path></g><ellipse cx="120" cy="130" rx="54" ry="48" fill="#A98467" stroke="#FFFFFF" stroke-width="7"></ellipse><circle cx="101" cy="130" r="9" fill="#1B1F2A"></circle><circle cx="139" cy="130" r="9" fill="#1B1F2A"></circle><path d="M112 148Q120 143 128 148Q120 159 112 148Z" fill="#1B1F2A"></path></svg>';
  // Tournament tags, same colors as the site's game tags (HB.tagClass)
  const TAGS = {NCAA: ['#C2366B', '#F6DCE6'], NIT: ['#2F6BD8', '#DDE7FA'], Crown: ['#7A4FD0', '#E9E2F8'], CBI: ['#5A6170', '#E4E6EA']};

  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  function pct(x) {
    if (x === null || x === undefined || x <= 0) return '—';
    if (x < 0.5) return '&lt;1%';
    if (x >= 99.5 && x < 100) return '&gt;99%';
    return Math.floor(x + 0.5) + '%';
  }
  function lum(c) {
    const h = String(c || '#888888').replace('#', '');
    const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return 0.299 * r + 0.587 * g + 0.114 * b;
  }
  function cdist(a, b) {
    const x = String(a).replace('#', ''), y = String(b).replace('#', '');
    return [0, 2, 4].reduce((s, i) => s + Math.abs(parseInt(x.slice(i, i + 2), 16) - parseInt(y.slice(i, i + 2), 16)), 0);
  }
  function ordinal(n) {
    const v = n % 100;
    return n + (v >= 11 && v <= 13 ? 'th' : ({1: 'st', 2: 'nd', 3: 'rd'})[n % 10] || 'th');
  }
  const chip = c => `<span style="width: 14px; height: 14px; border-radius: 50%; background: ${c}; border: 2px solid #00000026; flex-shrink: 0; display: inline-block"></span>`;
  const headCell = (w, txt, align) => `<span style="width: ${w}px; text-align: ${align || 'right'}">${txt}</span>`;

  // Dates: "MONDAY, DECEMBER 21" and "DECEMBER 21"
  function parts(iso) {
    const [y, m, d] = iso.split('-').map(Number);
    const dt = new Date(y, m - 1, d);
    return {weekday: dt.toLocaleDateString('en-US', {weekday: 'long'}), month: dt.toLocaleDateString('en-US', {month: 'long'}), day: d};
  }
  const longEyebrow = iso => { const p = parts(iso); return `${p.weekday}, ${p.month} ${p.day}`.toUpperCase(); };
  const shortEyebrow = iso => { const p = parts(iso); return `${p.month} ${p.day}`.toUpperCase(); };
  const etTime = utc => utc ? new Date(utc).toLocaleTimeString('en-US', {timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit'}) : 'TBA';

  // ---------------------------------------------------------------- the frame every post shares
  function frame(eyebrow, h1, sub, body) {
    return `<div style="width: ${W}px; height: ${H}px; box-sizing: border-box; padding: 60px 64px 44px; background: ${BG}; font-family: Inter, sans-serif; color: #FFFFFF; display: flex; flex-direction: column; gap: 28px">
<div style="display: flex; flex-direction: column; gap: 10px">
<div style="font-size: 20px; font-weight: 800; letter-spacing: 3px; color: ${ORANGE}">${eyebrow}</div>
<h1 style="margin: 0; font-family: 'Archivo Black', sans-serif; font-size: 58px; line-height: 1.02; font-weight: 400">${h1}</h1>
${sub ? `<p style="margin: 0; font-size: 22px; line-height: 1.4; color: ${HMUTED}">${sub}</p>` : ''}
</div>
<div style="flex: 1; display: flex; flex-direction: column; min-height: 0; background: ${CARD}; color: #1B1F2A; border-radius: 20px; padding: 22px 28px">
<div style="flex: 1; display: flex; flex-direction: column">${body}</div>
</div>
${footer('padding-top: 2px')}
</div>`;
  }
  function footer(style) {
    return `<div style="display: flex; align-items: center; justify-content: space-between; ${style}">
<div style="display: flex; align-items: center; gap: 12px">${MARK}<span style="font-family: 'Archivo Black', sans-serif; font-size: 28px; letter-spacing: 1px">HAREBALL</span></div>
<div style="font-size: 19px; font-weight: 600; color: ${HMUTED}">${esc(FOOTER)}</div>
</div>`;
  }

  // ---------------------------------------------------------------- Today's Top Games
  // games: [{start, tv, neutral, tag, away: {name, rk, ap, color, pred, wp}, home: {...}}], in tip-off order
  function topGames(date, games) {
    const hdr = `<div style="display: flex; align-items: flex-end; gap: 18px; font-size: 14px; font-weight: 700; letter-spacing: 1.3px; color: ${MUTED}; padding-bottom: 8px; border-bottom: 2px solid ${LINE}">
<span style="width: 96px">TIME (ET)</span><span style="width: 120px">TV</span><span style="width: 52px; text-align: right; line-height: 1.2">HB<br>RANK</span><span style="flex: 1">MATCHUP</span><span style="width: 104px; text-align: right; line-height: 1.2">PROJECTED<br>SCORE</span><span style="width: 80px; text-align: right; line-height: 1.2">WIN<br>CHANCE</span></div>`;
    const NEU = '<span style="font-size: 10px; font-weight: 800; letter-spacing: 0.5px; color: #8A4B10; background: #FBE3CF; border-radius: 4px; padding: 3px 5px">NEUTRAL</span>';
    function tagPill(tag) {
      const [fg, bg] = TAGS[tag] || [TEAL, '#D7ECEB'];
      const label = String(tag).length > 13 ? String(tag).replace(' Tourney', '') : tag;
      return `<span style="font-size: 10px; font-weight: 800; letter-spacing: 0.3px; color: ${fg}; background: ${bg}; border-radius: 4px; padding: 3px 4px; text-align: center; line-height: 1.1">${esc(label).toUpperCase()}</span>`;
    }
    function side(s, fav, prefix) {
      const w = fav ? 800 : 500, c = fav ? TEAL : MUTED;
      const apt = s.ap ? `<span style="font-size: 14px; font-weight: 800; color: #FFFFFF; background: #1B1F2A; border-radius: 5px; padding: 2px 6px; letter-spacing: 0.5px">AP ${s.ap}</span>` : '';
      return `<div style="display: flex; align-items: center; gap: 18px; height: 31px">
<span style="width: 52px; text-align: right; font-size: 18px; font-weight: 600; color: ${MUTED}">${s.rk ?? ''}</span>
<span style="flex: 1; min-width: 0; display: flex; align-items: center; gap: 10px"><span style="width: 62px; flex-shrink: 0; display: flex; justify-content: center; font-size: 16px; font-weight: 600; color: ${MUTED}">${prefix}</span>${chip(s.color)}<span style="font-size: ${s.name.length <= 19 ? 23 : 18}px; font-weight: ${w}; white-space: nowrap">${esc(s.name)}</span>${apt}</span>
<span style="width: 104px; text-align: right; font-size: 23px; font-weight: ${w}">${s.pred === null || s.pred === undefined ? '' : Math.round(s.pred)}</span>
<span style="width: 80px; text-align: right; font-size: 23px; font-weight: 800; color: ${c}">${pct(s.wp * 100)}</span></div>`;
    }
    let rows = hdr;
    games.forEach(g => {
      const hf = g.home.wp >= 0.5;
      const slot = g.tag ? tagPill(g.tag) : g.neutral ? NEU : '@';
      rows += `<div style="flex: 1; display: flex; align-items: center; gap: 18px; padding: 8px 0; border-bottom: 1px solid ${LINE}">
<span style="width: 96px; flex-shrink: 0; font-size: 20px; font-weight: 700">${etTime(g.start)}</span>
<span style="width: 120px; flex-shrink: 0; font-size: 18px; font-weight: 700; color: ${MUTED}">${esc(g.tv || '—')}</span>
<div style="flex: 1; display: flex; flex-direction: column; gap: 4px">${side(g.away, !hf, '')}${side(g.home, hf, slot)}</div></div>`;
    });
    const sub = `Today’s ${games.length} best game${games.length === 1 ? '' : 's'} by <b style="color: #FFFFFF">Hareball Watch Score</b>. HB Rank is the Hareball national rank. @ marks the home team; NEUTRAL marks a neutral-site game.`;
    return frame(longEyebrow(date), 'Today’s Top Games', sub, rows);
  }

  // ---------------------------------------------------------------- Sunday Top 25
  // teams: [[rank, id, name, conf, w, l, rating, rank a week ago], ...] ; colors: id -> '#hex'
  function top25(date, teams, colors) {
    const move = x => {
      const d = x[7] ? x[7] - x[0] : 0;
      return d > 0 ? `<span style="color: ${TEAL}">▲${d}</span>` : d < 0 ? `<span style="color: ${DOWN}">▼${-d}</span>` : `<span style="color: ${MUTED}">–</span>`;
    };
    const em = v => (v > 0 ? '+' : '') + Number(v).toFixed(1);
    const row = x => `<div style="display: flex; align-items: center; gap: 12px; flex: 1; min-height: 58px; border-bottom: 1px solid ${LINE}">
<span style="width: 44px; font-family: 'Archivo Black', sans-serif; font-size: 26px; text-align: right">${x[0]}</span>
<span style="width: 44px; font-size: 18px; font-weight: 700">${move(x)}</span>${chip(colors[x[1]] || '#888888')}
<span style="flex: 1; min-width: 0; display: flex; flex-direction: column"><span style="font-size: ${x[2].length > 17 ? 19 : 23}px; font-weight: 700; white-space: nowrap">${esc(x[2])}</span><span style="font-size: 16px; color: ${MUTED}">${esc(x[3])} · ${x[4]}-${x[5]}</span></span>
<span style="font-size: 22px; font-weight: 700; color: ${TEAL}">${em(x[6])}</span></div>`;
    const x1 = teams[0], c1 = colors[x1[1]] || '#888888';
    const hero = `<div style="display: flex; align-items: center; gap: 16px; padding: 12px 18px; margin-bottom: 14px; border-radius: 14px; background: #1B1F2A0D; border: 2px solid ${c1}">
<span style="font-family: 'Archivo Black', sans-serif; font-size: 44px; width: 52px; text-align: center">1</span>
<span style="width: 44px; font-size: 20px; font-weight: 700">${move(x1)}</span>
<span style="width: 22px; height: 22px; border-radius: 50%; background: ${c1}; flex-shrink: 0"></span>
<span style="flex: 1; display: flex; flex-direction: column"><span style="font-size: 32px; font-weight: 800">${esc(x1[2])}</span><span style="font-size: 18px; color: ${MUTED}">${esc(x1[3])} · ${x1[4]}-${x1[5]}</span></span>
<span style="display: flex; flex-direction: column; align-items: flex-end"><span style="font-size: 14px; font-weight: 700; letter-spacing: 1.5px; color: ${MUTED}">RATING</span><span style="font-family: 'Archivo Black', sans-serif; font-size: 34px; color: ${TEAL}">${em(x1[6])}</span></span></div>`;
    const hdr = `<div style="display: flex; justify-content: space-between; font-size: 15px; font-weight: 700; letter-spacing: 1.5px; color: ${MUTED}; padding-bottom: 6px; border-bottom: 1px solid ${LINE}"><span>RANK · CHANGE · TEAM</span><span>RATING</span></div>`;
    const col = list => `<div style="flex: 1; min-width: 0; display: flex; flex-direction: column">${hdr}${list.map(row).join('')}</div>`;
    const body = hero + `<div style="flex: 1; display: flex; gap: 40px">${col(teams.slice(1, 13))}${col(teams.slice(13, 25))}</div>`;
    return frame(`SUNDAY, ${shortEyebrow(date)}`, 'Hareball Top 25',
      'Rating = points better than an average D-I team over 100 possessions. Arrows show the change since last Sunday.', body);
  }

  // ---------------------------------------------------------------- conference helpers
  const ROUNDWORD = {'Bye to the semifinals': 'semifinals', 'Bye to the quarterfinals': 'quarterfinals',
    'Bye to the third round': 'third round', 'Bye to the second round': 'second round'};
  // How many teams make the conference tournament (null = everyone) and the size of the best bye tier
  function confShape(C) {
    const notes = C.standings.map(s => s.seed_note);
    const nq = notes.filter(x => x !== 'Does not qualify').length;
    const ntop = notes.filter(x => x === notes[0]).length;
    return {nq: nq < notes.length ? nq : null, ntop, topNote: notes[0], byes: notes[0] && notes[0] !== 'Plays in the first round' && C.rounds.length > 0};
  }
  const sum = (a, n) => a.slice(0, n).reduce((s, x) => s + x, 0);
  const cutRow = nq => `<div style="display: flex; align-items: center; gap: 12px; padding: 6px 0; font-size: 13px; font-weight: 800; letter-spacing: 1.5px; color: ${DOWN}"><span style="flex: 1; height: 2px; background: ${DOWN}"></span>TOURNAMENT CUT LINE: TOP ${nq} QUALIFY<span style="flex: 1; height: 2px; background: ${DOWN}"></span></div>`;

  // ---------------------------------------------------------------- <Conference> Title Race
  function titleRace(date, C) {
    const T = C.outlook.teams, sh = confShape(C);
    const cols = [];
    if (sh.nq) cols.push(['MAKES TOURNEY', v => sum(v.seed, sh.nq)]);
    if (sh.byes) cols.push([`TOP-${sh.ntop} SEED`, v => sum(v.seed, sh.ntop)]);
    cols.push(['WINS TITLE', v => v.title[0]]);
    const cw = 130;
    const hi = x => x >= 10 ? TEAL : x >= 1 ? '#1B1F2A' : MUTED;
    let rows = `<div style="display: flex; align-items: flex-end; gap: 12px; font-size: 14px; font-weight: 700; letter-spacing: 1.3px; color: ${MUTED}; padding-bottom: 8px; border-bottom: 2px solid ${LINE}"><span style="width: 40px">#</span><span style="flex: 1">TEAM</span><span style="width: 80px; text-align: center">CONF</span><span style="width: 90px; text-align: center">OVERALL</span>${cols.map(c => headCell(cw, c[0])).join('')}</div>`;
    C.standings.forEach(s => {
      const v = T[s.id];
      if (!v) return;
      rows += `<div style="flex: 1; max-height: 110px; display: flex; align-items: center; gap: 12px; border-bottom: 1px solid ${LINE}">
<span style="width: 40px; font-size: 20px; font-weight: 700; color: ${MUTED}">${s.pos}</span>
<span style="flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px">${chip(C.colors[s.id])}<span style="font-size: ${s.team.length > 20 ? 18 : 22}px; font-weight: 700; white-space: nowrap">${esc(s.team)}</span></span>
<span style="width: 80px; text-align: center; font-size: 21px; font-weight: 700">${s.cw}-${s.cl}</span>
<span style="width: 90px; text-align: center; font-size: 19px; color: ${MUTED}">${esc(s.overall)}</span>
${cols.map(c => { const x = c[1](v); return `<span style="width: ${cw}px; text-align: right; font-size: 22px; font-weight: 800; color: ${hi(x)}">${pct(x)}</span>`; }).join('')}</div>`;
      if (sh.nq && s.pos === sh.nq) rows += cutRow(sh.nq);
    });
    const ps = [];
    if (sh.nq) ps.push(`make the ${sh.nq}-team tournament`);
    if (sh.byes) ps.push(`earn a top-${sh.ntop} seed (bye to the ${ROUNDWORD[sh.topNote] || 'next round'})`);
    ps.push('win or share the regular-season title');
    const sub = (C.official_tiebreakers ? 'Standings with official tiebreakers' : 'Standings') + ', plus each team’s chance to ' + (ps.length > 1 ? ps.slice(0, -1).join(', ') + ' and ' + ps[ps.length - 1] : ps[0]) + '.';
    return frame(`${esc(C.name).toUpperCase()} · ${shortEyebrow(date)}`, `${esc(C.name)} Title Race`, sub, rows);
  }

  // ---------------------------------------------------------------- Final Scenarios (2 images)
  function finalScenarios(date, C) {
    const ol = C.outlook, rem = ol.remaining, all = ol.scenarios, N = all.length, K = Math.min(16, N);
    const sc = all.slice(0, K), NT = sc[0].order.length, sh = confShape(C), nq = sh.nq;
    const ab = t => esc(C.short[t] || t);
    const EYE = `${esc(C.name).toUpperCase()} · ${shortEyebrow(date)}`;
    const num = i => `<span style="width: 26px; flex-shrink: 0; font-size: 15px; font-weight: 700; color: ${MUTED}">${i + 1}</span>`;
    const ch = s => `<span style="width: 68px; flex-shrink: 0; font-size: 18px; font-weight: 800; color: ${TEAL}">${s.p.toFixed(1)}%</span>`;
    function seedcell(t, w, faded) {
      const c = C.colors[t] || '#444444', light = lum(c) > 165;
      return `<span style="width: ${w}px; height: 34px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 6px; ${faded ? 'opacity: 0.45; ' : ''}background: ${c}; color: ${light ? '#1B1F2A' : '#FFFFFF'}; font-size: 14px; font-weight: 800; ${light ? '' : 'text-shadow: 0 1px 2px #0008'}">${ab(t)}</span>`;
    }
    const rowcss = `flex: 1; max-height: 110px; display: flex; align-items: center; gap: 4px; border-bottom: 1px solid ${LINE}`;
    // image 1: game winners + seeds 1-4 (game columns narrow when there are many games)
    const GW = Math.max(40, Math.min(50, Math.floor((896 - 26 - 68 - 18 - 4 * 66) / Math.max(1, rem.length)) - 4));
    const gh = rem.map(g => `<span style="width: ${GW}px; flex-shrink: 0; text-align: center; display: flex; flex-direction: column; font-size: 12px; line-height: 1.25; font-weight: 700; color: ${MUTED}"><span>${ab(g.a)}</span><span>@${ab(g.h)}</span></span>`).join('');
    const topN = Math.min(4, NT);
    const sh1 = Array.from({length: topN}, (_, i) => `<span style="width: 62px; flex-shrink: 0; text-align: center; font-size: 15px; font-weight: 800; color: ${DOWN}">${i + 1}</span>`).join('');
    let rows = `<div style="display: flex; align-items: flex-end; gap: 4px; padding-bottom: 10px; border-bottom: 2px solid ${LINE}"><span style="width: 26px"></span><span style="width: 68px; font-size: 13px; font-weight: 700; letter-spacing: 1px; color: ${MUTED}">CHANCE</span><span style="display: flex; gap: 4px; padding-right: 10px; border-right: 1px solid ${LINE}">${gh}</span><span style="display: flex; gap: 4px; padding-left: 8px; flex-direction: column"><span style="font-size: 12px; font-weight: 700; letter-spacing: 1px; color: ${MUTED}; text-align: center">SEEDS</span><span style="display: flex; gap: 4px">${sh1}</span></span></div>`;
    sc.forEach((s, i) => {
      const wins = rem.map((g, k) => {
        const t = s.w[k] ? g.h : g.a;
        return `<span style="width: ${GW}px; height: 34px; box-sizing: border-box; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 6px; border: 3px solid ${C.colors[t] || '#444444'}; background: #FFFFFF; font-size: 13px; font-weight: 800">${ab(t)}</span>`;
      }).join('');
      rows += `<div style="${rowcss}">${num(i)}${ch(s)}<span style="display: flex; gap: 4px; padding-right: 10px; border-right: 1px solid ${LINE}">${wins}</span><span style="display: flex; gap: 4px; padding-left: 8px">${s.order.slice(0, topN).map(t => seedcell(t, 62)).join('')}</span></div>`;
    });
    const desc = `Each row is one way the last ${rem.length} game${rem.length === 1 ? '' : 's'} can go, with the seeds it produces. ` +
      (K < N ? `The ${K} most likely of all ${N} are shown; every scenario is on the site.` : `All ${N} are shown, most likely first.`);
    const one = frame(EYE + ' · 1/2', `The Final ${N} Scenario${N === 1 ? '' : 's'}`, desc, rows);
    // image 2: the same rows, seeds 5 to last
    const lo = 5;
    if (NT < lo) return [one];
    const W2 = Math.min(76, Math.floor((896 - 26 - 68 - (nq ? 12 : 0)) / (NT - lo + 1)) - 4);
    const CUT = `<span style="width: 3px; align-self: stretch; flex-shrink: 0; background: ${DOWN}; border-radius: 2px; margin: 0 3px"></span>`;
    let sh2 = '';
    for (let i = lo; i <= NT; i++) sh2 += (nq && i === nq + 1 ? CUT : '') + `<span style="width: ${W2}px; flex-shrink: 0; text-align: center; font-size: 15px; font-weight: 800; color: ${!nq || i <= nq ? DOWN : MUTED}">${!nq || i <= nq ? i : 'OUT'}</span>`;
    rows = `<div style="display: flex; align-items: flex-end; gap: 4px; padding-bottom: 10px; border-bottom: 2px solid ${LINE}"><span style="width: 26px"></span><span style="width: 68px; font-size: 13px; font-weight: 700; letter-spacing: 1px; color: ${MUTED}">CHANCE</span>${sh2}</div>`;
    sc.forEach((s, i) => {
      let cells = '';
      for (let k = lo; k <= NT; k++) cells += (nq && k === nq + 1 ? CUT : '') + seedcell(s.order[k - 1], W2, nq && k > nq);
      rows += `<div style="${rowcss}">${num(i)}${ch(s)}${cells}</div>`;
    });
    const two = frame(EYE + ' · 2/2', `Seeds ${lo}–${NT} by Scenario`,
      `Same ${K} scenarios in the same order as the first image (row numbers match).` + (C.official_tiebreakers ? ` Seeding uses the ${esc(C.name)}’s official tiebreakers.` : '') + (nq ? ` Only the top ${nq} make the tournament.` : ''), rows);
    return [one, two];
  }

  // ---------------------------------------------------------------- Where Every Team Can Finish
  function finish(date, C) {
    const ol = C.outlook, T = ol.teams, nq = confShape(C).nq;
    const ids = Object.keys(T);
    const NT = T[ids[0]].seed.length;
    const avg = t => T[t].seed.reduce((s, x, i) => s + i * x, 0);
    const teams = ids.sort((a, b) => avg(a) - avg(b));
    const name = t => (C.standings.find(s => s.id === t) || {}).team || t;
    const W2 = Math.min(90, Math.floor((896 - 170 - (nq ? 12 : 0)) / NT) - 4);
    const CUT = `<span style="width: 3px; align-self: stretch; flex-shrink: 0; background: ${DOWN}; border-radius: 2px; margin: 0 2px"></span>`;
    let sh = '';
    for (let i = 1; i <= NT; i++) sh += (nq && i === nq + 1 ? CUT : '') + `<span style="width: ${W2}px; flex-shrink: 0; text-align: center; font-size: 14px; font-weight: 800; color: ${!nq || i <= nq ? DOWN : MUTED}">${i}</span>`;
    let rows = `<div style="display: flex; align-items: flex-end; gap: 4px; padding-bottom: 8px; border-bottom: 2px solid ${LINE}"><span style="width: 166px; flex-shrink: 0; font-size: 13px; font-weight: 700; letter-spacing: 1px; color: ${MUTED}">TEAM · SEED</span>${sh}</div>`;
    const cell = (inner, style) => `<span style="width: ${W2}px; height: 34px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 5px; ${style || ''}">${inner}</span>`;
    teams.forEach(t => {
      const [lo, hi] = T[t].possible || [0, NT - 1];
      let cells = '';
      T[t].seed.forEach((x, k) => {
        const i = k + 1;
        cells += nq && i === nq + 1 ? CUT : '';
        if (lo === hi && k === lo) {
          cells += cell('<svg width="18" height="18" viewBox="0 0 24 24" role="img" aria-label="clinched"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"></path></svg>', `background: ${LOCKED}`);
        } else if (k < lo || k > hi || (ol.exact && x <= 0)) {
          cells += cell('<svg width="10" height="10" viewBox="0 0 10 10" role="img" aria-label="eliminated"><path d="M1.5 1.5l7 7M8.5 1.5l-7 7" stroke="#B9BEC8" stroke-width="1.8" stroke-linecap="round"></path></svg>');
        } else {
          const a = Math.min(1, x / 40), out = nq && i > nq;
          const bg = x > 0 ? `rgba(${out ? '90,97,112' : '14,124,123'},${(0.12 + 0.88 * a).toFixed(2)})` : '#EEF0F3';
          cells += cell(x > 0 ? (x < 0.5 ? '&lt;1' : String(Math.floor(x + 0.5))) : '', `background: ${bg}; color: ${a > 0.5 ? '#FFFFFF' : '#1B1F2A'}; font-size: 13px; font-weight: 800`);
        }
      });
      rows += `<div style="flex: 1; max-height: 110px; display: flex; align-items: center; gap: 4px; border-bottom: 1px solid ${LINE}"><span style="width: 166px; flex-shrink: 0; display: flex; align-items: center; gap: 8px; min-width: 0">${chip(C.colors[t])}<span style="font-size: ${name(t).length > 16 ? 14 : 17}px; font-weight: 700; white-space: nowrap">${esc(name(t))}</span></span>${cells}</div>`;
    });
    const src = ol.exact ? 'every remaining scenario' : `${ol.sims.toLocaleString('en-US')} simulations of the rest of the season`;
    const sub = `Chance (%) of each conference tournament seed, from ${src}. Orange ✓ = locked into that seed; × = can no longer finish there.` + (nq ? ` Only the top ${nq} make the tournament.` : '');
    return frame(`${esc(C.name).toUpperCase()} · ${shortEyebrow(date)}`, 'Where Every Team Can Finish', sub, rows);
  }

  // ---------------------------------------------------------------- Who Cuts Down the Nets?
  // teams: conference teams still alive (eliminated ones already left off), sorted by the caller
  function nets(date, C, alive) {
    const ci = C.rounds.length;                     // rounds[ci] = champion
    const first = Math.max(1, ci - 3);
    const idx = [];
    for (let i = first; i <= ci; i++) idx.push(i);
    const label = i => i === ci ? 'CHAMPION' : C.rounds[i] === 'Championship' ? 'FINAL' : C.rounds[i] === 'Semifinals' ? 'SEMIS' : C.rounds[i] === 'Quarterfinals' ? 'QUARTERS' : C.rounds[i].toUpperCase();
    let rows = `<div style="display: flex; align-items: center; gap: 12px; font-size: 15px; font-weight: 700; letter-spacing: 1.5px; color: ${MUTED}; padding-bottom: 8px; border-bottom: 1px solid ${LINE}"><span style="flex: 1">TEAM</span>${idx.map(i => `<span style="width: 140px; text-align: center">${label(i)}</span>`).join('')}</div>`;
    alive.forEach(t => {
      const v = C.outlook.teams[t].rounds;
      const cells = idx.map(i => {
        const x = v[i] || 0, a = Math.min(1, x / 100);
        return `<span style="width: 140px; height: 38px; display: flex; align-items: center; justify-content: center; border-radius: 8px; background: rgba(14,124,123,${(0.10 + 0.90 * a).toFixed(2)}); color: ${a > 0.6 ? '#FFFFFF' : '#1B1F2A'}; font-size: 20px; font-weight: 800">${pct(x)}</span>`;
      }).join('');
      const nm = (C.standings.find(s => s.id === t) || {}).team || t;
      rows += `<div style="flex: 1; max-height: 110px; display: flex; align-items: center; gap: 12px; border-bottom: 1px solid ${LINE}"><span style="flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px">${chip(C.colors[t])}<span style="font-size: 21px; font-weight: 700; white-space: nowrap">${esc(nm)}</span></span>${cells}</div>`;
    });
    return frame(`${esc(C.name).toUpperCase()} TOURNAMENT · ${shortEyebrow(date)}`, 'Who Cuts Down the Nets?',
      `Chance to reach each round of the ${esc(C.name)} Tournament, with every game still to come played out on a neutral court. Teams drop off once they’re eliminated.`, rows);
  }

  // ---------------------------------------------------------------- Upset Alert / Stunner
  // u: {kind, date, wp, place, total, neutral, tv, win: side, lose: side}; side = {name, short, color, ap, rk, after, score, pred, home}
  function upset(u) {
    const stun = u.kind === 'stunner';
    const accent = stun ? '#E0262B' : '#FFC629', labtxt = stun ? '#FFFFFF' : '#1B1F2A';
    const hero = stun ? '#3A1418' : '#2B3346', hero2 = stun ? '#24151A' : '#1F2533';
    const word = stun ? 'STUNNER' : 'UPSET ALERT';
    const w = u.win, l = u.lose, P = Math.floor(u.wp * 100 + 0.5);
    const lcb = cdist(w.color, l.color) >= 120 ? l.color : '#C9CDD5';
    function srow(s, isw) {
      const pill = s.ap ? `<span style="font-size: 15px; font-weight: 800; padding: 3px 9px; border-radius: 999px; background: #E4E7EC; color: #1B1F2A">AP ${s.ap}</span>` : '';
      const at = !u.neutral && s.home ? `<span style="font-size: 22px; font-weight: 700; color: ${MUTED}">@</span>` : '';
      return `<div style="display: flex; align-items: center; gap: 16px; padding: 18px 22px; border-radius: 12px; ${isw ? 'background: #FFFFFF; border: 3px solid ' + s.color : 'border: 3px solid transparent'}">
<span style="width: 20px; height: 20px; border-radius: 50%; background: ${s.color}; border: 2px solid #00000026; flex-shrink: 0"></span>
<span style="flex: 1; display: flex; align-items: center; gap: 10px; min-width: 0">${at}<span style="font-size: ${s.name.length > 22 ? 28 : 36}px; font-weight: ${isw ? 800 : 500}; color: ${isw ? '#1B1F2A' : MUTED}; white-space: nowrap">${esc(s.name)}</span>${pill}</span>
<span style="width: 92px; text-align: right; font-family: 'Archivo Black', sans-serif; font-size: 54px; color: ${isw ? '#1B1F2A' : '#9AA0AC'}">${s.score}</span></div>`;
    }
    const stat = (big, small) => `<div style="flex: 1; display: flex; flex-direction: column; gap: 2px; padding: 18px 20px; border-radius: 12px; background: #FFFFFF; border: 1px solid ${LINE}"><span style="font-size: 13px; font-weight: 700; letter-spacing: 1.2px; color: ${MUTED}">${small}</span><span style="font-size: 24px; font-weight: 800; white-space: nowrap">${big}</span></div>`;
    function rkLine(s) {
      const d = s.rk && s.after ? s.rk - s.after : 0;
      const arr = d > 0 ? `<span style="color: ${TEAL}">▲ ${d}</span>` : d < 0 ? `<span style="color: ${DOWN}">▼ ${-d}</span>` : `<span style="color: #9AA0AC">–</span>`;
      return `<div style="flex: 1; display: flex; align-items: center; gap: 14px"><span style="width: 18px; height: 18px; border-radius: 50%; background: ${s.color}; border: 2px solid #00000026; flex-shrink: 0"></span><span style="font-size: 24px; font-weight: 800">${esc(s.short)}</span><span style="font-size: 24px; font-weight: 600; color: ${MUTED}">#${s.rk} →</span><span style="font-size: 30px; font-weight: 800">#${s.after ?? '?'}</span><span style="margin-left: auto; padding-right: 18px; font-family: 'Archivo Black', sans-serif; font-size: 30px">${arr}</span></div>`;
    }
    const projMargin = Math.round(l.pred - w.pred);
    const ord = u.place === 1 ? 'Biggest' : ordinal(u.place);
    const ordColor = lum(accent) < 165 ? accent : '#B8860B';
    const lname = (l.ap ? 'No. ' + l.ap + ' ' : '') + l.name;
    return `<div style="width: ${W}px; height: ${H}px; box-sizing: border-box; background: ${BG}; font-family: Inter, sans-serif; color: #FFFFFF; display: flex; flex-direction: column; overflow: hidden">
<div style="height: 30px; background: repeating-linear-gradient(-45deg, ${accent} 0 26px, #1B1F2A 26px 52px)"></div>
<div style="position: relative; height: 650px; box-sizing: border-box; padding: 52px 64px 0; background: radial-gradient(120% 90% at 85% 40%, ${hero} 0%, ${hero2} 70%, ${BG} 100%); overflow: hidden">
<div style="position: absolute; right: -30px; top: 40px; font-family: 'Archivo Black', sans-serif; font-size: 400px; line-height: 1; color: #FFFFFF; opacity: 0.08; letter-spacing: -10px">${P}%</div>
<div style="position: relative; display: flex; flex-direction: column; gap: 6px">
<div style="font-size: 20px; font-weight: 800; letter-spacing: 3px; color: ${ORANGE}">${longEyebrow(u.date)} · FINAL</div>
<div style="display: inline-flex; align-self: flex-start; margin-top: 10px; padding: 8px 20px 6px; background: ${accent}; transform: rotate(-3deg); font-family: 'Archivo Black', sans-serif; font-size: 76px; line-height: 1; color: ${labtxt}; box-shadow: 8px 8px 0 #00000055">${word}</div>
<div style="margin-top: 48px; font-family: 'Archivo Black', sans-serif; font-size: ${w.name.length < 16 ? 64 : w.name.length < 22 ? 54 : 44}px; line-height: 1.02">${esc(w.name)}</div>
<div style="font-size: 30px; font-weight: 600; color: #E6E8EE">had a</div>
<div style="display: flex; align-items: baseline; gap: 18px"><span style="font-family: 'Archivo Black', sans-serif; font-size: 170px; line-height: .95; color: #FFFFFF; text-shadow: 6px 6px 0 ${accent}">${P}%</span><span style="font-size: 30px; font-weight: 600; color: #E6E8EE; line-height: 1.25">chance to beat<br><b style="color: #FFFFFF">${esc(lname)}</b></span></div>
</div></div>
<div style="flex: 1; display: flex; flex-direction: column; justify-content: space-between; margin: 0 64px; padding: 22px 26px; background: ${CARD}; color: #1B1F2A; border-radius: 20px; min-height: 0">
<div style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 700; letter-spacing: 1.3px; color: ${MUTED}"><span>FINAL${u.neutral ? ' · NEUTRAL SITE' : ''}</span><span>${esc(u.tv || '')}</span></div>
<div style="display: flex; flex-direction: column; gap: 4px">${srow(w, true)}${srow(l, false)}</div>
<div style="display: flex; height: 32px; border-radius: 8px; overflow: hidden; font-size: 14px; font-weight: 800"><div style="width: ${(u.wp * 100).toFixed(1)}%; min-width: 56px; background: ${w.color}; color: ${lum(w.color) > 165 ? '#1B1F2A' : '#FFFFFF'}; display: flex; align-items: center; padding-left: 10px">${P}%</div><div style="flex: 1; background: ${lcb}; color: ${lum(lcb) > 165 ? '#1B1F2A' : '#FFFFFF'}; display: flex; align-items: center; justify-content: flex-end; padding-right: 10px">${100 - P}%</div></div>
<div style="display: flex; gap: 12px">${stat(`${esc(l.short)} by ${projMargin}`, 'PROJECTED')}${stat(`${esc(w.short)} by ${w.score - l.score}`, 'FINAL')}${stat(`<span style="color: ${ordColor}">${ord}</span> of ${u.total.toLocaleString('en-US')}`, 'BIGGEST UPSETS')}</div>
<div style="display: flex; flex-direction: column; gap: 10px; padding: 16px 20px; border-radius: 12px; background: #FFFFFF; border: 1px solid ${LINE}"><span style="font-size: 13px; font-weight: 700; letter-spacing: 1.2px; color: ${MUTED}">HAREBALL RANK CHANGE</span><div style="display: flex; gap: 20px">${rkLine(w)}<span style="width: 1px; background: ${LINE}"></span>${rkLine(l)}</div></div>
</div>
${footer('padding: 22px 64px 34px')}
</div>`;
  }

  // ---------------------------------------------------------------- HTML -> PNG
  let fontCSS = null;
  function toDataURL(blob) {
    return new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(blob); });
  }
  // The fonts are put inside each picture, so the PNG looks the same on any computer
  function fonts() {
    if (!fontCSS) {
      const get = f => fetch('assets/fonts/' + f).then(r => { if (!r.ok) throw new Error(f); return r.blob(); }).then(toDataURL);
      fontCSS = Promise.all([get('archivo-black-latin.woff2'), get('inter-latin.woff2')]).then(([a, i]) =>
        `@font-face{font-family:'Archivo Black';font-weight:400;src:url(${a}) format('woff2')}` +
        `@font-face{font-family:'Inter';font-weight:100 900;src:url(${i}) format('woff2')}`);
    }
    return fontCSS;
  }
  async function png(html) {
    const css = await fonts();
    const holder = document.createElement('div');
    holder.innerHTML = html;
    const xhtml = new XMLSerializer().serializeToString(holder);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><foreignObject x="0" y="0" width="${W}" height="${H}"><div xmlns="http://www.w3.org/1999/xhtml" style="width:${W}px;height:${H}px"><style>${css}</style>${xhtml}</div></foreignObject></svg>`;
    const img = new Image();
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    await img.decode();
    // Give the browser a moment to apply the embedded fonts before drawing
    await new Promise(r => setTimeout(r, 60));
    const canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0);
    return new Promise((res, rej) => canvas.toBlob(b => b ? res(b) : rej(new Error('png')), 'image/png'));
  }

  window.HBPosts = {topGames, top25, titleRace, finalScenarios, finish, nets, upset, png, confShape, W, H, FOOTER};
})();
