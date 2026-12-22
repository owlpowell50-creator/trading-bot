/* Financial Brain · each paper bot's account with its missed days filled in (for the Performance tab; owner: claude-3).
   Reads state/estimates.json (the "chart" block). Read only: no writes, no network of its own.
     real        solid line, REAL color: the broker's end-of-day value. A hollow dot marks a day the bot missed while it
                 was only holding, so the real value is still the whole story
     idle        thin grey line: where the account really stood while an estimate runs beside it
     estimated   dashed line, EST color: its own rules replayed on that day's prices
     orders off  dotted line, EST color: practice trades while its orders were switched off
   svg() is pure (Node and browser); render() adds the hover read-out. */
(function (root) {
'use strict';
var E = {};
E.SOURCE = { key: 'estimates', path: 'state/estimates.json', kind: 'json', optional: true };
E.COLORS = { bg: '#000000', real: '#e8edf2', est: '#f59e0b', idle: '#7c8794', grid: '#1c2127', text: '#e8edf2', muted: '#9aa5b1' };
var MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace';
var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function usd(v) { return '$' + Math.round(v).toLocaleString('en-US'); }
function signed(v) { return (v < 0 ? '−$' : '+$') + Math.abs(Math.round(v)).toLocaleString('en-US'); }
function day(d) { return MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)); }
E.day = day; E.usd = usd; E.signed = signed;

function ticks(lo, hi) {
  var raw = (hi - lo) / 5, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), step = [1, 2, 2.5, 5, 10].map(function (m) { return m * mag; }).filter(function (s) { return s >= raw; })[0], out = [];
  for (var t = Math.ceil(lo / step) * step; t <= hi; t += step) out.push(t);
  return out;
}

/* geometry shared by svg() and the hover */
E.layout = function (c, W, H) {
  var days = c.actual.map(function (r) { return r[0]; }), all = c.actual.map(function (r) { return r[1]; });
  c.estimates.forEach(function (e) { e.points.forEach(function (p) { all.push(p[1]); }); });
  var lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), pad = (hi - lo) * 0.1 || 1; lo -= pad; hi += pad;
  var m = { l: 74, r: 150, t: 74, b: 40 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
  return { days: days, lo: lo, hi: hi, m: m, W: W, H: H,
    x: function (d) { return m.l + iw * days.indexOf(d) / Math.max(1, days.length - 1); },
    y: function (v) { return m.t + ih * (hi - v) / (hi - lo); } };
};

