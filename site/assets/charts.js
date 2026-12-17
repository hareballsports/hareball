/* Hareball line charts (plain SVG). One axis, thin lines, a crosshair and tooltip on hover or touch.
   HB.lineChart(el, opts)
     opts.dates   ['2026-12-01', ...]           x values (one per point)
     opts.series  [{id, name, vals: [n|null]}]  one line per series
     opts.invert  true for ranks (1 at the top)
     opts.yMin, opts.yMax, opts.yTicks         y range and tick values
     opts.endLabels  write each series' name at its last point
     opts.highlight  id of the series to draw in color (others gray) when there are several
     opts.tip(i, s)  tooltip HTML for point i of series s (the highlighted series, if one is picked)
     opts.onPick(id) called when a line is clicked to highlight it (null = cleared)
     opts.label      text for screen readers */
(function () {
  const NS = 'http://www.w3.org/2000/svg';

  function lineChart(el, o) {
    function draw() {
      const W = Math.max(el.clientWidth, 300);
      const H = o.height || 260;
      const m = {l: 40, r: o.endLabels ? 118 : 16, t: 12, b: 28};
      const iw = W - m.l - m.r, ih = H - m.t - m.b;
      const n = o.dates.length;
      const x = i => m.l + (n <= 1 ? iw / 2 : (i / (n - 1)) * iw);
      const y = v => m.t + (o.invert ? (v - o.yMin) / (o.yMax - o.yMin) : (o.yMax - v) / (o.yMax - o.yMin)) * ih;
      const many = o.series.length > 1;
      let hi = o.highlight || null;

      // x ticks: about one per 60 px, on whole days
      const step = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(iw / 70))));
      const xt = [];
      for (let i = 0; i < n; i += step) xt.push(i);
      const grid = (o.yTicks || []).map(v => `<line class="gridline" x1="${m.l}" x2="${m.l + iw}" y1="${y(v)}" y2="${y(v)}"/>` +
        `<text class="axis" x="${m.l - 8}" y="${y(v) + 4}" text-anchor="end">${o.yFmt ? o.yFmt(v) : v}</text>`).join('');
      const xlab = xt.map(i => `<text class="axis" x="${x(i)}" y="${H - 8}" text-anchor="middle">${HB.shortMonthDay(o.dates[i]).replace('. ', ' ')}</text>`).join('');

      function path(s) {
        let d = '', pen = false;
        s.vals.forEach((v, i) => {
          if (v === null || v === undefined) { pen = false; return; }
          d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1);
          pen = true;
        });
        return d;
      }
      function lastIdx(s) { for (let i = s.vals.length - 1; i >= 0; i--) if (s.vals[i] != null) return i; return -1; }
      function lines() {
        const order = o.series.slice().sort((a, b) => (a.id === hi) - (b.id === hi));
        return order.map(s => {
          const cls = !many ? 'line' : hi === null ? 'line' : s.id === hi ? 'line hi' : 'line dim';
          const li = lastIdx(s);
          const lab = o.endLabels && li >= 0
            ? `<text class="endlab${s.id === hi ? ' hi' : ''}" x="${x(li) + 8}" y="${y(s.vals[li]) + 4}">${HB.esc(s.name)}</text>` : '';
          return `<path class="${cls}" d="${path(s)}" data-id="${HB.esc(s.id)}"/>${lab}`;
        }).join('');
      }
      el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${HB.esc(o.label || '')}">
        <g>${grid}${xlab}</g><g class="lines">${lines()}</g>
        <line class="cross" x1="0" x2="0" y1="${m.t}" y2="${m.t + ih}" visibility="hidden"/>
        <circle class="dotm" r="5" visibility="hidden"/>
        <rect x="${m.l}" y="${m.t}" width="${iw}" height="${ih}" fill="transparent" style="cursor: crosshair"/></svg>
        <div class="tip" hidden></div>`;
      const svg = el.querySelector('svg'), cross = svg.querySelector('.cross'), dot = svg.querySelector('.dotm');
      const tip = el.querySelector('.tip'), area = svg.querySelector('rect'), g = svg.querySelector('.lines');

      function move(ev) {
        const r = svg.getBoundingClientRect();
        const px = (ev.clientX - r.left) * (W / r.width), py = (ev.clientY - r.top) * (H / r.height);
        const i = Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / iw) * (n - 1))));
        // the series closest to the pointer at this date (or the only one)
        let best = null, bd = Infinity;
        const locked = o.highlight != null && o.series.find(s => s.id === o.highlight && s.vals[i] != null);
        if (locked) { best = locked; bd = 0; }
        if (!locked) o.series.forEach(s => {
          const v = s.vals[i];
          if (v == null) return;
          const d = Math.abs(y(v) - py);
          if (d < bd) { bd = d; best = s; }
        });
        if (!best) return;
        if (many && o.highlight == null && best.id !== hi) { hi = best.id; g.innerHTML = lines(); }
        cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('visibility', 'visible');
        dot.setAttribute('cx', x(i)); dot.setAttribute('cy', y(best.vals[i])); dot.setAttribute('visibility', 'visible');
        tip.hidden = false;
        tip.innerHTML = o.tip(i, best);
        const left = x(i) * (r.width / W), top = y(best.vals[i]) * (r.height / H);
        tip.style.left = Math.min(Math.max(0, left + 12), r.width - tip.offsetWidth) + 'px';
        tip.style.top = Math.max(0, top - tip.offsetHeight - 10) + 'px';
      }
      function leave() {
        cross.setAttribute('visibility', 'hidden'); dot.setAttribute('visibility', 'hidden'); tip.hidden = true;
        if (many && o.highlight == null && hi !== null) { hi = null; g.innerHTML = lines(); }
      }
      area.addEventListener('pointermove', move);
      // Click (or tap) a line to keep it highlighted; click it again to let go
      area.addEventListener('click', ev => {
        if (!many) return;
        const r = svg.getBoundingClientRect();
        const px = (ev.clientX - r.left) * (W / r.width), py = (ev.clientY - r.top) * (H / r.height);
        const i = Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / iw) * (n - 1))));
        let best = null, bd = Infinity;
        o.series.forEach(s => {
          const v = s.vals[i];
          if (v == null) return;
          const d = Math.abs(y(v) - py);
          if (d < bd) { bd = d; best = s; }
        });
        if (!best) return;
        o.highlight = o.highlight === best.id ? null : best.id;
        hi = o.highlight;
        g.innerHTML = lines();
        if (o.onPick) o.onPick(o.highlight);
        move(ev);
      });
      area.addEventListener('pointerleave', leave);
    }
    draw();
    let w = el.clientWidth;
    window.addEventListener('resize', () => { if (el.clientWidth !== w) { w = el.clientWidth; draw(); } });
    return {redraw(next) { Object.assign(o, next); draw(); }};
  }

  HB.lineChart = lineChart;
})();
