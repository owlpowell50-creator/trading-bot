/* Risk sheet for the vault's Performance view (Home/performance.html). Drop-in for Home/src/js/, owned there by the
   Home page chat; written by the risk scorecard thread (tools/risk, PLAYBOOK section 35). Measurement only.

   It reads state/risk/portfolio.json (about 40 KB, written by `python -m tools.risk run`) and draws one sheet: the
   portfolio table of every strategy, both paper bots and the two accounts together, with the out-of-range flags.
   With no file or no network it shows NO DATA, never an error or 0.00%.

   Wiring in Home/src (three lines):
     performance.src.html   <script src="js/risksheet.js"></script>            just BEFORE the js/perfapp.js line
     perfapp.js, FILES list { key: 'risk', path: 'state/risk/portfolio.json', kind: 'json', optional: true },
     perfapp.js, render()   sheets.appendChild(W.FBRiskSheet(h, files.risk, '07'));   after sourcesSheet('06')
*/
(function (W) {
  'use strict';
  var MIN = '−';
  function pc(x, d) { if (x === null || x === undefined) return '–'; var v = x * 100; if (Math.abs(v) < Math.pow(10, -(d || 1)) / 2) v = 0; return (v < 0 ? MIN : '') + Math.abs(v).toFixed(d === undefined ? 1 : d) + '%'; }
  function nm(x, d) { if (x === null || x === undefined) return '–'; return (x < 0 ? MIN : '') + Math.abs(x).toFixed(d === undefined ? 2 : d); }
  var SHORT = { 'inside': 'ok', 'outside': 'OUT', 'beyond extremes': 'OUT!', 'not judged': '–' };
  var MEAS = { beta: 'Beta', cvar95: 'CVaR 95%', drawdown: 'Drawdown' };

  W.FBRiskSheet = function (h, rec, num) {
    var sec = h('section', { cls: 'sheet', id: 'sheet-risk' });
    sec.appendChild(h('header', null, [h('h2', null, [h('i', { text: num || '07' }), 'Risk']),
      h('span', { cls: 'lb', text: 'measurement only · never changes a limit, never trades' })]));
    var d = rec && rec.ok && rec.data;
    if (!d || !Array.isArray(d.rows) || !d.rows.length) {
      sec.appendChild(h('p', { cls: 'nd', text: 'NO DATA · state/risk/portfolio.json ' + (rec && rec.exists === false ? 'not found yet' : 'could not be read') }));
      return sec;
    }
    var c = d.counts || {};
    sec.appendChild(h('p', { cls: 'nt', text: (c.outside || 0) + ' outside their backtest range, ' + (c.inside || 0) + ' inside, ' + (c.not_judged || 0) +
      ' not judged · generated ' + String(d.generated || '').replace('T', ' ').replace('Z', ' UTC') +
      ' · current period = live paper record (bots, accounts) or the Dec 2025 onward replay (strategies)' }));
    var head = ['Name', 'Days', 'Vol a year', 'VaR 95% hist · param · MC', 'CVaR 95% hist · param · MC', 'Max DD', 'Now DD', 'Beta', 'Beta · CVaR · DD', 'Result'];
    var t = h('table', { cls: 'mx risk' }, [h('thead', null, [h('tr', null, head.map(function (x) { return h('th', { text: x }); }))])]);
    var tb = h('tbody');
    d.rows.forEach(function (r) {
      var v = r.var95 || {}, cv = r.cvar95 || {}, fl = r.flags || [];
      var tip = fl.map(function (f) {
        var band = f.band ? (f.measure === 'beta' ? nm(f.band[0]) + ' to ' + nm(f.band[1]) : pc(f.band[0]) + ' to ' + pc(f.band[1])) : 'no range';
        return MEAS[f.measure] + ': ' + f.status + (f.direction ? ' (' + f.direction + ')' : '') + ', now ' +
          (f.measure === 'beta' ? nm(f.current) : pc(f.current)) + ' over ' + f.window_days + ' days, backtest band ' + band +
          (f.why ? ' · ' + f.why : '') + (f.low_confidence ? ' · low confidence' : '');
      }).join('\n');
      tb.appendChild(h('tr', { cls: r.flag === 'outside range' ? 'warn' : '' }, [
        h('td', { text: r.name, title: r.period + (r.from ? ', ' + r.from + ' to ' + r.to : '') }),
        h('td', { text: r.days === null || r.days === undefined ? '–' : String(r.days) }),
        h('td', { text: pc(r.vol_annual) }),
        h('td', { text: pc(v.historical, 2) + ' · ' + pc(v.parametric, 2) + ' · ' + pc(v.monte_carlo, 2) }),
        h('td', { text: pc(cv.historical, 2) + ' · ' + pc(cv.parametric, 2) + ' · ' + pc(cv.monte_carlo, 2) }),
        h('td', { text: pc(r.max_dd), title: r.dd_peak ? 'peak ' + r.dd_peak + ', low ' + r.dd_low + (r.dd_recovered ? ', recovered ' + r.dd_recovered : ', not recovered') : '' }),
        h('td', { text: pc(r.current_dd) }),
        h('td', { text: nm(r.beta), title: 'alpha a year ' + pc(r.alpha_annual) + ' (t ' + nm(r.alpha_t, 1) + ')' }),
        h('td', { text: fl.map(function (f) { return SHORT[f.status] || '–'; }).join(' · '), title: tip }),
        h('td', { text: (r.flag === 'outside range' ? '▲ ' : '') + r.flag + (r.low_confidence ? ' · low conf.' : '') })
      ]));
    });
    t.appendChild(tb);
    sec.appendChild(h('div', { style: 'overflow-x:auto' }, [t]));
    var L = d.limits || {};
    sec.appendChild(h('p', { cls: 'nt', text: 'Flags: ok inside the backtest band (5th to 95th percentile of the same measure on same-length backtest windows), OUT outside it, OUT! beyond anything the backtest saw. ' +
      'Locked limits for reference (read-only): day trader drawdown ' + pc(L.day_trader_max_drawdown, 0) + ', long-term halt ' + pc(L.long_term_drawdown_halt, 0) + '. Cards and lines: Research Loop/Risk Scorecard.' }));
    return sec;
  };
})(window);