E.svg = function (c, opt) {
  opt = opt || {};
  var W = opt.width || 1000, H = opt.height || 400, C = E.COLORS, g = E.layout(c, W, H), x = g.x, y = g.y, m = g.m, p = [];
  function line(a, b, col, w, dash, op) { return '<line x1="' + a[0].toFixed(1) + '" y1="' + a[1].toFixed(1) + '" x2="' + b[0].toFixed(1) + '" y2="' + b[1].toFixed(1) + '" stroke="' + col + '" stroke-width="' + w + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + (op ? ' opacity="' + op + '"' : '') + ' stroke-linecap="round"/>'; }
  function text(tx, ty, s, o) { o = o || {}; return '<text x="' + tx.toFixed(1) + '" y="' + ty.toFixed(1) + '" fill="' + (o.fill || C.muted) + '" font-size="' + (o.size || 12) + '"' + (o.anchor ? ' text-anchor="' + o.anchor + '"' : '') + (o.weight ? ' font-weight="' + o.weight + '"' : '') + '>' + esc(s) + '</text>'; }
  p.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' + esc(c.title + ': account value by day, real and estimated') + '" font-family="' + MONO + '">');
  p.push('<rect width="' + W + '" height="' + H + '" fill="' + C.bg + '"/>');
  p.push(text(m.l, 24, c.title, { fill: C.text, size: 16, weight: 600 }));
  /* legend: only what this chart draws */
  var lx = m.l, ly = 48, kinds = c.estimates.map(function (e) { return e.kind; });
  var idle = c.actual.filter(function (r) { return !r[2] && c.held.indexOf(r[0]) < 0; });
  function key(kind, label) {
    var a = [lx, ly - 4], b = [lx + 26, ly - 4];
    if (kind === 'held') p.push(line(a, b, C.real, 2), '<circle cx="' + (lx + 13) + '" cy="' + (ly - 4) + '" r="3.5" fill="' + C.bg + '" stroke="' + C.real + '" stroke-width="1.5"/>');
    else
    p.push(kind === 'real' ? line(a, b, C.real, 2) : kind === 'idle' ? line(a, b, C.idle, 1.25) : line(a, b, C.est, 2.25, kind === 'missed' ? '7 6' : '0.5 6'));
    p.push(text(lx + 34, ly, label)); lx += 34 + label.length * 7.3 + 24;
  }
  key('real', 'Real');
  if (c.held.length) key('held', 'Missed, only holding');
  if (kinds.indexOf('missed') >= 0) key('missed', 'Estimated');
  if (kinds.indexOf('orders-off') >= 0) key('orders-off', 'Estimated, orders switched off');
  if (idle.length) key('idle', 'Real account meanwhile');
  /* grid */
  ticks(g.lo, g.hi).forEach(function (t) { p.push('<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(t).toFixed(1) + '" y2="' + y(t).toFixed(1) + '" stroke="' + C.grid + '"/>'); p.push(text(m.l - 10, y(t) + 4, usd(t), { anchor: 'end' })); });
  var every = Math.max(1, Math.ceil(g.days.length / 9));
  g.days.forEach(function (d, i) { if ((g.days.length - 1 - i) % every === 0) p.push(text(x(d), H - m.b + 22, day(d), { anchor: 'middle' })); });
  function solid(r) { return r[2] || c.held.indexOf(r[0]) >= 0; }
  /* the account: solid where the bot ran, thin grey where it missed the day */
  c.actual.forEach(function (r, i) { if (!i) return; var q = c.actual[i - 1]; p.push(line([x(q[0]), y(q[1])], [x(r[0]), y(r[1])], solid(r) ? C.real : C.idle, solid(r) ? 2 : 1.25)); });
  c.actual.forEach(function (r) { if (c.held.indexOf(r[0]) >= 0) p.push('<circle cx="' + x(r[0]).toFixed(1) + '" cy="' + y(r[1]).toFixed(1) + '" r="3.5" fill="' + C.bg + '" stroke="' + C.real + '" stroke-width="1.5"/>'); });
  (c.marks || []).forEach(function (k) {
    var r = c.actual.filter(function (a) { return a[0] === k.date; })[0]; if (!r) return;
    var left = x(k.date) > W / 2, ty = H - m.b - 12;
    p.push(line([x(k.date), y(r[1]) + 8], [x(k.date), ty - 4], C.idle, 1)); p.push(text(x(k.date) + (left ? -6 : 6), ty, k.text, { anchor: left ? 'end' : 'start' }));
  });
  /* the estimates, on top, never joined back to the account */
  var last = c.actual[c.actual.length - 1], ends = [];
  c.estimates.forEach(function (e) {
    var pts = e.points.map(function (q) { return x(q[0]).toFixed(1) + ',' + y(q[1]).toFixed(1); }).join(' ');
    p.push('<polyline points="' + pts + '" fill="none" stroke="' + C.est + '" stroke-width="2.25" stroke-dasharray="' + (e.kind === 'missed' ? '7 6' : '0.5 6') + '" stroke-linecap="round" stroke-linejoin="round"/>');
    var z = e.points[e.points.length - 1], acc = c.actual.filter(function (r) { return r[0] === z[0]; })[0];
    p.push('<circle cx="' + x(z[0]).toFixed(1) + '" cy="' + y(z[1]).toFixed(1) + '" r="4" fill="' + C.bg + '" stroke="' + C.est + '" stroke-width="2"/>');
    if (z[0] === last[0]) ends.push({ y: y(z[1]), a: usd(z[1]), b: 'estimated', dot: 1 });
    else p.push(text(x(z[0]), y(z[1]) + (acc && z[1] < acc[1] ? 20 : -12), signed(z[1] - acc[1]) + ' est.', { anchor: 'middle', fill: C.text }));
  });
  p.push('<circle cx="' + x(last[0]).toFixed(1) + '" cy="' + y(last[1]).toFixed(1) + '" r="4" fill="' + (solid(last) ? C.real : C.idle) + '"/>');
  ends.push({ y: y(last[1]), a: usd(last[1]), b: 'real account' });
  ends.sort(function (a, b) { return a.y - b.y; });
  if (ends.length === 2 && ends[1].y - ends[0].y < 36) { var mid = (ends[0].y + ends[1].y) / 2; ends[0].y = mid - 18; ends[1].y = mid + 18; }
  ends.forEach(function (e) { p.push(text(W - m.r + 14, e.y, e.a, { fill: C.text, size: 14, weight: 600 })); p.push(text(W - m.r + 14, e.y + 15, e.b)); });
  p.push('</svg>');
  return p.join('');
};

E.view = function (json) {
  var ch = json && json.chart;
  if (!ch) return { ok: false, lines: ['NO DATA: state/estimates.json is not on GitHub main yet'] };
  return { ok: true, order: ['long-term', 'day-trader', 'themes'].filter(function (k) { return ch[k]; }), chart: ch };
};

E.render = function (el, json) {
  var v = E.view(json), D = el.ownerDocument;
  el.textContent = '';
  if (!v.ok) { el.textContent = v.lines[0]; return v; }
  v.order.forEach(function (k) {
    var c = v.chart[k], box = D.createElement('div'), tip = D.createElement('div'), rule = D.createElement('div');
    box.style.cssText = 'position:relative;margin:0 0 28px'; box.innerHTML = E.svg(c);
    tip.style.cssText = 'position:absolute;display:none;pointer-events:none;background:#0b0e12;border:1px solid #333b45;color:#e8edf2;font:12px/1.5 ' + MONO + ';padding:8px 10px;white-space:nowrap;z-index:2';
    rule.style.cssText = 'position:absolute;display:none;pointer-events:none;width:1px;background:#4a5561';
    box.appendChild(rule); box.appendChild(tip); el.appendChild(box);
    var s = box.querySelector('svg'), g = E.layout(c, 1000, 400);
    box.addEventListener('pointerleave', function () { tip.style.display = rule.style.display = 'none'; });
    box.addEventListener('pointermove', function (ev) {
      var r = s.getBoundingClientRect(), f = r.width / g.W, px = (ev.clientX - r.left) / f, best = c.actual[0];
      c.actual.forEach(function (a) { if (Math.abs(g.x(a[0]) - px) < Math.abs(g.x(best[0]) - px)) best = a; });
      var L = [day(best[0]), 'Real account  ' + usd(best[1])];
      c.estimates.forEach(function (e) { e.points.forEach(function (q, i) { if (i && q[0] === best[0]) L.push((e.kind === 'missed' ? 'Estimated  ' : 'Estimated, orders off  ') + usd(q[1])); }); });
      if (c.missed[best[0]]) L.push('Missed: ' + c.missed[best[0]]);
      tip.textContent = ''; L.forEach(function (t) { var n = D.createElement('div'); n.textContent = t; tip.appendChild(n); });
      tip.style.display = rule.style.display = 'block';
      var X = g.x(best[0]) * f; rule.style.left = X + 'px'; rule.style.top = g.m.t * f + 'px'; rule.style.height = (g.H - g.m.t - g.m.b) * f + 'px';
      tip.style.top = g.m.t * f + 'px'; if (X > r.width / 2) { tip.style.left = ''; tip.style.right = (r.width - X + 10) + 'px'; } else { tip.style.right = ''; tip.style.left = (X + 10) + 'px'; }
    });
  });
  return v;
};

root.FBEstimates = E;
if (typeof module !== 'undefined' && module.exports) module.exports = E;
})(typeof window !== 'undefined' ? window : this);
