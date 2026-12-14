/* node vault-kit/home/premarket-panel.test.js : the panel's pure view, run by tests/test_premarket.py */
'use strict';
var assert = require('assert');
var P = require('./premarket-panel.js');
var NOW = Date.parse('2026-12-14T13:00:00Z');
var J = { home: { date: '2026-12-14', trading_day: true, headline: 'SPY short down', stopped: false,
  regime: { label: 'sideways', date: '2026-12-11' },
  trend: [{ symbol: 'SPY', short: 'down', medium: 'down', long: 'sideways' }, { symbol: 'QQQ', short: null, medium: 'up', long: 'up' }],
  breadth: 'weak', events: [{ time_ny: '08:30', name: 'Consumer Price Index', impact: 'HIGH' }],
  risk: 'Orders allowed on paper only', watch: [{ symbol: 'SPY', close: 705, above: 748, below: 686 }],
  note: 'Pre-Market/Briefing 2026-12-14.md', context_only: 'Context only.' } };
var v = P.view(J, NOW);
assert.strictEqual(v.ok, true);
assert.strictEqual(v.status, 'TODAY');
assert.ok(v.trend.indexOf('SPY ▼▼▶') >= 0, v.trend);
assert.ok(v.trend.indexOf('QQQ –▲▲') >= 0, v.trend);
assert.ok(v.events[0].indexOf('●') > 0);
assert.ok(v.regime.indexOf('not a signal') > 0);
assert.strictEqual(P.view(J, Date.parse('2026-12-16T13:00:00Z')).status, 'STALE · 2026-12-14');
var none = P.view(null, NOW);
assert.strictEqual(none.ok, false); assert.strictEqual(none.status, 'NO DATA');
assert.strictEqual(P.view({ home: { date: '2026-12-14', trading_day: false } }, NOW).status, 'MARKET CLOSED');
assert.deepStrictEqual(P.view({ home: { date: '2026-12-14' } }, NOW).events, ['No medium or high impact event today']);
assert.strictEqual(P.SOURCE.path, 'state/premarket/latest.json');
console.log('premarket panel: ok');
