/* Financial Brain home page · pre-market briefing panel (proposed for Home/src; owner of the page: claude-3).
   Reads state/premarket/latest.json from GitHub main (the "home" block) and shows today's briefing in one card.
   Read only: no writes, no network of its own (the page's loader passes the parsed JSON in).
   view() is pure and tested in Node (premarket-panel.test.js); render() builds the DOM.
   A missing file shows NO DATA; a briefing older than one New York day shows STALE with its date. */
(function (root) {
'use strict';
var P = {};
P.SOURCE = { key: 'premarket', path: 'state/premarket/latest.json', kind: 'json', optional: true };
var ARROW = { up: '▲', down: '▼', sideways: '▶' };

function nyDate(ms) {
  try { return new Date(ms).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); }
  catch (e) { return new Date(ms).toISOString().slice(0, 10); }
}

/* json: the parsed latest.json (or null); now: ms. Returns plain data for render(). */
P.view = function (json, now) {
  var h = json && json.home;
  if (!h || !h.date) return { ok: false, title: 'Pre-market briefing', status: 'NO DATA', lines: ['state/premarket/latest.json is not on GitHub main yet'] };
  var today = nyDate(now || Date.now());
  var stale = h.date < today;
  var trend = (h.trend || []).map(function (t) {
    var a = function (k) { return t[k] ? ARROW[t[k]] || '?' : '–'; };
    return t.symbol + ' ' + a('short') + a('medium') + a('long');
  }).join('   ');
  var events = (h.events || []).map(function (e) { return e.time_ny + ' ' + e.name + (e.impact === 'HIGH' ? ' ●' : ''); });
  var watch = (h.watch || []).map(function (w) { return w.symbol + ' ' + w.below + ' – ' + w.above; });
  return {
    ok: true, title: 'Pre-market briefing · ' + h.date,
    status: stale ? 'STALE · ' + h.date : (h.trading_day === false ? 'MARKET CLOSED' : 'TODAY'),
    stopped: !!h.stopped,
    regime: h.regime && h.regime.label ? 'Regime: ' + h.regime.label + ' (' + (h.regime.note || 'description, not a signal') + ')' : null,
    headline: h.headline || '',
    trend: trend ? 'Trend short/medium/long: ' + trend : null,
    breadth: h.breadth ? 'Breadth: ' + h.breadth : null,
    events: events.length ? events : ['No medium or high impact event today'],
    watch: watch,
    risk: h.risk || '',
    note: h.note || '',
    foot: h.context_only || 'Context only.'
  };
};

P.render = function (el, json, now) {
  var v = P.view(json, now), D = el.ownerDocument;
  function add(tag, cls, txt) { var e = D.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; el.appendChild(e); return e; }
  el.textContent = '';
  add('h3', 'pm-title', v.title);
  add('span', 'pm-status' + (v.status === 'TODAY' ? '' : ' nd'), v.status);
  if (!v.ok) { v.lines.forEach(function (l) { add('p', 'nd', l); }); return v; }
  if (v.regime) add('p', 'pm-regime', v.regime);
  add('p', 'pm-head', v.headline);
  if (v.trend) add('p', 'pm-trend', v.trend);
  if (v.breadth) add('p', 'pm-breadth', v.breadth);
  var ul = add('ul', 'pm-events');
  v.events.forEach(function (t) { var li = D.createElement('li'); li.textContent = t; ul.appendChild(li); });
  if (v.watch.length) add('p', 'pm-watch', 'Levels to watch: ' + v.watch.join(' · '));
  add('p', 'pm-risk' + (v.stopped ? ' stop' : ''), v.risk);
  add('small', 'pm-foot', v.foot + ' Full note: ' + v.note);
  return v;
};

if (typeof module !== 'undefined' && module.exports) module.exports = P; else root.FBPremarket = P;
})(this);
