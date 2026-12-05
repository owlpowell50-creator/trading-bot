"""
report.py - Obsidian notes of the Technical Market Analyst (Financial Brain 45.0), written only from calculations.

  Company/Technical/<TICKER> <date>.md              one technical report per ticker and day (Phase 16 format), with two
                                                     genuine price charts (daily ~6 months, weekly ~2 years) drawn as inline
                                                     SVG from the same bars: closes, moving averages, zones, trendlines, levels
  Company/00 - Technical Analysis Command Center.md  the dashboard, rebuilt from the signal memory
Charts are inline SVG because the vault's GitHub mirror copies notes (.md) only. Demonstrations go to
state/technical/demo/, never into Company/.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from ..data import ROOT
from . import memory as M
from . import signal as S

COMPANY = ROOT / "Company"
TECH = COMPANY / "Technical"
DASH = COMPANY / "00 - Technical Analysis Command Center.md"
DEMO_DIR = ROOT / "state" / "technical" / "demo"


def _p(x):
    return "-" if x is None else f"{x:,.2f}"


def _z(z):
    return f"{_p(z['low'])}-{_p(z['high'])} ({z['timeframe']}, {z['tests']} test(s), last {z['last_test']}{'; ' + z['note'] if z.get('note') else ''})" if z else "none found"


# ------------------------------------------------------------------------------------------------ chart
def svg_chart(tf_res, title, n, levels=None, width=760, height=300):
    pk = tf_res["_pk"]
    i = tf_res["_i"]
    a = max(0, i - n + 1)
    idx = list(range(a, i + 1))
    hi = max(pk["h"][j] for j in idx)
    lo = min(pk["l"][j] for j in idx)
    ma_keys = ["sma20", "sma50", "sma200"] if pk["tf"] == "daily" else ["sma10", "sma30", "sma40"]
    for k in ma_keys:
        vals = [pk[k][j] for j in idx if pk[k][j] is not None]
        if vals:
            hi, lo = max(hi, max(vals)), min(lo, min(vals))
    lv = levels or {}
    for v in (lv.get("entry"), lv.get("stop"), lv.get("t1")):
        if v:
            hi, lo = max(hi, v), min(lo, v)
    pad = (hi - lo) * 0.05 or 1
    hi, lo = hi + pad, lo - pad
    L, R, T, B = 52, 10, 22, 26
    W, H = width - L - R, height - T - B
    x = lambda j: L + (j - a + 0.5) * W / len(idx)  # noqa: E731
    y = lambda p: T + (hi - p) * H / (hi - lo)  # noqa: E731
    bw = max(1.0, W / len(idx) * 0.6)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px;font-family:sans-serif;font-size:10px">',
           f'<rect x="0" y="0" width="{width}" height="{height}" fill="#0f1420" rx="6"/>',
           f'<text x="{L}" y="14" fill="#cbd5e1" font-size="11">{title}</text>']
    for z in tf_res["zones"]:
        if z["high"] < lo or z["low"] > hi:
            continue
        col = "#22c55e" if z["role"] == "support" else ("#ef4444" if z["role"] == "resistance" else "#eab308")
        out.append(f'<rect x="{L}" y="{y(min(hi, z["high"])):.1f}" width="{W}" height="{max(1.0, y(max(lo, z["low"])) - y(min(hi, z["high"]))):.1f}" '
                   f'fill="{col}" fill-opacity="0.13"/>')
    for k in range(5):
        p = lo + (hi - lo) * k / 4
        out.append(f'<line x1="{L}" x2="{L + W}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#334155" stroke-width="0.5"/>'
                   f'<text x="4" y="{y(p) + 3:.1f}" fill="#94a3b8">{p:,.2f}</text>')
    for j in idx:
        o, h, l_, c = pk["o"][j], pk["h"][j], pk["l"][j], pk["c"][j]
        col = "#22c55e" if c >= o else "#ef4444"
        out.append(f'<line x1="{x(j):.1f}" x2="{x(j):.1f}" y1="{y(h):.1f}" y2="{y(l_):.1f}" stroke="{col}" stroke-width="0.8"/>'
                   f'<rect x="{x(j) - bw / 2:.1f}" y="{y(max(o, c)):.1f}" width="{bw:.1f}" height="{max(0.8, abs(y(o) - y(c))):.1f}" fill="{col}"/>')
    colors = {"sma20": "#38bdf8", "sma50": "#f59e0b", "sma200": "#a78bfa", "sma10": "#38bdf8", "sma30": "#f59e0b", "sma40": "#a78bfa"}
    for k in ma_keys:
        pts = [f"{x(j):.1f},{y(pk[k][j]):.1f}" for j in idx if pk[k][j] is not None]
        if len(pts) > 1:
            out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{colors[k]}" stroke-width="1.2"/>')
    for name, tl in (tf_res.get("trendlines") or {}).items():
        if tl and tl.get("valid"):
            (d1, p1), (d2, p2) = tl["anchors"]
            j1 = pk["dates"].index(d1)
            j1c = max(j1, a)
            p1c = p1 + tl["slope_per_bar"] * (j1c - j1)
            out.append(f'<line x1="{x(j1c):.1f}" y1="{y(p1c):.1f}" x2="{x(i):.1f}" y2="{y(tl["value_now"]):.1f}" stroke="#e2e8f0" stroke-dasharray="4 3" stroke-width="1"/>')
    for key, col, lab in (("entry", "#38bdf8", "entry"), ("stop", "#ef4444", "stop"), ("t1", "#22c55e", "T1")):
        v = lv.get(key)
        if v:
            out.append(f'<line x1="{L}" x2="{L + W}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="2 2"/>'
                       f'<text x="{L + W - 40}" y="{y(v) - 2:.1f}" fill="{col}">{lab} {v:,.2f}</text>')
    out.append(f'<text x="{L}" y="{height - 8}" fill="#94a3b8">{pk["dates"][a]}</text>'
               f'<text x="{L + W - 60}" y="{height - 8}" fill="#94a3b8">{pk["dates"][i]}</text>'
               f'<text x="{L + W / 2 - 150:.0f}" y="{height - 8}" fill="#94a3b8">' + " ".join(f'<tspan fill="{colors[k]}">{k.upper()}</tspan>' for k in ma_keys)
               + ' <tspan fill="#22c55e">support</tspan> <tspan fill="#ef4444">resistance</tspan> <tspan fill="#e2e8f0">trendline</tspan></text>')
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------------------------------------ the report
def tf_section(x, label):
    t = x["trend"]
    ma = x["moving_averages"]
    mo = x["momentum"]
    mas = "; ".join(f"{r['ma']} {_p(r['value'])} (price {r.get('price_vs', '-')}, {r.get('distance_pct', '-')}%, {r.get('slope', '-')})" for r in ma["rows"])
    tl = x["trendlines"]
    tls = "; ".join(f"{k} line now {_p(v['value_now'])} through {v['anchors'][0][0]} and {v['anchors'][1][0]}" + (f", BROKEN {v['broken_on']}" if v.get("broken_on") else "")
                    if v and v.get("valid") else f"{k}: {v['why'] if v else 'no pivots'}" for k, v in tl.items())
    fmt = lambda r: (f"{r['value']:+.1%}" if str(r["indicator"]).startswith("Rate of change") and r["value"] is not None else r["value"])  # noqa: E731
    moms = "; ".join(f"{r['indicator']} {fmt(r)} ({r['change']}, {r['reading']}, {r['vs_trend']} the trend; {r['context']})" for r in mo["rows"])
    rg = t.get("regression") or {}
    lines = [f"## {label}", "",
             f"- **Trend:** {t['view']} - {t.get('rule', '')}. Reference {t.get('reference_ma')} {_p(t.get('ma'))}, slope {t.get('ma_slope_pct')}%; "
             f"structure: {t['structure'].get('label')} ({t['structure'].get('detail', '')}); regression over {rg.get('bars')} bars: "
             f"{rg.get('slope_pct_per_bar')}% a bar, t {rg.get('t_stat')}, R² {rg.get('r2')}" + ("; consolidating" if t.get("consolidation") else ""),
             f"- **Moving averages:** {mas}. Alignment ({ma['alignment_of']}): {ma['alignment']}." + (f" {ma['cross']['pair']}: {ma['cross']['state']}, "
             f"{ma['cross']['bars_since']} bars ({ma['cross']['note']})." if ma.get("cross") else "") + f" Distance from the reference average: {ma['extension_atr']} ATR"
             + (" (OVEREXTENDED)" if ma["overextended"] else ""),
             f"- **Support:** primary {_z(x['support'][0] if x['support'] else None)}; secondary {_z(x['support'][1] if len(x['support']) > 1 else None)}",
             f"- **Resistance:** primary {_z(x['resistance'][0] if x['resistance'] else None)}; secondary {_z(x['resistance'][1] if len(x['resistance']) > 1 else None)}"
             + (f"; price inside {_z(x['inside'][0])}" if x["inside"] else ""),
             f"- **Trendlines:** {tls}",
             f"- **Momentum:** {moms}. Family vote: **{mo['family_vote']}** ({mo['family_rule']})"
             + (f". Divergence: {mo['divergence']['type']}, {mo['divergence']['detail']}" if mo.get("divergence") else ". No divergence on the last two pivots")]
    if x["timeframe"] == "daily":
        v = mo["volume"]
        lines.append(f"- **Volume:** 20-day average {v['avg20']:,.0f}, 50-day {v['avg50']:,.0f} ({v['trend']}); last bar relative volume {v['relative_volume_last']}; "
                     f"up-day share of the last 20 bars {v['up_day_volume_share20']} ({v['reading']})" + (
                     "; volume concentrations: " + ", ".join(f"{_p(z['low'])}-{_p(z['high'])} ({z['share']:.0%})" for z in x["volume_zones"]) if x["volume_zones"] else ""))
    vc = mo["volatility"]
    lines.append(f"- **Volatility:** ATR {_p(vc['atr'])} ({(vc['atr_pct'] or 0):.2%} of price, percentile {vc['atr_pct_percentile']} of the last year); ADX {vc['adx14']} ({vc['adx_rule']})")
    lines.append("")
    return lines


def history_line(assessment=None):
    """What the pre-registered replay found for the rule version (state/technical/backtest.json), in one sentence."""
    p = ROOT / "state" / "technical" / "backtest.json"
    if not p.exists():
        return "no history replay yet: no rule here has a measured edge"
    b = json.loads(p.read_text())
    tb, f20 = b["buy"]["trades"], b["buy"]["forward"].get("20", {})
    sell20 = b["sell_hypothetical_holdings"]["forward"].get("20", {})
    base = (f"replay {b['protocol']} ({b['window'][0][:4]}-{b['window'][1][:4]}, today's S&P 500 members, {b['generated'][:10]}): "
            + ("historically supported (not validated)" if b["supported"] else "NOT supported")
            + f"; BUY candidates averaged {tb.get('mean_net_r')} R per trade after costs, target 1 before the stop in "
            f"{(tb.get('target1_before_stop_share') or 0):.0%} of trades, and {f20.get('mean_excess_vs_universe', 0):+.2%} vs the same-date universe over 20 sessions")
    if assessment and assessment.startswith(("SELL", "HOLD")):
        base += (f"; SELL / REDUCE calls on hypothetical holdings were followed by {sell20.get('mean_excess_vs_universe', 0):+.2%} vs the universe over "
                 f"20 sessions ({'informative' if b.get('sell_rule_informative') else 'not shown to be informative'})")
    return base + ". Treat the assessment as a description of the chart, not an edge."


def _news(n):
    if n.get("error") or "items" not in n:
        return n.get("error") or n.get("note") or "none"
    it = "; ".join(f"{x['headline']} ({x['category']}, {str(x['published_at'])[:10]})" for x in n["items"]) or "no recent headline for this ticker"
    mac = ", ".join(f"{x['name']} {str(x['at_ny'])[:16].replace('T', ' ')} New York" for x in n.get("macro_next_7_days", []))
    cd = "; ".join(f"results date {x['date']} ({x['headline']})" for x in n.get("company_dates", []))
    return it + (f"; {cd}" if cd else "") + (f"; major scheduled releases in the next 7 days: {mac}" if mac else "") + f" (source generated {str(n.get('generated'))[:16]})"


def markdown(r, run, demo=False):
    sig, D, W = r["signal"], r["daily"], r["weekly"]
    idn = r.get("identity") or {}
    lv = sig.get("levels") if sig["assessment"] == S.BUY else None
    ev = sig.get("evidence") or {"families": []}
    st = (lv or {}).get("setup")
    levels = {"entry": st["entry"]["price"], "stop": st["stop"]["price"], "t1": st["target1"]["price"]} if st else None
    head = ["---", "categories:", '  - "[[Research]]"', "type: technical-report", f"ticker: {r['symbol']}", f"created: {run['time'][:10]}",
            f"assessment: \"{sig['assessment']}\"", f"signal: {r.get('id') or 'not recorded (unchanged since the last record)'}", "generated: bot/technical", "tags:", "  - technical-analysis", "---", ""]
    b = [f"# {'DEMONSTRATION (' + run['provider']['label'] + ' DATA) - ' if demo else ''}Technical analysis report: {r['symbol']}", ""]
    if demo:
        b += ["> [!warning] Demonstration on labelled " + run["provider"]["label"].lower() + " data. Not today's market.", ""]
    b += [f"> [!{'success' if sig['assessment'] == S.BUY else 'info'}] **{sig['assessment']}** - {sig.get('reason')}. "
          f"{(ev.get('strength') or '')}. This is a rule output, not a forecast; no success probability is claimed.", "",
          f"- **Ticker:** {r['symbol']} · **Company:** {idn.get('name') or '-'} · **Exchange:** {idn.get('exchange') or '-'} · **SEC CIK:** {idn.get('cik') or '-'} · **Currency:** USD",
          f"- **Analysis timestamp:** {run['time']} · **Data provider:** {idn.get('provider')} ({idn.get('label')}); {idn.get('adjustment')}",
          f"- **Last verified market price:** {_p(D['close'])} (close of {D['as_of']})",
          f"- **Data freshness:** {r['fresh']['detail']}" + (f"; {r['weekly_last_incomplete']['note']} ({r['weekly_last_incomplete']['week']})" if r.get("weekly_last_incomplete") else ""),
          f"- **Corporate actions (last 2 years):** " + (json.dumps(r.get("corporate_actions")) if r.get("corporate_actions") else "-"), ""]
    b += tf_section(W, "1. Weekly chart analysis (broader trend; completed weeks only)")
    b += [svg_chart(W, f"{r['symbol']} weekly, completed weeks to {W['as_of']} (candles, SMA10/30/40, zones, trendlines)", 104), ""]
    b += tf_section(D, "2. Daily chart analysis (timing)")
    b += [svg_chart(D, f"{r['symbol']} daily to {D['as_of']} (candles, SMA20/50/200, zones, trendlines" + (", entry/stop/T1)" if levels else ")"), 130, levels), ""]
    b += ["## 3. Multi-timeframe assessment", "", f"- **Weekly and daily agreement:** {sig.get('alignment')}",
          "- **Evidence by family (each votes once):**", ""]
    b += [f"  - {f['family']}: **{f['stance']}** - {f['why']}" for f in ev["families"]]
    lean = "bullish" if sig["assessment"] == S.BUY else ("bearish" if sig["assessment"] == S.SELL else
                                                          ("bullish" if ev.get("net", 0) > 0 else "bearish" if ev.get("net", 0) < 0 else None))
    contra = [f for f in ev["families"] if lean and f["stance"] in ("bullish", "bearish") and f["stance"] != lean]
    reg = r.get("regime") or {}
    b += ["", f"- **Conflicting evidence:** " + ("; ".join(f"{f['family']} ({f['why'][:90]})" for f in contra) or "none"),
          f"- **Current technical regime:** S&P 500 trend {reg.get('trend')}, volatility {reg.get('volatility')} (method R1, as of {reg.get('as_of')})", "",
          "## 4. Trading signal", "", f"- **Assessment:** **{sig['assessment']}**", "- **Step-by-step reasoning:**", ""]
    b += [f"  {s}" for s in sig["steps"]]
    b += ["", f"- **Conditions required:** a BUY CANDIDATE needs both trends bullish, a breakout or held-support trigger, momentum not bearish, "
          f"not overextended and at least {2.0:.1f}:1 reward-to-risk after costs to a real level",
          f"- **Invalidation conditions:** " + ("; ".join(st["invalidation"]) if st else (sig.get("invalidation") or "not applicable (no position or candidate)")),
          f"- **Signal expiration:** " + (st["expiry"]["rule"] if st else "re-evaluated at the next daily close"),
          f"- **Historical evidence for these rules ({S.VERSION}):** " + history_line(sig["assessment"]), "",
          "## 5. Potential trade levels", ""]
    if lv:
        b += [f"- **Entry:** {st['entry']['condition']}", f"- **Stop:** {_p(st['stop']['price'])} - {st['stop']['method']}",
              f"- **Target 1:** {_p(st['target1']['price'])} - {st['target1']['method']}",
              f"- **Target 2:** " + (f"{_p(st['target2']['price'])} - {st['target2']['method']}" if st.get("target2") else "none defensible"),
              f"- **Reward-to-risk:** {lv['reward_risk']} before costs, {lv['reward_risk_after_costs']} after costs; stop {lv['risk_atr']} ATR away",
              f"- **Expected holding period:** {lv['holding_period']}",
              f"- **Costs and execution assumptions:** {lv['cost_bp_round_trip']:.0f} bp round trip (10 bp a side, 02 - Risk Limits); a gap can fill "
              f"beyond any level; size {lv['sizing']['qty']} shares (${lv['sizing']['position_usd']:,.0f}, ${lv['sizing']['risk_usd']:,.0f} at risk, "
              f"limits: $500 or 1% of equity a trade, 20% of equity a position)"]
    else:
        b += ["No trade levels: " + ("the assessment is not a buy candidate, so exact entry and exit levels would be invented precision." if r["daily"] else "price history too short.")]
    ra = r.get("risk_agent")
    b += ["", "## 6. Risks", "",
          f"- **Volatility:** ATR {(D['momentum']['volatility']['atr_pct'] or 0):.2%} of price a day (percentile {D['momentum']['volatility']['atr_pct_percentile']}); gaps can skip stops",
          f"- **Liquidity:** 20-day average volume {D['momentum']['volume']['avg20']:,.0f} shares",
          f"- **Trend uncertainty:** {sig.get('alignment')}; structure (daily) {D['trend']['structure'].get('label')}",
          f"- **Relevant portfolio exposures:** " + ("held by the long-term paper account" if r["held"] else "not held by either bot")
          + (f"; FB42 risk check: {ra.get('warnings') or ra.get('unavailable') or 'no warnings'}" if ra else ""),
          f"- **Fundamentals (context for the long-term bot):** " + (f"revenue growth {r['fundamentals'].get('revenue_growth')}, operating margin "
          f"{r['fundamentals'].get('operating_margin')}, FCF margin {r['fundamentals'].get('fcf_margin')}, quality score {r['quality'].get('score')} "
          f"(latest fiscal year to {r['fundamentals'].get('latest_period_end')})" if r["fundamentals"].get("available") else r["fundamentals"].get("why")),
          "- **News and scheduled events (FB43, context only, never a trigger):** " + _news(r.get("news") or {}),
          "- **Data limitations:** daily and weekly bars only (no intraday validation); support and resistance are zones where price reacted before, "
          "not barriers; indicators describe the past; no rule here has a validated edge", "",
          "## 7. What would change the signal?", ""]
    b += [f"- {x}" for x in changes(r)]
    b += ["", "## 8. Sources and calculations", "",
          f"- Prices: {idn.get('provider')}, daily bars, SIP feed, adjusted for splits and dividends; weekly bars aggregated by ISO week from the same "
          "series (bot/technical/weekly.py); completed bars only",
          "- Indicators: bot/opportunity/indicators.py (SMA, EMA, Wilder RSI and ATR, MACD 12/26/9, ADX 14, rate of change); zones, trendlines, "
          "structure and the signal rules: bot/technical/analysis.py and signal.py, rule version " + S.VERSION,
          f"- Signal memory: `{run.get('log', 'not recorded')}` id `{r.get('id', '-')}` · dashboard [[00 - Technical Analysis Command Center]]", ""]
    return "\n".join(head + b)


def changes(r):
    D, W = r["daily"], r["weekly"]
    out = []
    if W["trend"]["view"] != "bullish":
        out.append(f"A completed weekly close above the rising 30-week average ({_p(W['trend'].get('ma'))}) with higher highs and lows would turn the weekly trend bullish")
    else:
        out.append(f"A completed weekly close below the 30-week average ({_p(W['trend'].get('ma'))}) would end the bullish weekly trend")
    if D["resistance"]:
        out.append(f"A daily close above the resistance zone {_p(D['resistance'][0]['low'])}-{_p(D['resistance'][0]['high'])} would be a breakout trigger")
    if D["support"]:
        out.append(f"A daily close below the support zone {_p(D['support'][0]['low'])}-{_p(D['support'][0]['high'])} by more than 0.25 ATR would invalidate it")
    out.append(f"The momentum family turning {'bearish' if D['momentum']['family_vote'] != 'bearish' else 'bullish'} (two of RSI, MACD histogram, rate of change)")
    return out


def write_report(r, run, demo=False):
    d = DEMO_DIR if demo else TECH
    d.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9 ._-]", "", f"{r['symbol']} {run['time'][:10]}")
    p = d / f"{name}.md"
    p.write_text(markdown(r, run, demo))
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


# ------------------------------------------------------------------------------------------------ dashboard
def write_dashboard(demo=False, path=None):
    L = M.log(demo)
    recs = L.load()
    an = [r for r in recs if r["kind"] == "analysis"]
    obs = {}
    for r in recs:
        if r["kind"] == "observation":
            obs[r["ref"]] = r["data"]
    ok, probs = L.verify() if L.path.exists() else (True, [])
    latest = {}
    for r in an:
        latest[r["data"]["symbol"]] = r
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    last = an[-1]["data"] if an else None
    lines = ["---", "categories:", '  - "[[Research]]"', "type: dashboard", "generated: bot/technical", f"updated: {now[:10]}", "tags:",
             "  - technical-analysis", "---", "", "# 00 - Technical Analysis Command Center", "",
             "> [!info] Financial Brain 45.0, the Technical Market Analyst: daily and weekly charts, support and resistance zones, trendlines, "
             "moving averages, momentum and volume, reconciled into BUY CANDIDATE / HOLD / SELL-REDUCE / NO TRADE with every step shown. "
             "Research only: it places no orders and no rule here has a validated edge. Every value below comes from `state/learn/technical_signals.jsonl`.", ""]
    lines += (["> [!warning] History replay of the signal rules", "> " + history_line() + " Details: [[Backtest of the technical signal rules v1]]; lesson: [[Trend-aligned chart buy signals did not beat the average stock]].", ""]
              if (ROOT / "state" / "technical" / "backtest.json").exists() else [])
    lines += [
             "## Status", "", "| Item | Value |", "|---|---|",
             f"| Signal memory | {len(an)} analyses, {len(obs)} with observations · hash chain {'intact' if ok else 'BROKEN'} |",
             f"| Latest analysis | " + (f"{last['time']} ({last['data_version']['provider']}, {last['data_version']['label']})" if last else "none") + " |",
             f"| Market-data freshness | " + (f"last bar {last['data_version']['last_bar']}" if last else "-") + " |",
             "| Ticker search | use Obsidian search for `ticker: NVDA` (every report has a `ticker` property) or the table below |", ""]
    lines += ["## Latest assessment per ticker", "", "| Ticker | As of | Weekly | Daily | Assessment | Strength | Support | Resistance | Levels |",
              "|---|---|---|---|---|---|---|---|---|"]
    for sym, r in sorted(latest.items()):
        d = r["data"]
        ind = d["indicators"]
        sup = ind["daily"]["support"][0] if ind["daily"]["support"] else None
        res = ind["daily"]["resistance"][0] if ind["daily"]["resistance"] else None
        lv = d.get("levels") if d["assessment"].startswith("BUY") else None
        lvs = f"entry {_p(lv['setup']['entry']['price'])} / stop {_p(lv['setup']['stop']['price'])} / T1 {_p(lv['setup']['target1']['price'])}" if lv else "-"
        lines.append(f"| {sym} | {d['as_of']} | {ind['weekly']['trend']['view']} | {ind['daily']['trend']['view']} | {d['assessment']} | "
                     f"{(d.get('evidence') or {}).get('net', '-')} | {_p(sup['low']) + '-' + _p(sup['high']) if sup else '-'} | "
                     f"{_p(res['low']) + '-' + _p(res['high']) if res else '-'} | {lvs} |")
    if not latest:
        lines.append("| - | - | - | - | no analysis yet | - | - | - | - |")
    counts = {}
    for r in an:
        counts[r["data"]["assessment"]] = counts.get(r["data"]["assessment"], 0) + 1
    lines += ["", "## Signal history", "", "- " + ("; ".join(f"{k}: {v}" for k, v in counts.items()) or "none")]
    done = [(r, obs[r["id"]]) for r in an if r["id"] in obs]
    lines += ["", "## Forecast evaluation (observations after each signal)", ""]
    if done:
        kinds = {}
        for r, o in done:
            kinds.setdefault(o["kind"], []).append((r, o))
        for k, v in kinds.items():
            f20 = [o["forward"].get("20") for _, o in v if o["forward"].get("20") is not None]
            lines.append(f"- {k}: {len(v)}" + (f"; mean 20-session return after the signal {sum(f20) / len(f20):+.2%}" if f20 else ""))
    else:
        lines.append("- no observations yet: outcomes are recorded once later bars exist (`python -m bot.technical evaluate`)")
    br = ROOT / "state" / "technical" / "backtest.json"
    lines += ["", "## Learning status", ""]
    if br.exists():
        b = json.loads(br.read_text())
        lines.append(f"- History replay `{b.get('protocol')}` ({b.get('generated', '')[:10]}): " + b.get("headline", ""))
    else:
        lines.append("- No history replay yet.")
    lines += ["- A rule change becomes a new rule version, tested on a replay whose criteria are written first (champion vs challenger); only the owner adopts a rule.",
              "", "## Commands", "", "```bash",
              "python -m bot.technical analyze NVDA                     # ANALYZE TICKER (daily + weekly)",
              "python -m bot.technical scan watchlist:skill-pack         # SCAN WATCHLIST",
              "python -m bot.technical scan portfolio                    # SCAN PORTFOLIO (the bots' paper positions)",
              "python -m bot.technical scan index:sp500 --mode bullish-alignment   # FIND BULLISH TREND ALIGNMENT",
              "  (modes: bearish-alignment, support-tests, resistance-breakouts, momentum-reversals, approaching-resistance, improving-momentum)",
              "python -m bot.technical evaluate                          # EVALUATE PREVIOUS SIGNALS",
              "python -m bot.technical dashboard                         # GENERATE / refresh this report", "```", "",
              "On GitHub: Actions → *Technical analysis* → Run workflow (the market-data keys live there).", "",
              "Related: [[00 - Trading Opportunity Agent]] · [[02 - Risk Limits]] · [[00 - Financial Brain 40.0 Strategy Optimization]]", ""]
    p = path or ((DEMO_DIR / "00 - Technical Analysis Command Center (demo).md") if demo else DASH)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines))
    return str(p)
