// Posting mode on a team page (team.html?id=..&post=1, opened from the Posting page's "Make a team post" box).
// Pick a stat and a list size: posts.js draws the graphic, and the caption is written here.
// team.html loads this file only in posting mode, so visitors never download it. Like the Posting page, it is
// unlisted, not private. The ranks come from stat_ranks.json (scripts/site_teams.py), same as the stats table.
(function () {
  const SIZES = [10, 15, 20, 25, 50], STANDOUT = 25, MAX_CAPTION = 280;
  const TAGS = {'Big Ten': ' #B1G', 'SEC': ' #SEC', 'ACC': ' #ACC', 'Big 12': ' #Big12', 'Big East': ' #BigEast'};
  const $ = id => document.getElementById(id);

  // For each stat: chip = button text, label = "#9 in the nation in ___", line = what it means, head = column title,
  // say = the caption's sentence, hi / lo = the caption's first line for a team near the top / bottom.
  const T = {
    tempo: {chip: 'Tempo', label: 'tempo', line: 'Adjusted possessions per 40 minutes', head: 'TEMPO', unit: '',
      say: v => `${v} possessions per 40 minutes (adjusted)`, hi: t => `${t} plays fast 🏃`, lo: t => `${t} takes its time 🐢`},
    efg_o: {chip: 'Effective FG%', label: 'effective FG percentage', line: 'Threes count as 1.5 makes', head: 'eFG%',
      say: v => `${v} effective field goal percentage`, hi: t => `${t} makes its shots count 🎯`, lo: t => `Shots aren’t falling for ${t} 🧊`},
    efg_d: {chip: 'Effective FG% defense', label: 'effective FG% defense', line: 'Threes count as 1.5 makes', head: 'OPP eFG%',
      say: v => `Opponents have a ${v} effective field goal percentage`, hi: t => `Good looks are hard to find against ${t} 🔒`, lo: t => `Opponents are making shots against ${t} 👀`},
    to_o: {chip: 'Turnover rate', label: 'turnover rate', line: 'Turnovers per 100 possessions', head: 'TO RATE', unit: '',
      say: v => `${v} turnovers per 100 possessions`, hi: t => `${t} takes care of the ball 🤲`, lo: t => `Turnovers are a problem for ${t} 😬`},
    to_d: {chip: 'Turnovers forced', label: 'forcing turnovers', line: 'Opponents’ turnovers per 100 possessions', head: 'FORCED', unit: '',
      say: v => `Opponents turn it over ${v} times per 100 possessions`, hi: t => `${t} takes the ball away 🧤`, lo: t => `Opponents hang on to the ball against ${t} 👀`},
    orb_o: {chip: 'Offensive rebounding', label: 'offensive rebounding', line: 'Share of their own misses they rebound', head: 'OR%',
      say: v => `They rebound ${v} of their own misses`, hi: t => `${t} owns the offensive glass 💪`, lo: t => `${t} doesn’t get many second chances 👀`},
    orb_d: {chip: 'Defensive rebounding', label: 'defensive rebounding', line: 'Share of misses opponents get back', head: 'OPP OR%',
      say: v => `Opponents get back just ${v} of their misses`, mid: v => `Opponents get back ${v} of their misses`, hi: t => `One and done against ${t} 💪`, lo: t => `${t} gives up second chances 👀`},
    ftr_o: {chip: 'FT rate', label: 'free throw rate', line: 'Free throw attempts per 100 shots', head: 'FT RATE', unit: '',
      say: v => `${v} free throw attempts per 100 shots`, hi: t => `${t} lives at the free throw line 🏀`, lo: t => `${t} doesn’t get to the line much 👀`},
    ftr_d: {chip: 'FT rate allowed', label: 'free throw rate allowed', line: 'Opponents’ free throw attempts per 100 shots', head: 'FT RATE', unit: '',
      say: v => `Opponents get ${v} free throw attempts per 100 shots`, hi: t => `${t} defends without fouling 🔒`, lo: t => `${t} sends opponents to the line 👀`},
    p2_o: {chip: '2-point %', label: '2-point percentage', head: '2P%',
      say: v => `${v} on 2-pointers`, hi: t => `${t} finishes inside the arc 🎯`, lo: t => `2-pointers aren’t falling for ${t} 🧊`},
    p2_d: {chip: '2-point % defense', label: '2-point percentage defense', line: 'What opponents shoot on 2-pointers', head: 'OPP 2P%',
      say: v => `Opponents shoot ${v} on 2-pointers`, hi: t => `Nothing easy inside against ${t} 🔒`, lo: t => `Opponents score inside against ${t} 👀`},
    p3_o: {chip: '3-point %', label: '3-point percentage', head: '3P%',
      say: v => `${v} from three`, hi: t => `${t} can really shoot it 🎯`, lo: t => `Threes aren’t falling for ${t} 🧊`},
    p3_d: {chip: '3-point % defense', label: '3-point percentage defense', line: 'What opponents shoot from three', head: 'OPP 3P%',
      say: v => `Opponents shoot ${v} from three`, hi: t => `Threes don’t fall against ${t} 🔒`, lo: t => `Opponents are hitting threes against ${t} 👀`},
    ft_o: {chip: 'Free throw %', label: 'free throw percentage', head: 'FT%',
      say: v => `${v} at the free throw line`, hi: t => `Automatic at the line: ${t} 🎯`, lo: t => `Free throws are an adventure for ${t} 😬`},
    ft_d: {chip: 'Opponents’ free throw %', label: 'opponents’ free throw %', line: 'Lowest is first', head: 'OPP FT%',
      say: v => `Opponents shoot ${v} at the free throw line`, hi: t => `Opponents miss free throws against ${t} 👀`, lo: t => `Opponents don’t miss free throws against ${t} 👀`},
    r3_o: {chip: '3-point rate', label: '3-point rate', line: 'Share of their shots that are threes', head: '3P RATE',
      say: v => `${v} of their shots are threes`, hi: t => `${t} lets it fly 🚀`, lo: t => `${t} doesn’t live by the three 👀`},
    r3_d: {chip: '3-point rate allowed', label: '3-point rate allowed', line: 'Share of opponents’ shots that are threes', head: '3P RATE',
      say: v => `${v} of their opponents’ shots are threes`, hi: t => `${t} runs teams off the 3-point line 🔒`, lo: t => `Opponents let it fly against ${t} 👀`},
    ast_o: {chip: 'Assist rate', label: 'assist rate', line: 'Share of made shots with an assist', head: 'AST RATE',
      say: v => `An assist on ${v} of their made shots`, hi: t => `${t} shares the ball 🤝`, lo: t => `${t} creates its own shots 👀`},
    ast_d: {chip: 'Assist rate allowed', label: 'assist rate allowed', line: 'Share of opponents’ made shots with an assist', head: 'AST RATE',
      say: v => `An assist on ${v} of their opponents’ made shots`, hi: t => `${t} makes you beat them one-on-one 🔒`, lo: t => `Opponents move the ball against ${t} 👀`},
    blk_o: {chip: 'Avoiding blocks', label: 'avoiding blocked shots', line: 'Share of their 2-point shots that get blocked', head: 'BLOCKED',
      say: v => `${v} of their 2-point shots get blocked`, hi: t => `${t} rarely gets its shot blocked 👀`, lo: t => `${t} gets a lot of shots blocked 😬`},
    blk_d: {chip: 'Block rate', label: 'block rate', line: 'Share of opponents’ 2-point shots they block', head: 'BLK RATE',
      say: v => `They block ${v} of opponents’ 2-point shots`, hi: t => `${t} protects the rim 🚫`, lo: t => `${t} doesn’t block many shots 👀`},
    stl_o: {chip: 'Avoiding steals', label: 'avoiding steals', line: 'Steals by opponents per 100 possessions', head: 'STOLEN', unit: '',
      say: v => `Opponents get ${v} steals per 100 possessions`, hi: t => `Good luck stealing it from ${t} 🤲`, lo: t => `${t} gets its pocket picked 😬`},
    stl_d: {chip: 'Steal rate', label: 'steal rate', line: 'Steals per 100 opponent possessions', head: 'STL RATE', unit: '',
      say: v => `${v} steals per 100 opponent possessions`, hi: t => `${t} has quick hands 🧤`, lo: t => `${t} doesn’t get many steals 👀`},
  };
  const unit = k => (T[k].unit === undefined ? '%' : T[k].unit);

  // Which end of the list the team is on, if either (both ends stop at the biggest list)
  const MAX = SIZES[SIZES.length - 1];
  const sideOf = (rk, n) => (rk <= MAX ? 'top' : rk > n - MAX ? 'bottom' : null);
  const depth = (rk, n) => Math.min(rk, n - rk + 1);   // places from the nearer end
  const fits = (rk, n) => SIZES.filter(z => z >= depth(rk, n));

  // The team's next game, when it's within a week
  function nextGame(team) {
    const today = HB.today(), g = team.schedule.find(x => !x.res && x.d >= today);
    return g && g.opp_d1 && g.d <= HB.addDays(today, 6) ? g : null;
  }
  function caption(key, me, n, avg, side, ranks, R, team) {
    const t = T[key], v = me.v.toFixed(1) + unit(key), place = HBPosts.ordinal(me.rk);
    const open = side === 'top' ? t.hi(me.name) : side === 'bottom' ? t.lo(me.name) : `${me.name} by the numbers 🏀`;
    const [say, rank] = [(side === 'top' ? t.say : t.mid || t.say)(v), side === 'top' ? `${place} in the nation` : `${place} of ${n} teams`];
    const named = ['p2_o', 'p3_o', 'ft_o', 'tempo'].includes(key) || side === 'top' ? '' : ` in ${t.label}`;
    const main = `${open}\n\n${say}, ${rank}${named} (games vs. D-I teams, through ${HB.shortMonthDay(R.through)}).`;
    // An opponent at the same end of the list makes the better second line; otherwise the D-I average
    const g = nextGame(team), opp = g && ranks[g.opp];
    const met = opp && side && sideOf(opp, n) === side && depth(opp, n) <= STANDOUT;
    const more = met ? `\n\nNext up: ${g.opp_name} on ${HB.parseDay(g.d).toLocaleDateString('en-US', {weekday: 'long'})}. They’re ${HBPosts.ordinal(opp)}.`
      : ` The D-I average is ${avg.toFixed(1)}${unit(key)}.`;
    const tags = `\n\n${((TAGS[me.conf] || '') + ' #CBB').trim()}`;
    const full = main + more + tags;
    return [...full].length <= MAX_CAPTION ? full : main + tags;
  }

  const STYLE = `
  .pm-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; background: var(--orange-soft); border-radius: 12px; padding: 12px 16px; font-size: 15px; }
  .pm-bar b { color: var(--orange); }
  .pm-picks { display: flex; flex-wrap: wrap; gap: 8px; }
  .pm-picks button, .pm-sizes button { min-height: 40px; border: 1px solid var(--border); background: var(--surface); color: var(--text); font: 600 13px Inter, sans-serif; cursor: pointer; }
  .pm-picks button { padding: 0 12px; border-radius: 999px; }
  .pm-sizes { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .pm-sizes button { min-width: 44px; padding: 0 12px; border-radius: 9px; font-size: 14px; }
  .pm-sizes .ends { display: flex; margin-right: 10px; }
  .pm-sizes .ends button:first-child { border-radius: 9px 0 0 9px; }
  .pm-sizes .ends button:last-child { border-radius: 0 9px 9px 0; border-left: 0; }
  .pm-picks button[aria-pressed="true"], .pm-sizes button[aria-pressed="true"] { background: #0E7C7B; border-color: #0E7C7B; color: #FFFFFF; }
  .pm-sizes button:disabled { opacity: .45; cursor: default; }
  .posting .stat-table td button { width: 100%; font: inherit; color: inherit; text-align: right; background: none; border: 1px solid var(--border); border-radius: 8px; padding: 6px 8px; cursor: pointer; }
  .posting .stat-table td { padding: 2px 3px; }
  .posting .stat-table .sec td { padding: 12px 8px 4px; }
  .posting .stat-table td button:hover { border-color: var(--teal); }
  .posting .stat-table td button[aria-pressed="true"] { border-color: var(--teal); box-shadow: inset 0 0 0 2px var(--teal); font-weight: 800; }
  .pm-pic { width: 400px; max-width: 100%; aspect-ratio: 4 / 5; align-self: center; border-radius: 10px; overflow: hidden; background: #1B1F2A; position: relative; }
  .pm-pic img { width: 100%; height: 100%; display: block; }
  .pm-pic .fallback { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
  .pm-cap { width: 100%; min-height: 190px; resize: vertical; border: 1px solid var(--border); border-radius: 10px; background: var(--surface2); color: var(--text); padding: 12px 14px; font: 14px/1.5 Inter, sans-serif; }
  .pm-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
  .pm-foot .over { color: var(--bad); font-weight: 700; }`;

  // team: the team page's data; R: stat_ranks.json
  function start(team, R) {
    const style = document.createElement('style');
    style.textContent = STYLE;
    document.head.appendChild(style);
    document.body.classList.add('posting');
    const ranks = {};   // stat -> {team id: rank}
    Object.entries(R.stats).forEach(([k, s]) => { ranks[k] = {}; s.rows.forEach((r, i) => { ranks[k][r[0]] = i + 1; }); });
    const keys = Object.keys(T).filter(k => ranks[k] && ranks[k][team.id]);
    if (!keys.length) { $('pm-note').textContent = 'No stats for this team yet.'; return; }
    const count = k => R.stats[k].rows.length;
    const far = k => depth(ranks[k][team.id], count(k));
    const state = {key: HB.param('stat'), size: Number(HB.param('n'))};
    if (!keys.includes(state.key)) state.key = keys.slice().sort((a, b) => far(a) - far(b))[0];

    // Shortcuts: every stat where the team is in the national top or bottom 25, best rank first
    const best = keys.filter(k => far(k) <= STANDOUT).sort((a, b) => ranks[a][team.id] - ranks[b][team.id]);
    $('pm-picks').innerHTML = best.map(k => `<button type="button" data-k="${k}">#${ranks[k][team.id]} ${T[k].chip}</button>`).join('');
    $('pm-picks-box').hidden = !best.length;
    // The stats table's cells become buttons
    document.querySelectorAll('#stats td[data-k]').forEach(td => {
      if (!keys.includes(td.dataset.k)) return;
      td.innerHTML = `<button type="button" data-k="${td.dataset.k}" aria-label="Post ${HB.esc(T[td.dataset.k].chip)}, ranked ${ranks[td.dataset.k][team.id]}">${td.innerHTML}</button>`;
    });
    document.querySelectorAll('button[data-k]').forEach(b => b.addEventListener('click', () => { state.key = b.dataset.k; state.size = 0; draw(); }));
    $('pm-sizes').addEventListener('click', e => {
      const b = e.target.closest('button[data-n]');
      if (b && !b.disabled) { state.size = Number(b.dataset.n); draw(); $('pm-sizes').querySelector(`[data-n="${state.size}"]`).focus(); }
    });
    const cap = $('pm-cap');
    const recount = () => { const n = [...cap.value].length; $('pm-count').textContent = `${n} / ${MAX_CAPTION} characters`; $('pm-count').classList.toggle('over', n > MAX_CAPTION); };
    cap.addEventListener('input', recount);
    $('pm-copy').addEventListener('click', () => {
      const b = $('pm-copy');
      navigator.clipboard.writeText(cap.value).then(() => { b.textContent = 'Copied!'; setTimeout(() => { b.textContent = 'Copy caption'; }, 1800); })
        .catch(() => { cap.select(); b.textContent = 'Press Ctrl+C'; });
    });
    let seq = 0, url = null, file = '', shown = '';
    $('pm-dl').addEventListener('click', () => {
      const a = document.createElement('a');
      a.href = url; a.download = file;
      document.body.appendChild(a); a.click(); a.remove();
    });

    function draw() {
      const k = state.key, S = R.stats[k], n = S.rows.length, rk = ranks[k][team.id], side = sideOf(rk, n), ok = side ? fits(rk, n) : [];
      if (!ok.includes(state.size)) state.size = ok[0] || 0;
      HB.setParam('stat', k);
      HB.setParam('n', state.size || '');
      document.querySelectorAll('button[data-k]').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
      $('pm-title').textContent = `${team.team} · ${T[k].chip}`;
      // The team decides the end: a top-50 team can't be on a bottom list
      $('pm-sizes').innerHTML = '<span class="ends" role="group" aria-label="Top or bottom of the list">' +
        [['top', 'Top'], ['bottom', 'Bottom']].map(([s, name]) => `<button type="button" aria-pressed="${s === side}"${s === side ? '' : ' disabled'}>${name}</button>`).join('') + '</span>' +
        SIZES.map(z => `<button type="button" data-n="${z}" aria-pressed="${z === state.size}"${ok.includes(z) ? '' : ' disabled'}>${z}</button>`).join('');
      $('pm-note').hidden = !!side && state.size < 50;
      $('pm-note').textContent = side ? 'A list of 50 is too small to read, so it shows the teams around them.'
        : `${team.team} isn’t in the top or bottom 50 in this stat, so the graphic shows the teams around them.`;
      const rows = S.rows.map((r, i) => {
        const [name, conf, color, alt] = R.teams[r[0]] || [r[0], '', null, null];
        return {id: r[0], rk: i + 1, name, conf, color: color || '#888888', alt, v: r[1], made: r[2], att: r[3]};
      });
      const html = HBPosts.teamStat({through: R.through, team: team.id, side, size: state.size, rows, avg: S.avg,
        label: T[k].label, line: T[k].line, head: T[k].head, unit: unit(k)});
      if (shown !== k) { cap.value = caption(k, rows[rk - 1], n, S.avg, side, ranks[k], R, team); shown = k; recount(); }   // a new size keeps your edits
      file = `hareball-${team.team.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}-${k.replace('_o', '').replace('_d', '-defense')}-${R.through}.png`;
      const mine = ++seq, pic = $('pm-pic');
      $('pm-dl').disabled = true;
      HBPosts.png(html).then(b => {
        if (mine !== seq) return;
        if (url) URL.revokeObjectURL(url);
        url = URL.createObjectURL(b);
        pic.innerHTML = `<a href="${url}" target="_blank" title="See it full size"><img src="${url}" alt="${HB.esc(team.team)} ${HB.esc(T[k].label)} graphic"></a>`;
        $('pm-dl').disabled = false;
      }).catch(() => {
        if (mine !== seq) return;
        pic.innerHTML = `<div class="fallback" style="transform: scale(${pic.clientWidth / HBPosts.W})">${html}</div>`;
        $('pm-dl').title = 'Downloading needs Chrome, Edge or Firefox';
      });
    }
    draw();
  }

  window.HBTeamPost = {start, caption, STATS: T, sideOf, fits};
})();
