// Shared pieces for every Hareball page: header, theme, data loading and formatting.
(function () {
  const SPORT = 'mbb';
  const NAV = [
    {href: 'index.html', label: 'Rankings', key: 'rankings'},
    {href: 'conferences.html', label: 'Conferences', key: 'conferences'},
    {href: 'games.html', label: 'Games', key: 'games'},
    {href: 'guide.html', label: 'Viewing guide', key: 'guide'},
    {href: 'track.html', label: 'Track record', key: 'track'},
  ];
  const LOGO = '<svg viewBox="56 18 128 164" width="34" height="44" aria-hidden="true">' +
    '<g transform="translate(92 70) rotate(-12)"><ellipse class="stroke" rx="16" ry="44" fill="#A98467" stroke-width="7"/><path d="M-11.4 -31A16 44 0 0 1 11.4 -31Z" fill="#1B1F2A"/></g>' +
    '<g transform="translate(148 70) rotate(14)"><ellipse class="stroke" rx="16" ry="44" fill="#A98467" stroke-width="7"/><path d="M-11.4 -31A16 44 0 0 1 11.4 -31Z" fill="#1B1F2A"/></g>' +
    '<ellipse class="stroke" cx="120" cy="130" rx="54" ry="48" fill="#A98467" stroke-width="7"/><ellipse cx="120" cy="158" rx="28" ry="18" fill="#EBDCC6"/>' +
    '<circle cx="101" cy="130" r="9" fill="#1B1F2A"/><circle cx="139" cy="130" r="9" fill="#1B1F2A"/>' +
    '<path d="M112 148Q120 143 128 148Q120 159 112 148Z" fill="#EFA79A" stroke="#1B1F2A" stroke-width="3"/></svg>';

  // ---- theme: the visitor's choice is remembered; otherwise follow their device
  function savedTheme() { try { return localStorage.getItem('hb-theme'); } catch (e) { return null; } }
  function currentTheme() {
    return savedTheme() || (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  }
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    const b = document.getElementById('theme-btn');
    if (b) b.textContent = t === 'dark' ? 'Light mode' : 'Dark mode';
  }
  applyTheme(currentTheme());

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  }

  function header(active) {
    const nav = NAV.map(n => `<a href="${n.href}"${n.key === active ? ' aria-current="page"' : ''}>${n.label}</a>`).join('');
    const el = document.createElement('header');
    el.className = 'site-header';
    el.innerHTML = `<div class="inner">
      <a class="brand" href="index.html" aria-label="Hareball home">${LOGO}<span class="word">HAREBALL</span></a>
      <span class="sport-chip">Men's basketball</span>
      <nav class="site-nav" aria-label="Main">${nav}
        <button type="button" class="btn" id="theme-btn" aria-label="Switch light or dark mode"></button>
      </nav></div>`;
    document.body.prepend(el);
    // The Postseason link shows once this season's tournaments are on ESPN's schedule (from Selection Sunday)
    meta().then(m => {
      const sp = m.sports[SPORT];
      const cur = sp && sp.seasons.find(x => x.season === sp.current);
      if (!(cur && cur.postseason) && active !== 'postseason') return;
      const a = document.createElement('a');
      a.href = 'postseason.html';
      a.textContent = 'Postseason';
      if (active === 'postseason') a.setAttribute('aria-current', 'page');
      el.querySelector('.site-nav').insertBefore(a, document.getElementById('theme-btn'));
    }).catch(() => {});
    document.getElementById('theme-btn').addEventListener('click', () => {
      const t = currentTheme() === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('hb-theme', t); } catch (e) { /* private mode */ }
      applyTheme(t);
    });
    applyTheme(currentTheme());
  }

  function updatedDate(meta) {
    const up = meta && meta.updated ? new Date(meta.updated.replace(/([+-]\d\d)(\d\d)$/, '$1:$2')) : null;
    return up && !isNaN(up) ? up : null;
  }
  // "5:45 PM" today, or "Dec 15, 5:45 PM" on another day
  function updatedText(meta) {
    const up = updatedDate(meta);
    if (!up) return '';
    const same = up.toDateString() === new Date().toDateString();
    return up.toLocaleString(undefined, same ? {hour: 'numeric', minute: '2-digit'} : {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'});
  }
  function footer(meta) {
    const f = document.createElement('footer');
    f.className = 'site-foot';
    const up = updatedDate(meta);
    f.textContent = 'Data from ESPN. Ratings use Division I games only.' +
      (up ? ` Updated ${up.toLocaleString(undefined, {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'})}.` : '');
    document.body.appendChild(f);
  }

  // ---- data
  let metaPromise = null;
  let highNames = ['ACC', 'Big 12', 'Big East', 'Big Ten', 'SEC'];   // replaced by the setting in meta.json
  function meta() {
    if (!metaPromise) {
      metaPromise = fetch('data/meta.json?t=' + Math.floor(Date.now() / 60000), {cache: 'no-cache'})
        .then(r => { if (!r.ok) throw new Error('meta'); return r.json(); })
        .then(m => { const sp = m.sports && m.sports[SPORT]; if (sp && sp.high_major) highNames = sp.high_major; return m; });
    }
    return metaPromise;
  }
  function load(path) {
    return meta().then(m => fetch(`data/${SPORT}/${path}?v=${encodeURIComponent(m.updated)}`))
      .then(r => { if (!r.ok) throw new Error(path); return r.json(); });
  }

  // ---- dates and times (shown in the visitor's own time zone)
  function parseDay(iso) { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); }
  function dayLabel(iso, opts) {
    return parseDay(iso).toLocaleDateString('en-US', opts || {weekday: 'short', month: 'short', day: 'numeric'});
  }
  function longDay(iso) {
    return parseDay(iso).toLocaleDateString('en-US', {weekday: 'long'}) + ', ' + shortMonthDay(iso);
  }
  function shortMonthDay(iso) {
    const d = parseDay(iso);
    const m = d.toLocaleDateString('en-US', {month: 'short'});
    return (m === 'May' ? 'May ' : m + '. ') + d.getDate();
  }
  function timeText(utc) {
    if (!utc) return 'Time TBA';
    return new Date(utc).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});
  }
  function tzName() {
    try {
      const p = new Intl.DateTimeFormat('en-US', {timeZoneName: 'short'}).formatToParts(new Date());
      return (p.find(x => x.type === 'timeZoneName') || {}).value || 'your time';
    } catch (e) { return 'your time'; }
  }
  // Today's slate in the visitor's own time zone; games before 5 AM still count as last night
  function today() {
    const d = new Date(Date.now() - 5 * 3600000);
    return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
  }
  function addDays(iso, n) {
    const d = parseDay(iso); d.setDate(d.getDate() + n);
    return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
  }

  // ---- URL state (so a view can be shared or bookmarked)
  function param(name) { return new URLSearchParams(location.search).get(name); }
  function setParam(name, value) {
    const u = new URL(location.href);
    if (value === null || value === undefined || value === '') u.searchParams.delete(name); else u.searchParams.set(name, value);
    history.replaceState(null, '', u);
  }

  // ---- shared game helpers
  function isHigh(side) { return !!side.high; }
  function confFilterOptions(confs) {
    return [{value: 'all', label: 'All Division I'},
      {value: 'high', label: `High major (${highNames.join(', ')})`},
      {value: 'mid', label: 'Mid major (all other conferences)'},
      {value: 'top25', label: 'Top 25 (AP poll)'}].concat(confs.map(c => ({value: c, label: c})));
  }
  function matchesFilter(g, f) {
    const a = g.away, h = g.home;
    if (f === 'all') return true;
    if (f === 'high') return isHigh(a) || isHigh(h);
    if (f === 'mid') return (a.d1 && !isHigh(a)) || (h.d1 && !isHigh(h));
    if (f === 'top25') return !!(a.ap || h.ap);
    return a.conf === f || h.conf === f;
  }
  // Link to a team's page (season left off = the current season)
  function confUrl(slug, season) { return `conference.html?c=${encodeURIComponent(slug)}` + (season ? `&season=${season}` : ''); }
  function teamUrl(id, season) { return `team.html?id=${encodeURIComponent(id)}` + (season ? `&season=${season}` : ''); }
  // CSS classes for a game/team tag: conference tournaments teal, each postseason tournament its own color
  function tagClass(tag) {
    const k = {NCAA: 'ncaa', NIT: 'nit', Crown: 'crown', CBI: 'cbi'}[tag];
    return k ? 'post t-' + k : String(tag).endsWith('Tourney') ? 'conf' : 'post';
  }

  function teamLink(id, name, season, cls) {
    if (!id) return esc(name);
    return `<a class="tlink${cls ? ' ' + cls : ''}" href="${teamUrl(id, season)}">${esc(name)}</a>`;
  }
  function fmt1(x) { return x === null || x === undefined ? '' : Number(x).toFixed(1); }

  window.HB = {SPORT, header, footer, meta, load, esc, dayLabel, longDay, shortMonthDay, timeText, tzName, addDays,
    param, setParam, today, updatedText, confFilterOptions, matchesFilter, fmt1, parseDay, confUrl, teamUrl, teamLink, tagClass};
})();
