/* market-research-os · lieflat charts · by Mindhalla
   Ports of Lieflat Charts templates (PolyForm Noncommercial 1.0.0, see LICENSE next to this file).
   One renderer per engine chart type; each follows the geometry of the template named in its header.
   Usage: an svg[data-chart] followed by a JSON script element with the spec, then lieflat.renderAll(). */
(function (root) {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var W = 560, H = 320;

  // ── tokens (mono-tokens.js utilities) ──
  function el(p, t, a) { var n = document.createElementNS(NS, t); for (var k in a) n.setAttribute(k, a[k]); p.appendChild(n); return n; }
  // labels below 9.5 units were unreadable once the 560-wide canvas shrank into a card
  function txt(p, a, s) { if (a['font-size'] < 9.5) { a['font-size'] = Math.min(10, a['font-size'] + 1.75); if (a['letter-spacing']) a['letter-spacing'] = '.02em'; } var n = el(p, 'text', a); n.textContent = s; return n; }
  function tip(n, s) { var t = document.createElementNS(NS, 'title'); t.textContent = s; n.appendChild(t); return n; }
  function rnd(i, k) { return Math.abs(((i * 73856093) ^ (k * 19349663)) % 1000) / 1000; }
  var D2R = Math.PI / 180;
  function pol(cx, cy, r, deg) { return [cx + r * Math.cos(deg * D2R), cy + r * Math.sin(deg * D2R)]; }
  function delay(s) { return 'animation-delay:' + s.toFixed(3) + 's'; }

  // ── Russian number formatting ──
  var NB = ' ';
  function ru(v, d) {
    if (v === null || v === undefined || isNaN(v)) return '—';
    d = d === undefined ? (Math.abs(v) < 10 && v % 1 ? 1 : 0) : d;
    var neg = v < 0, s = Math.abs(v).toFixed(d).split('.');
    var intp = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, NB);
    return (neg ? '−' : '') + intp + (s[1] ? ',' + s[1] : '');
  }
  var CUR = { RUB: '₽', USD: '$', EUR: '€', KZT: '₸', TRY: '₺', GBP: '£' };
  function money(v, cur) {
    var a = Math.abs(v), unit = '', x = v;
    if (a >= 1e12) { x = v / 1e12; unit = ' трлн'; } else if (a >= 1e9) { x = v / 1e9; unit = ' млрд'; }
    else if (a >= 1e6) { x = v / 1e6; unit = ' млн'; } else if (a >= 1e4) { x = v / 1e3; unit = ' тыс.'; }
    var d = Math.abs(x) >= 100 ? 0 : Math.abs(x) >= 10 ? 1 : 2;
    var out = ru(x, unit ? d : (Math.abs(x) % 1 ? 1 : 0)).replace(/,0+$/, '') + unit.replace(' ', NB);
    return cur ? out + NB + (CUR[cur] || cur) : out;
  }
  function fmt(v, spec) { if (spec && spec.unit === 'share') return pct(v); return spec && spec.currency ? money(v, spec.currency) : money(v, null); }
  function pct(v) { var x = Math.round(v * 1000) / 10; return ru(x, x % 1 ? 1 : 0) + NB + '%'; }
  // a "nice" unit so that max/unit is about n (1, 2, 5 × 10^k)
  function nice(max, n) {
    if (!(max > 0)) return 1;
    var raw = max / n, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p;
    return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * p;
  }
  function clip(s, n) { s = String(s); return s.length <= n ? s : s.slice(0, n - 1) + '…'; }
  function label(p, a, s, n, full) { var t = txt(p, a, clip(s, n)); if (String(s).length > n || full) tip(t, full || s); return t; }
  // two lines at a word boundary; each is clipped only if a single word is longer than the column
  function wrap2(s, cap) {
    var w = String(s).split(' '), a = '';
    while (w.length && (!a || (a + ' ' + w[0]).length <= cap)) a += (a ? ' ' : '') + w.shift();
    return [a, w.join(' ')];
  }
  function halo(T) { return 'paint-order:stroke;stroke:' + T.BG + ';stroke-width:3px;'; }
  function srcline(s, T, text) { txt(s, { x: W / 2, y: H - 6, 'font-size': 8.5, 'font-weight': 500, fill: T.MUT, 'text-anchor': 'middle', class: 'fade srcl', style: delay(1) }, text.charAt(0).toUpperCase() + text.slice(1)); }
  // shrink the canvas to what was drawn: a chart with two rows does not need a 320-high card
  function fit(svg) {
    try {
      var foot = svg.querySelector('.srcl'); if (foot) svg.removeChild(foot);
      var b = svg.getBBox();
      if (b && b.height > 0) {
        var bottom = Math.ceil(b.y + b.height);
        if (foot) foot.setAttribute('y', bottom + 20);
        svg.setAttribute('viewBox', '0 0 ' + W + ' ' + Math.max(110, Math.min(H, bottom + (foot ? 28 : 12))));
      }
      if (foot) svg.appendChild(foot);
    } catch (err) { /* not laid out yet (hidden): keep the full canvas */ }
  }
  function ladder(T) { return [T.HERO, T.DATA, T.DATA2, T.FAINTDATA]; }
  function empty(s, T, why) { txt(s, { x: W / 2, y: H / 2, 'font-size': 11, fill: T.MUT, 'text-anchor': 'middle' }, why); }

  var R = {};

  // ════ tam · L13 hourglass stream («The funnel, poured») ════
  // Strip width ∝ value; one tick ≈ a nice unit; threads trickle to the next strip; the share or note sits left.
  function hourglass(s, spec, T, rows, kind) {
    if (rows.length < 2) return empty(s, T, 'нужно минимум два уровня');
    var max = Math.max.apply(null, rows.map(function (r) { return Math.abs(r.value); })) || 1;
    var unit = nice(max, 200), CX = 210, half = 150, gap = Math.min(66, 250 / (rows.length - 1));
    var sy = function (k) { return 36 + k * gap; }, w = function (v) { return Math.max(Math.abs(v) / max * half, 0.8); };
    rows.forEach(function (r, k) {
      var y = sy(k), hw = w(r.value), last = k === rows.length - 1;
      var n = Math.max(1, Math.round(Math.abs(r.value) / unit));
      n = Math.min(n, 300);
      for (var t = 0; t < n; t++) {
        var x = CX - hw + (t + 0.5) / n * hw * 2 + (n > 3 ? (rnd(t + 1, k + 3) - 0.5) * 2.4 : 0);
        el(s, 'line', { x1: x, y1: y - 7, x2: x, y2: y + 7, stroke: last ? T.HERO : T.DATA, 'stroke-width': last ? 2.2 : 1.4, opacity: 0.85 + rnd(t + 2, k + 5) * 0.15, class: 'fade', style: delay(k * 0.12 + t * 0.003) });
      }
      if (k < rows.length - 1) {
        var hw1 = w(rows[k + 1].value), y1 = sy(k + 1);
        for (var j = 0; j < 30; j++) {
          var xt = CX + (rnd(j + 1, k * 7 + 1) - 0.5) * 2 * hw * 0.94, xb = CX + (rnd(j + 3, k * 7 + 5) - 0.5) * 2 * hw1 * 0.94;
          el(s, 'path', { d: 'M' + xt + ' ' + (y + 9) + ' C' + xt + ' ' + (y + gap / 2) + ' ' + xb + ' ' + (y1 - gap / 2) + ' ' + xb + ' ' + (y1 - 9), fill: 'none', stroke: T.FAINTDATA, 'stroke-width': 0.9, opacity: 0.85, pathLength: 1, class: 'draw', style: delay(0.2 + k * 0.15 + j * 0.008) + ';animation-duration:.8s' });
        }
        var my = (y + y1) / 2, nx = rows[k + 1];
        var lead = kind === 'funnel' || !nx.note ? '× ' + pct(rows[k].value ? nx.value / rows[k].value : 0) : clip(nx.note, 22);
        var tl = txt(s, { x: 16, y: my + 3, 'font-size': 10, 'font-weight': 700, fill: T.DATA, class: 'fade', style: delay(0.5 + k * 0.15) }, lead);
        if (nx.note) tip(tl, nx.note);
        txt(s, { x: 16, y: my + 14, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, 'letter-spacing': '.06em', class: 'fade', style: delay(0.5 + k * 0.15) }, kind === 'funnel' ? 'ПРОХОДЯТ' : (nx.note ? 'СУЖЕНИЕ' : 'ОТ ПРЕДЫДУЩЕГО'));
      }
      el(s, 'line', { x1: CX + hw + 6, y1: y, x2: 384, y2: y, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade', style: delay(0.3 + k * 0.12) });
      label(s, { x: 390, y: y - 3, 'font-size': 8, 'font-weight': 600, fill: T.LAB, 'letter-spacing': '.04em', class: 'fade', style: delay(0.35 + k * 0.12) }, String(r.label).toUpperCase(), 30, r.label + (r.note ? ' — ' + r.note : ''));
      tip(txt(s, { x: 390, y: y + 11, 'font-size': 12, 'font-weight': 700, fill: last ? T.HERO : T.TXT, class: 'fade', style: delay(0.4 + k * 0.12) }, fmt(r.value, spec)), r.label + ': ' + fmt(r.value, spec));
    });
    srcline(s, T, 'один штрих ≈ ' + fmt(unit, spec) + ' · ширина ∝ значению');
  }
  R.tam = function (s, spec, T) { hourglass(s, spec, T, spec.data.levels, 'tam'); };
  // ════ funnel · L13 hourglass stream («The funnel, poured») ════
  R.funnel = function (s, spec, T) { hourglass(s, spec, T, spec.data.steps, 'funnel'); };

  // ════ tornado · F12 dumbbell queue («Onboarding, before and after») ════
  // Hollow dot = output at the low input, ink dot = at the high input; beads between = the spread in nice units.
  R.tornado = function (s, spec, T) {
    var rows = spec.data.rows.slice().sort(function (a, b) { return Math.abs(b.out_high - b.out_low) - Math.abs(a.out_high - a.out_low); }).slice(0, 6);
    if (!rows.length) return empty(s, T, 'нет строк');
    var vals = []; rows.forEach(function (r) { vals.push(r.out_low, r.out_high); }); vals.push(spec.data.base_value);
    var lo = Math.min(0, Math.min.apply(null, vals)), hi = Math.max.apply(null, vals) * 1.05 || 1;
    var X0 = 196, X1 = 530, mapX = function (v) { return X0 + (v - lo) / (hi - lo) * (X1 - X0); };
    var step = Math.min(46, 230 / rows.length), y0 = function (i) { return 64 + i * step; };
    var bx = mapX(spec.data.base_value);
    el(s, 'line', { x1: bx, y1: 42, x2: bx, y2: y0(rows.length - 1) + 16, stroke: T.FAINT, 'stroke-width': 0.9, 'stroke-dasharray': '1 3', class: 'fade' });
    txt(s, { x: bx, y: 34, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, 'text-anchor': 'middle', 'letter-spacing': '.06em', class: 'fade' }, 'БАЗА ' + fmt(spec.data.base_value, spec));
    var unit = nice(Math.max.apply(null, rows.map(function (r) { return Math.abs(r.out_high - r.out_low); })), 36);
    rows.forEach(function (r, i) {
      var y = y0(i), a = Math.min(r.out_low, r.out_high), b = Math.max(r.out_low, r.out_high), xa = mapX(a), xb = mapX(b), first = i === 0;
      label(s, { x: 184, y: y + 3, 'font-size': 8, 'font-weight': 700, fill: first ? T.HERO : T.LAB, 'text-anchor': 'end', 'letter-spacing': '.04em', class: 'fade', style: delay(i * 0.08) }, String(r.label).toUpperCase(), 30, r.label + ': ' + ru(r.low) + ' ↔ ' + ru(r.high));
      el(s, 'line', { x1: X0 - 4, y1: y, x2: X1 + 4, y2: y, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade', style: delay(i * 0.08) });
      var n = Math.min(60, Math.round((b - a) / unit));
      for (var k = 0; k < n; k++) {
        var t = (k + 0.5) / n;
        el(s, 'circle', { cx: xa + t * (xb - xa), cy: y + (rnd(k + 1, i + 3) - 0.5) * 2.6, r: 1.5 + rnd(k + 2, i + 4) * 0.9, fill: first ? T.DATA2 : T.FAINTDATA, opacity: 0.9, class: 'pop', style: delay(0.3 + i * 0.08 + k * 0.02) });
      }
      el(s, 'circle', { cx: xa, cy: y, r: 4.2, fill: T.BG, stroke: T.HERO, 'stroke-width': 1.6, class: 'pop', style: delay(0.2 + i * 0.08) });
      tip(el(s, 'circle', { cx: xb, cy: y, r: 4.6, fill: first ? T.HERO : T.DATA, class: 'pop', style: delay(0.6 + i * 0.08) }), r.label + ': от ' + fmt(a, spec) + ' до ' + fmt(b, spec));
      txt(s, { x: xa - 8, y: y - 7, 'font-size': 9, 'font-weight': 600, fill: T.MUT, 'text-anchor': 'end', class: 'fade', style: halo(T) + delay(0.3 + i * 0.08) }, fmt(a, spec));
      txt(s, { x: Math.min(xb + 8, W - 4), y: y - 7, 'font-size': 10.5, 'font-weight': 700, fill: first ? T.HERO : T.DATA, 'text-anchor': xb + 60 > W ? 'end' : 'start', class: 'fade', style: halo(T) + delay(0.7 + i * 0.08) }, fmt(b, spec));
    });
    srcline(s, T, 'полый — нижнее значение входа · закрашенный — верхнее · бусина ≈ ' + fmt(unit, spec));
  };

  // ════ price_ladder · F6 paired rungs («This year against last, plan by plan») ════
  // Two ladders per item: faint = price "from", ink = "to"; one rung = a nice price unit.
  R.price_ladder = function (s, spec, T) {
    var items = spec.data.items.slice(0, 10); if (!items.length) return empty(s, T, 'нет позиций');
    var max = Math.max.apply(null, items.map(function (r) { return r.high || r.low; })) || 1, U = nice(max, 30);
    var base = 254, step = Math.min(6.6, 190 / (max / U)), colw = 512 / items.length, HW = Math.min(10, colw / 5);
    items.forEach(function (r, i) {
      var cx = 24 + colw * (i + 0.5), xa = cx - HW - 2, xb = cx + HW + 2, hero = !!r.highlight;
      var na = r.low > 0 ? Math.max(1, Math.round(r.low / U)) : 0, nh = r.high ? Math.max(1, Math.round(r.high / U)) : 0;
      for (var k = 0; k < na; k++) el(s, 'line', { x1: xa - HW, y1: base - k * step, x2: xa + HW, y2: base - k * step, stroke: T.FAINTDATA, 'stroke-width': 1.8, opacity: 0.85 + rnd(k + 2, i + 3) * 0.15, class: 'fade', style: delay(i * 0.08 + k * 0.01) });
      for (k = 0; k < nh; k++) el(s, 'line', { x1: xb - HW, y1: base - k * step, x2: xb + HW, y2: base - k * step, stroke: hero ? T.HERO : T.DATA, 'stroke-width': 1.8, opacity: 0.85 + rnd(k + 2, i + 8) * 0.15, class: 'fade', style: delay(0.15 + i * 0.08 + k * 0.01) });
      txt(s, { x: xa, y: base - (na - 1) * step - 8, 'font-size': 8.5, 'font-weight': 500, fill: T.MUT, 'text-anchor': 'middle', class: 'fade', style: delay(0.5 + i * 0.08) }, ru(r.low));
      if (nh) tip(txt(s, { x: xb, y: base - (nh - 1) * step - 8, 'font-size': 10, 'font-weight': 700, fill: hero ? T.HERO : T.TXT, 'text-anchor': 'middle', class: 'fade', style: delay(0.5 + i * 0.08) }, ru(r.high)), r.label + ': ' + ru(r.low) + '–' + ru(r.high) + (r.basis ? ' · ' + r.basis : ''));
      var words = String(r.label).split(' '), l1 = words.slice(0, Math.ceil(words.length / 2)).join(' '), l2 = words.slice(Math.ceil(words.length / 2)).join(' ');
      var cap = Math.max(6, Math.floor(colw / 6.2));
      label(s, { x: cx, y: base + 18, 'font-size': 7.5, 'font-weight': hero ? 700 : 600, fill: hero ? T.HERO : T.LAB, 'text-anchor': 'middle', class: 'fade', style: delay(i * 0.08) }, (words.length > 1 ? l1 : r.label).toUpperCase(), cap, r.label + (r.basis ? ' — ' + r.basis : ''));
      if (words.length > 1) label(s, { x: cx, y: base + 28, 'font-size': 7.5, 'font-weight': hero ? 700 : 600, fill: hero ? T.HERO : T.LAB, 'text-anchor': 'middle', class: 'fade', style: delay(i * 0.08) }, l2.toUpperCase(), cap, r.label);
    });
    el(s, 'line', { x1: 20, y1: base + 4, x2: 540, y2: base + 4, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade' });
    srcline(s, T, 'бледная — «от» · яркая — «до» · ступень = ' + ru(U) + (spec.currency ? NB + (CUR[spec.currency] || spec.currency) : ''));
  };

  // ════ strategy_canvas · L20 parallel coordinates («Twelve products, four dimensions») ════
  // One hairline per player across the factor axes; the highlighted player is inked and named.
  R.strategy_canvas = function (s, spec, T) {
    var f = spec.data.factors, P = spec.data.players, smax = spec.data.scale_max || 5;
    if (f.length < 2 || !P.length) return empty(s, T, 'нужно ≥2 фактора и ≥1 игрок');
    var TOP = 64, BOT = 250, AX = f.map(function (_, i) { return 60 + i * (400 / (f.length - 1)); });
    var mapY = function (v) { return BOT - v / smax * (BOT - TOP); };
    f.forEach(function (name, i) {
      el(s, 'line', { x1: AX[i], y1: TOP - 8, x2: AX[i], y2: BOT + 8, stroke: T.FAINTDATA, 'stroke-width': 1, class: 'fade', style: delay(i * 0.06) });
      var cap = Math.max(8, Math.floor(400 / (f.length - 1) / 6.4)), two = wrap2(name, cap);
      two.forEach(function (part, row) { if (part) label(s, { x: AX[i], y: TOP - (two[1] ? 32 : 22) + row * 11, 'font-size': 7.5, 'font-weight': 600, fill: T.LAB, 'text-anchor': 'middle', class: 'fade', style: delay(i * 0.06) }, part, cap, name); });
    });
    txt(s, { x: AX[0] - 10, y: TOP + 3, 'font-size': 7.5, fill: T.FAINT, 'text-anchor': 'end', class: 'fade' }, ru(smax));
    txt(s, { x: AX[0] - 10, y: BOT + 3, 'font-size': 7.5, fill: T.FAINT, 'text-anchor': 'end', class: 'fade' }, '0');
    var hasHero = P.some(function (p) { return p.highlight; });
    P.forEach(function (p, i) {
      var hero = p.highlight || (!hasHero && i === 0), ys = p.values.map(mapY), d = 'M' + AX[0] + ' ' + ys[0].toFixed(1);
      for (var k = 0; k < ys.length - 1; k++) { var mx = (AX[k] + AX[k + 1]) / 2; d += ' C' + mx + ' ' + ys[k].toFixed(1) + ' ' + mx + ' ' + ys[k + 1].toFixed(1) + ' ' + AX[k + 1] + ' ' + ys[k + 1].toFixed(1); }
      tip(el(s, 'path', { d: d, fill: 'none', stroke: hero ? T.HERO : T.DATA2, 'stroke-width': hero ? 2.2 : 1.2, opacity: hero ? 1 : 0.85, pathLength: 1, class: 'draw', style: delay(0.2 + i * 0.05) + ';animation-duration:.8s' }), p.name + ': ' + p.values.map(function (v) { return ru(v); }).join(' · '));
      ys.forEach(function (y, k) { el(s, 'circle', { cx: AX[k], cy: y, r: hero ? 3.2 : 1.8, fill: hero ? T.HERO : T.DATA2, class: 'pop', style: delay(0.3 + i * 0.05 + k * 0.04) }); });
      var ly = ys[ys.length - 1];
      label(s, { x: AX[AX.length - 1] + 10, y: ly + 3 + (hero ? 0 : (i % 2 ? 6 : -6)), 'font-size': hero ? 9 : 7.5, 'font-weight': hero ? 700 : 500, fill: hero ? T.HERO : T.MUT, class: 'fade', style: halo(T) + delay(1) }, p.name, 16);
    });
    srcline(s, T, 'одна линия = один игрок · шкала 0–' + ru(smax));
  };

  // ════ perceptual_map · F8 plumb scatter («Price against satisfaction») ════
  // Every dot hangs a plumb line to the floor; highlighted points are inked and named.
  R.perceptual_map = function (s, spec, T) {
    var P = spec.data.points; if (!P.length) return empty(s, T, 'нет точек');
    var xs = P.map(function (p) { return p.x; }), ys = P.map(function (p) { return p.y; });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    if (x1 === x0) { x0 -= 1; x1 += 1; } if (y1 === y0) { y0 -= 1; y1 += 1; }
    var X0 = 56, X1 = 520, base = 258, top = 48;
    var mapX = function (v) { return X0 + (v - x0) / (x1 - x0) * (X1 - X0); }, mapY = function (v) { return base - 10 - (v - y0) / (y1 - y0) * (base - 10 - top); };
    for (var g = 0; g <= 20; g++) { var gx = X0 + g / 20 * (X1 - X0); el(s, 'line', { x1: gx, y1: base, x2: gx, y2: base - (g % 5 === 0 ? 7 : 4), stroke: T.FAINTDATA, 'stroke-width': 0.6, class: 'fade', style: delay(g * 0.01) }); }
    el(s, 'line', { x1: X0 - 6, y1: base, x2: X1 + 6, y2: base, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade' });
    label(s, { x: X0, y: base + 16, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, class: 'fade' }, '← ' + String(spec.data.x_axis.low).toUpperCase(), 30);
    label(s, { x: X1, y: base + 16, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, 'text-anchor': 'end', class: 'fade' }, String(spec.data.x_axis.high).toUpperCase() + ' →', 30);
    label(s, { x: 18, y: top, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, transform: 'rotate(-90 18 ' + top + ')', 'text-anchor': 'end', class: 'fade' }, String(spec.data.y_axis.high).toUpperCase() + ' ↑', 26);
    label(s, { x: 18, y: base - 12, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, transform: 'rotate(-90 18 ' + (base - 12) + ')', 'text-anchor': 'start', class: 'fade' }, String(spec.data.y_axis.low).toUpperCase(), 26);
    // points that share a place share one label: «H05, H10, H11» instead of three names printed over each other
    var at = {}; P.forEach(function (p) { var k = Math.round(mapX(p.x)) + ':' + Math.round(mapY(p.y)); (at[k] = at[k] || []).push(p); });
    P.forEach(function (p, i) {
      var x = mapX(p.x), y = mapY(p.y), hero = !!p.highlight, same = at[Math.round(x) + ':' + Math.round(y)];
      el(s, 'line', { x1: x, y1: base, x2: x, y2: y, stroke: T.FAINTDATA, 'stroke-width': 0.9, opacity: 0.85, class: 'fade', style: delay(0.2 + i * 0.05) });
      tip(el(s, 'circle', { cx: x, cy: y, r: hero ? 4.8 : 3, fill: hero ? T.HERO : T.DATA, class: 'pop', style: delay(0.25 + i * 0.05) }), p.label + ': ' + ru(p.x) + ' · ' + ru(p.y));
      if (same[0] !== p) return;
      var lead = same.filter(function (q) { return q.highlight; })[0], names = same.map(function (q) { return q.label; }).join(', ');
      label(s, { x: x, y: y - 9, 'font-size': lead ? 9 : 7.5, 'font-weight': lead ? 700 : 500, fill: lead ? T.HERO : T.LAB, 'text-anchor': 'middle', class: 'fade', style: halo(T) + delay(0.8) }, names, same.length > 1 ? 30 : lead ? 22 : 14, names);
    });
    srcline(s, T, 'каждая точка висит на отвесе · x читается у пола');
  };

  // ════ five_forces · F5 tick rows («Six teams, shipped and counted») ════
  // Row = force; one tick = one supporting fact; the level is written, the hero is the strongest force.
  R.five_forces = function (s, spec, T) {
    var F = spec.data.forces, LV = { low: 'низкая', medium: 'средняя', high: 'высокая' }, rank = { low: 0, medium: 1, high: 2 };
    var step = Math.min(40, 250 / F.length), X0 = 210, maxf = Math.max(3, Math.max.apply(null, F.map(function (f) { return f.facts || 0; })));
    var PX = Math.min(12, 230 / maxf);
    F.forEach(function (f, i) {
      var y = 40 + i * step, hero = f.level === 'high', n = f.facts || 0;
      label(s, { x: X0 - 12, y: y + 3, 'font-size': 8, 'font-weight': 700, fill: hero ? T.HERO : T.LAB, 'text-anchor': 'end', 'letter-spacing': '.04em', class: 'fade', style: delay(i * 0.07) }, String(f.name).toUpperCase(), 32, f.name + (f.note ? ' — ' + f.note : ''));
      el(s, 'line', { x1: X0, y1: y + 9, x2: X0 + maxf * PX, y2: y + 9, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade', style: delay(i * 0.07) });
      for (var k = 0; k < n; k++) el(s, 'line', { x1: X0 + k * PX + PX / 2, y1: y + 9, x2: X0 + k * PX + PX / 2, y2: y + 9 - (9 + rnd(k + 1, i + 2) * 6), stroke: hero ? T.HERO : T.DATA, 'stroke-width': 1.8, opacity: 0.85 + rnd(k + 3, i + 5) * 0.15, class: 'fade', style: delay(i * 0.07 + k * 0.012) });
      var pill = txt(s, { x: X0 + maxf * PX + 14, y: y + 6, 'font-size': 10, 'font-weight': 700, fill: rank[f.level] === 2 ? T.HERO : rank[f.level] === 1 ? T.DATA : T.MUT, class: 'fade', style: delay(0.4 + i * 0.07) }, LV[f.level] || f.level);
      tip(pill, f.name + ': ' + (LV[f.level] || f.level) + ', фактов ' + n);
    });
    srcline(s, T, 'один штрих = один факт из источников · сила давления подписана');
  };

  // ════ scorecard · F5 tick rows («Six teams, shipped and counted») ════
  // Row = criterion; five-slot track; ink ticks = the score; weight in the label; stop rules flagged.
  R.scorecard = function (s, spec, T) {
    var C = spec.data.criteria.slice(0, 10), step = Math.min(24, 232 / C.length), X0 = 250, PX = 34;
    C.forEach(function (c, i) {
      var y = 36 + i * step, hero = c.score >= 4;
      label(s, { x: X0 - 46, y: y + 3, 'font-size': 8, 'font-weight': 600, fill: c.stop ? T.HERO : T.LAB, 'text-anchor': 'end', class: 'fade', style: delay(i * 0.05) }, c.name + (c.stop ? ' ⛔' : ''), 34);
      txt(s, { x: X0 - 12, y: y + 3, 'font-size': 7.5, 'font-weight': 600, fill: T.FAINT, 'text-anchor': 'end', class: 'fade' }, '×' + ru(c.weight));
      for (var k = 0; k < 5; k++) {
        var on = k < c.score;
        el(s, 'rect', { x: X0 + k * PX, y: y - 5, width: PX - 6, height: 10, rx: 3, fill: on ? (hero ? T.HERO : T.DATA) : T.GRID, class: 'pop', style: delay(i * 0.05 + k * 0.03) });
      }
      tip(txt(s, { x: X0 + 5 * PX + 8, y: y + 4, 'font-size': 10, 'font-weight': 700, fill: hero ? T.HERO : T.TXT, class: 'fade', style: delay(0.4 + i * 0.05) }, c.score + '/5'), c.name + ': ' + c.score + ' из 5, вес ' + ru(c.weight));
    });
    var V = { go: 'запускать', conditional_or_pivot: 'с условиями / сменить курс', kill: 'остановить' };
    txt(s, { x: 540, y: 30, 'font-size': 26, 'font-weight': 700, fill: T.HERO, 'text-anchor': 'end', class: 'fade', style: delay(0.8) }, ru(spec.data.total, 0));
    if (spec.data.verdict) txt(s, { x: 540, y: 46, 'font-size': 8.5, 'font-weight': 600, fill: T.LAB, 'text-anchor': 'end', class: 'fade', style: delay(0.9) }, V[spec.data.verdict] || spec.data.verdict);
    srcline(s, T, 'квадрат = балл из 5 · ×вес · ⛔ правило остановки');
  };

  // ════ evidence_ladder · F1 rung bars («Revenue by plan, rung by rung») ════
  // Column = evidence level; rung = a nice count unit; empty levels get a dashed rung and 0.
  function rungs(s, spec, T, items, opts) {
    var max = Math.max.apply(null, items.map(function (r) { return r.value; })) || 1, U = opts.unit || nice(max, 40);
    var base = 246, colw = 500 / items.length, HW = Math.min(18, colw / 3), step = Math.min(5.2, 190 / Math.max(1, max / U));
    items.forEach(function (r, i) {
      var x = 30 + colw * (i + 0.5), n = Math.round(r.value / U), hero = r.hero;
      if (r.value === 0) el(s, 'line', { x1: x - HW, y1: base, x2: x + HW, y2: base, stroke: T.DATA, 'stroke-width': 1, 'stroke-dasharray': '2 3', class: 'fade', style: delay(i * 0.08) });
      for (var k = 0; k < n; k++) {
        var y = base - k * step, w = HW - 1.5 + rnd(k + 1, i + 2) * 3;
        el(s, 'line', { x1: x - w, y1: y, x2: x + w, y2: y, stroke: hero ? T.HERO : T.DATA, 'stroke-width': 1.8, opacity: 0.85 + rnd(k + 2, i + 4) * 0.15, class: 'fade', style: delay(i * 0.08 + k * 0.01) });
        if (k % 5 === 4) el(s, 'circle', { cx: x + HW + 5, cy: y, r: 0.9, fill: T.FAINTDATA, class: 'fade', style: delay(i * 0.08 + k * 0.01) });
      }
      var topY = r.value ? base - (Math.max(n, 1) - 1) * step : base;
      tip(txt(s, { x: x, y: topY - 10, 'font-size': 12, 'font-weight': 700, fill: r.value ? (hero ? T.HERO : T.TXT) : T.FAINT, 'text-anchor': 'middle', class: 'fade', style: delay(0.4 + i * 0.08) }, opts.value ? opts.value(r.value) : ru(r.value)), r.full || r.label);
      var cap = Math.max(8, Math.floor(colw / 6.2));
      label(s, { x: x, y: base + 18, 'font-size': 7.5, 'font-weight': 600, fill: r.value ? T.LAB : T.FAINT, 'text-anchor': 'middle', class: 'fade', style: delay(i * 0.08) }, String(r.label).toUpperCase(), cap, r.full || r.label);
      if (r.sub) label(s, { x: x, y: base + 28, 'font-size': 7.5, 'font-weight': 500, fill: T.FAINT, 'text-anchor': 'middle', class: 'fade' }, String(r.sub).toUpperCase(), cap);
    });
    el(s, 'line', { x1: 24, y1: base + 5, x2: 536, y2: base + 5, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade' });
    srcline(s, T, (opts.note || 'одна ступень') + ' = ' + (opts.unitLabel ? opts.unitLabel(U) : ru(U)) + ' · точка — каждая пятая');
  }
  R.evidence_ladder = function (s, spec, T) {
    var hi = spec.data.highest;
    var items = spec.data.levels.slice().sort(function (a, b) { return a.level - b.level; }).map(function (l) {
      var two = wrap2(l.level + ' · ' + l.name, 14);
      return { label: two[0], sub: two[1], value: l.count, hero: l.level === hi, full: 'Уровень ' + l.level + ' (' + l.name + '): ' + l.count };
    });
    rungs(s, spec, T, items, { note: 'одна ступень', unitLabel: function (u) { return ru(u) + ' утв.'; } });
  };

  // ════ bar · F1 rung bars ≤8 short labels, else F5 tick rows ════
  R.bar = function (s, spec, T) {
    var items = spec.data.items.slice(); if (spec.data.sort) items.sort(function (a, b) { return b.value - a.value; });
    if (!items.length) return empty(s, T, 'нет значений');
    var hl = spec.data.highlight, short = items.length <= 8 && items.every(function (r) { return String(r.label).length <= 14; });
    if (short) return rungs(s, spec, T, items.map(function (r) { return { label: r.label, value: r.value, hero: r.label === hl }; }), { value: function (v) { return fmt(v, spec); }, unitLabel: function (u) { return fmt(u, spec); } });
    var rows = items.slice(0, 12), step = Math.min(30, 262 / rows.length), X0 = 220, max = Math.max.apply(null, rows.map(function (r) { return r.value; })) || 1;
    var U = nice(max, 30), PX = 280 / Math.max(1, Math.ceil(max / U));
    rows.forEach(function (r, i) {
      var y = 30 + i * step, hero = r.label === hl, n = Math.round(r.value / U);
      label(s, { x: X0 - 12, y: y + 3, 'font-size': 8, 'font-weight': hero ? 700 : 600, fill: hero ? T.HERO : T.LAB, 'text-anchor': 'end', class: 'fade', style: delay(i * 0.06) }, r.label, 38);
      el(s, 'line', { x1: X0, y1: y + 8, x2: X0 + 280, y2: y + 8, stroke: n ? T.GRID : T.DATA, 'stroke-width': 0.8, 'stroke-dasharray': n ? 'none' : '2 3', class: 'fade', style: delay(i * 0.06) });
      for (var k = 0; k < n; k++) el(s, 'line', { x1: X0 + k * PX + PX / 2, y1: y + 8, x2: X0 + k * PX + PX / 2, y2: y + 8 - (8 + rnd(k + 1, i + 2) * 5), stroke: hero ? T.HERO : T.DATA, 'stroke-width': 1.8, opacity: 0.85 + rnd(k + 3, i + 5) * 0.15, class: 'fade', style: delay(i * 0.06 + k * 0.01) });
      tip(txt(s, { x: X0 + n * PX + 10, y: y + 4, 'font-size': 10.5, 'font-weight': 700, fill: hero ? T.HERO : T.TXT, class: 'fade', style: delay(0.4 + i * 0.06) }, fmt(r.value, spec)), r.label + ': ' + fmt(r.value, spec));
    });
    srcline(s, T, 'один штрих = ' + fmt(U, spec));
  };

  // ════ line · F2 hairline line («Thirty days of sign-ups») ════
  // Calendar floor of hairlines, hairline path per series, a dot per point; the peak of the first series is labelled.
  function lines(s, spec, T, labels, series, opts) {
    opts = opts || {};
    var all = []; series.forEach(function (sr) { all = all.concat(sr.values); }); if (opts.extra) all = all.concat(opts.extra);
    var lo = Math.min(0, Math.min.apply(null, all)), hi = Math.max.apply(null, all) * 1.08 || 1, n = labels.length;
    var X0 = 40, X1 = series.length > 1 ? 462 : 512, base = 252, top = 40;
    var x = function (i) { return X0 + i * (X1 - X0) / Math.max(1, n - 1); }, map = function (v) { return base - (v - lo) / (hi - lo) * (base - top); };
    for (var i = 0; i < n; i++) el(s, 'line', { x1: x(i), y1: base, x2: x(i), y2: base - 7, stroke: T.FAINTDATA, 'stroke-width': 0.8, class: 'fade', style: delay(i * 0.008) });
    el(s, 'line', { x1: X0 - 6, y1: base, x2: X1 + 6, y2: base, stroke: T.GRID, 'stroke-width': 0.8, class: 'fade' });
    if (opts.band) opts.band(x, map, base, top);
    var shades = ladder(T);
    series.forEach(function (sr, si) {
      var col = opts.colors ? opts.colors[si] : shades[Math.min(si, 3)];
      var d = 'M' + sr.values.map(function (v, k) { return x(k) + ' ' + map(v).toFixed(1); }).join(' L ');
      el(s, 'path', { d: d, fill: 'none', stroke: col, 'stroke-width': si === 0 ? 1.8 : 1.4, 'stroke-dasharray': opts.dash && opts.dash[si] ? opts.dash[si] : 'none', pathLength: 1, class: 'draw', style: delay(si * 0.15) + ';animation-duration:1.2s' });
      if (n <= 40) sr.values.forEach(function (v, k) { tip(el(s, 'circle', { cx: x(k), cy: map(v), r: si === 0 ? 2.6 : 2, fill: col, class: 'pop', style: delay(0.2 + k * 0.03) }), sr.name + ' · ' + labels[k] + ': ' + (opts.value ? opts.value(v) : fmt(v, spec))); });
    });
    // end labels: ordered by height and pushed apart so that close line ends never print on top of each other
    if (series.length > 1) {
      var ends = series.map(function (sr, si) { return { si: si, name: sr.name, y: map(sr.values[sr.values.length - 1]) + 3 }; });
      ends.sort(function (a, b) { return a.y - b.y; });
      for (var e = 1; e < ends.length; e++) if (ends[e].y - ends[e - 1].y < 10) ends[e].y = ends[e - 1].y + 10;
      var over = ends[ends.length - 1].y - (base + 2);
      if (over > 0) ends.forEach(function (it) { it.y -= over; });
      ends.forEach(function (it) { label(s, { x: X1 + 8, y: it.y, 'font-size': 8, 'font-weight': it.si === 0 ? 700 : 500, fill: it.si === 0 ? T.HERO : T.MUT, class: 'fade', style: halo(T) + delay(1) }, it.name, 14); });
    }
    var s0 = series[0].values, pk = s0.indexOf(Math.max.apply(null, s0));
    txt(s, { x: x(pk), y: map(s0[pk]) - 10, 'font-size': 10, 'font-weight': 700, fill: T.HERO, 'text-anchor': 'middle', class: 'fade', style: halo(T) + delay(1) }, opts.value ? opts.value(s0[pk]) : fmt(s0[pk], spec));
    var every = Math.max(1, Math.ceil(n / 8));
    labels.forEach(function (l, k) { if (k % every === 0 || k === n - 1) label(s, { x: x(k), y: base + 18, 'font-size': 7.5, 'font-weight': 600, fill: T.MUT, 'text-anchor': 'middle', class: 'fade' }, l, 10); });
  }
  R.line = function (s, spec, T) {
    lines(s, spec, T, spec.data.x_labels, spec.data.series.slice(0, 4));
    srcline(s, T, 'одна точка = одно значение · ' + spec.data.series.length + ' ' + (spec.data.series.length === 1 ? 'ряд' : 'ряда'));
  };

  // ════ van_westendorp · F2 hairline line, four curves + the acceptable band ════
  R.van_westendorp = function (s, spec, T) {
    var c = spec.data.curves, labels = c.map(function (r) { return ru(r.price); }), pts = spec.data.points || {};
    var names = [['too_cheap', 'слишком дёшево'], ['cheap', 'дёшево'], ['expensive', 'дорого'], ['too_expensive', 'слишком дорого']];
    var series = names.map(function (n) { return { name: n[1], values: c.map(function (r) { return r[n[0]]; }) }; });
    var priceX = function (x, p) { var a = c[0].price, b = c[c.length - 1].price; return x(0) + (p - a) / (b - a) * (x(c.length - 1) - x(0)); };
    lines(s, spec, T, labels, series, {
      value: pct, colors: [T.DATA2, T.DATA, T.DATA, T.HERO], dash: [null, '4 3', '4 3', null],
      band: function (x, map, base, top) {
        if (pts.PMC == null || pts.PME == null) return;
        var a = priceX(x, pts.PMC), b = priceX(x, pts.PME);
        el(s, 'rect', { x: Math.min(a, b), y: top, width: Math.abs(b - a), height: base - top, fill: T.FAINTDATA, opacity: 0.45, class: 'fade' });
        txt(s, { x: (a + b) / 2, y: top - 6, 'font-size': 8, 'font-weight': 700, fill: T.HERO, 'text-anchor': 'middle', class: 'fade' }, 'ДИАПАЗОН ' + ru(pts.PMC) + '–' + ru(pts.PME));
      }
    });
    srcline(s, T, 'доля ответов по цене · полоса — приемлемые цены (PMC–PME)');
  };

  // ════ scenarios · F3 hairline area («Concurrent users, filled with days») ════
  // One hairline per period from pessimistic to optimistic; base as the ink line; the end values are written.
  R.scenarios = function (s, spec, T) {
    var sc = spec.data.scenarios, labels = spec.data.x_labels, n = labels.length;
    lines(s, spec, T, labels, [{ name: 'база', values: sc.base }, { name: 'оптимизм', values: sc.optimistic }, { name: 'пессимизм', values: sc.pessimistic }], {
      colors: [T.HERO, T.DATA2, T.DATA], dash: [null, '3 3', '3 3'],
      band: function (x, map) {
        for (var i = 0; i < n; i++) el(s, 'line', { x1: x(i), y1: map(sc.pessimistic[i]), x2: x(i), y2: map(sc.optimistic[i]), stroke: T.FAINTDATA, 'stroke-width': Math.max(1.2, 300 / n / 3), opacity: 0.85, class: 'fade', style: delay(i * 0.02) });
      }
    });
    srcline(s, T, 'полоса — от пессимизма до оптимизма · линия — базовый сценарий');
  };

  // ════ pestel · L16 matrix heat («Which features get used together») ════
  // Row = PESTEL factor; one square per item; shade = strength (1–5); a minus marks a risk; empty rows keep a dot.
  R.pestel = function (s, spec, T) {
    var F = spec.data.factors, step = Math.min(34, 256 / F.length), C = 22, X0 = 168;
    var shade = function (k) { return [T.GRID, T.FAINTDATA, T.DATA2, T.DATA, T.HERO][Math.max(0, Math.min(4, k - 1))]; };
    F.forEach(function (f, i) {
      var y = 34 + i * step;
      label(s, { x: X0 - 12, y: y + C / 2 + 3, 'font-size': 8, 'font-weight': 700, fill: T.LAB, 'text-anchor': 'end', class: 'fade', style: delay(i * 0.05) }, f.key + ' · ' + f.name_ru, 26);
      if (!f.items.length) el(s, 'circle', { cx: X0 + C / 2, cy: y + C / 2, r: 1.2, fill: T.FAINT, class: 'pop' });
      f.items.slice(0, 14).forEach(function (it, k) {
        var x = X0 + k * (C + 4), cell = el(s, 'rect', { x: x, y: y, width: C, height: C, rx: 4, fill: shade(it.strength), class: 'pop', style: delay(i * 0.05 + k * 0.03) });
        tip(cell, (it.sign === '-' ? 'риск' : 'плюс') + ', сила ' + it.strength + ': ' + it.text + (it.horizon ? ' (' + it.horizon + ')' : ''));
        txt(s, { x: x + C / 2, y: y + C / 2 + 4, 'font-size': 11, 'font-weight': 700, fill: it.strength >= 3 ? T.BG : T.TXT, 'text-anchor': 'middle', class: 'fade' }, it.sign === '-' ? '−' : '+');
      });
    });
    srcline(s, T, 'квадрат = один фактор · темнее = сильнее · − риск, + возможность');
  };

  // ════ table_heat · L16 matrix heat ════
  // Shade buckets by value (five steps of the theme ladder); null cells keep a dot; the maximum cell is framed.
  R.table_heat = function (s, spec, T) {
    var cols = spec.data.columns, rows = spec.data.rows.slice(0, 10), vals = [];
    rows.forEach(function (r) { r.values.forEach(function (v) { if (v !== null) vals.push(v); }); });
    if (!vals.length) return empty(s, T, 'нет значений');
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), div = spec.data.scale === 'diverging';
    var X0 = 190, cw = Math.min(64, 340 / cols.length), ch = Math.min(26, 230 / rows.length), Y0 = 56;
    var steps = [T.GRID, T.FAINTDATA, T.DATA2, T.DATA, T.HERO];
    var shade = function (v) { var t = div ? Math.abs(v) / Math.max(Math.abs(lo), Math.abs(hi)) : (v - lo) / ((hi - lo) || 1); return steps[Math.min(4, Math.floor(t * 4.999))]; };
    cols.forEach(function (c, j) { label(s, { x: X0 + j * cw + cw / 2, y: Y0 - 10, 'font-size': 7.5, 'font-weight': 700, fill: T.LAB, 'text-anchor': 'middle', class: 'fade' }, String(c).toUpperCase(), Math.max(5, Math.floor(cw / 5.5)), c); });
    rows.forEach(function (r, i) {
      label(s, { x: X0 - 10, y: Y0 + i * ch + ch / 2 + 3, 'font-size': 8, 'font-weight': 600, fill: T.LAB, 'text-anchor': 'end', class: 'fade' }, r.label, 30);
      r.values.forEach(function (v, j) {
        var x = X0 + j * cw, y = Y0 + i * ch;
        if (v === null) { el(s, 'circle', { cx: x + cw / 2, cy: y + ch / 2, r: 1, fill: T.FAINT, class: 'pop' }); return; }
        var c = shade(v), dark = c === T.HERO || c === T.DATA;
        tip(el(s, 'rect', { x: x + 2, y: y + 2, width: cw - 4, height: ch - 4, rx: 4, fill: c, class: 'pop', style: delay((i + j) * 0.02) }), r.label + ' × ' + cols[j] + ': ' + ru(v));
        txt(s, { x: x + cw / 2, y: y + ch / 2 + 3.5, 'font-size': 8.5, 'font-weight': 700, fill: dark ? T.BG : T.TXT, 'text-anchor': 'middle', class: 'fade' }, ru(v));
        if (v === hi) el(s, 'rect', { x: x - 1, y: y - 1, width: cw + 2, height: ch + 2, rx: 6, fill: 'none', stroke: T.HERO, 'stroke-width': 1, 'stroke-dasharray': '2 3', class: 'fade' });
      });
    });
    srcline(s, T, 'темнее = больше · пунктир — максимум');
  };

  // ════ share · F4 tick donut («Where the traffic comes from») ════
  // One hundred ticks around a dial, one tick = 1 %; parts in ladder shades; labels outside on dotted leaders.
  R.share = function (s, spec, T) {
    var parts = spec.data.parts.slice(0, 6), cx = 280, cy = 150, R0 = 70, shades = [T.HERO, T.DATA, T.DATA2, T.FAINTDATA, T.MUT, T.FAINT], k0 = 0;
    parts.forEach(function (p, si) {
      var v = Math.round(p.value);
      for (var k = 0; k < v; k++) {
        var idx = k0 + k, a = idx * 3.6 - 90, len = 11 + rnd(idx + 1, si + 2) * 6, p1 = pol(cx, cy, R0, a), p2 = pol(cx, cy, R0 + len, a);
        el(s, 'line', { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], stroke: shades[si], 'stroke-width': 1.8, class: 'fade', style: delay(idx * 0.012) });
        if (idx % 10 === 0) { var dp = pol(cx, cy, R0 - 6, a); el(s, 'circle', { cx: dp[0], cy: dp[1], r: 0.9, fill: T.FAINT, class: 'fade' }); }
      }
      var mid = (k0 + v / 2) * 3.6 - 90, lp = pol(cx, cy, R0 + 44, mid), gp = pol(cx, cy, R0 + 22, mid);
      el(s, 'line', { x1: gp[0], y1: gp[1], x2: lp[0], y2: lp[1], stroke: T.FAINT, 'stroke-width': 0.7, 'stroke-dasharray': '1 3', class: 'fade' });
      var cos = Math.cos(mid * D2R), anchor = cos > 0.3 ? 'start' : cos < -0.3 ? 'end' : 'middle';
      tip(label(s, { x: lp[0], y: lp[1] + 3, 'font-size': 8.5, 'font-weight': 700, fill: si < 3 ? shades[si] : T.LAB, 'text-anchor': anchor, class: 'fade', style: halo(T) + delay(0.6 + si * 0.1) }, String(p.label).toUpperCase() + ' · ' + ru(p.value) + ' %', 26), p.label + ': ' + ru(p.value) + ' %');
      k0 += v;
    });
    txt(s, { x: cx, y: cy, 'font-size': 22, 'font-weight': 700, fill: T.TXT, 'text-anchor': 'middle', class: 'fade' }, '100');
    txt(s, { x: cx, y: cy + 15, 'font-size': 7.5, 'font-weight': 600, fill: T.MUT, 'text-anchor': 'middle', 'letter-spacing': '.08em', class: 'fade' }, 'ШТРИХ = 1 %');
    srcline(s, T, 'полдень — ноль · читается по часовой · точка — каждый десятый');
  };

  // ════ hundred · L14 hundred field («A hundred of us, four minds») ════
  // One dot = one person of a hundred; golden-angle clusters per group; dashed constellation lines join the centres.
  R.hundred = function (s, spec, T) {
    var G = spec.data.groups.slice(0, 6), shades = [T.HERO, T.DATA, T.DATA2, T.FAINTDATA, T.MUT, T.FAINT];
    var POS = [[150, 120], [330, 104], [220, 236], [420, 220], [470, 110], [90, 236]];
    for (var e = 0; e + 1 < G.length; e++) el(s, 'line', { x1: POS[e][0], y1: POS[e][1], x2: POS[e + 1][0], y2: POS[e + 1][1], stroke: T.GRID, 'stroke-width': 0.8, 'stroke-dasharray': '2 5', class: 'fade' });
    G.forEach(function (g, ci) {
      var cx = POS[ci][0], cy = POS[ci][1], edge = 0, v = Math.round(g.value);
      for (var k = 0; k < v; k++) {
        var a = k * 137.508 + ci * 55, rr = 4 + Math.sqrt(k) * 6 + rnd(k + 1, ci + 2) * 3, p = pol(cx, cy, rr, a);
        edge = Math.max(edge, rr);
        if (k % 5 === 0) el(s, 'line', { x1: cx, y1: cy, x2: p[0], y2: p[1], stroke: T.FAINTDATA, 'stroke-width': 1, opacity: 0.85, class: 'fade', style: delay(ci * 0.14 + k * 0.012) });
        tip(el(s, 'circle', { cx: p[0], cy: p[1], r: 1.6 + rnd(k + 2, ci + 3) * 1.6, fill: shades[ci], opacity: 0.92, class: 'pop', style: delay(ci * 0.14 + k * 0.012) }), g.label + ' — один из ' + v + ' на сотню');
      }
      el(s, 'circle', { cx: cx, cy: cy, r: 2.4, fill: T.HERO, class: 'pop' });
      label(s, { x: cx, y: cy + edge + 14, 'font-size': 8.5, 'font-weight': 700, fill: T.TXT, 'text-anchor': 'middle', class: 'fade', style: halo(T) + delay(0.5 + ci * 0.12) }, String(g.label).toUpperCase() + ' · ' + ru(g.value), 24, g.label + ': ' + ru(g.value) + ' из 100');
    });
    srcline(s, T, 'одна точка = один человек из ста');
  };

  // ── theming, reveal, mounting ──
  var THEMES = root.LIEFLAT_THEMES || {};
  function theme(name) { return THEMES[name] || THEMES.mindhalla || {}; }
  function render(svg, spec, themeName) {
    var T = theme(themeName || svg.getAttribute('data-theme') || 'mindhalla');
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var fn = R[spec.type];
    if (!fn) return empty(svg, T, 'неизвестный тип графика: ' + spec.type);
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    try { fn(svg, spec, T); } catch (err) { while (svg.firstChild) svg.removeChild(svg.firstChild); empty(svg, T, 'график не построен'); }
    fit(svg);
  }
  var pending = [];
  function flush() { while (pending.length) pending.shift()(); }
  function mount(svg) {
    var node = svg.nextElementSibling;
    if (!node || node.type !== 'application/json') return;
    var spec;
    try { spec = JSON.parse(node.textContent); } catch (err) {
      return empty(svg, theme(svg.getAttribute('data-theme') || 'mindhalla'), 'данные графика повреждены');
    }
    var done = false;
    var go = function () { if (!done) { done = true; render(svg, spec); } };
    svg.style.cursor = 'pointer';
    svg.addEventListener('click', function () { done = false; go(); });
    var still = root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (still || !('IntersectionObserver' in root)) return go();
    pending.push(go);
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { go(); io.disconnect(); } }, { threshold: 0.15 });
    io.observe(svg);
  }
  if (root.addEventListener) root.addEventListener('beforeprint', flush);
  function renderAll(scope) {
    var list = (scope || document).querySelectorAll('svg[data-chart]');
    for (var i = 0; i < list.length; i++) mount(list[i]);
  }
  var api = { render: render, renderAll: renderAll, flush: flush, renderers: R, ru: ru, money: money, nice: nice, pct: pct, types: Object.keys(R) };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else {
    root.lieflat = api;
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { renderAll(); });
    else renderAll();
  }
})(typeof window !== 'undefined' ? window : globalThis);
