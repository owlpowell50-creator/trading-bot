"""report.py - the Obsidian case study for Financial Brain 63.0, built only from the records in data/fb63."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from .common import ACCOUNT, DEC, DIR, OUTC, PREREG, RES, SNAP, read_json, sha256_file

NOTE = "00 - Financial Brain 63.0 Historical Investment Proof.md"


def tbl(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |" for r in rows]
    return out + [""]


def pct(x, d=1):
    return "n/a" if x is None else f"{x * 100:+.{d}f}%"


def usd(x):
    return "n/a" if x is None else f"${x:,.2f}"


def source_counts() -> dict:
    m = read_json(SNAP / "MANIFEST.json")
    c = {f: x["max"].get("rows") or x["max"].get("values") for f, x in m["files"].items() if x["max"].get("rows") or x["max"].get("values")}
    mac = read_json(SNAP / "macro.json")
    c["macro observations"] = sum(len(v.get("observations") or []) for v in mac.values())
    om = read_json(OUTC / "MANIFEST.json")
    for f in om["files"]:
        if f.startswith("prices_"):
            c["outcome " + f] = len((OUTC / f).read_text().strip().splitlines()) - 1
    c["outcome SEC filings"] = len(read_json(OUTC / "sec_filings_after.json")["filings"])
    c["outcome stories"] = len(read_json(OUTC / "news_after.json")["items"])
    wh = DIR / "audit" / "warehouse_extract.json"
    if wh.exists():
        c["warehouse facts"] = len(read_json(wh).get("facts") or [])
    return c


def stages(dec, sim, aud, pm) -> list:
    A = {s["stage"]: s for s in aud["stages"]}
    r = lambda k: A[k]["result"] if k in A else "-"  # noqa: E731
    v = dec["views"]
    sp = sim["stock_position"]
    return [
        ["1", "Historical company selection", "PASS", f"SHA-256 order over the FB40 universe (1,000 stocks at Sep 2025, delisted included); first eligible: {dec['company']['symbol']}", r("Company identity")],
        ["2", "Point-in-time financial research", "FAIL", "first-filed 10-K values before 2025-09-30; FY2020-21 net income and cash flow are the SPAC shell's", f"{r('Financial filing availability')} / {r('Financial data integrity (one reporting entity)')}"],
        ["3", "Historical news and economic conditions", "PASS WITH LIMITATIONS", "FRED to the cutoffs; SEC 8-K items; the news API holds no story before May 2026 (blocked)", r("Data leakage prevention")],
        ["4", "Fundamental analysis", "PASS WITH LIMITATIONS", f"stance {v['fundamental']['stance']} (unchanged without the shell years)", r("Financial calculations")],
        ["5", "Technical analysis", "PASS", f"FB45 {v['technical']['stance']}; RSI {v['technical']['indicators']['rsi14']:.1f}, MACD histogram {v['technical']['indicators']['macd_histogram']:+.3f}, ATR {v['technical']['indicators']['atr14']:.2f}", r("Technical indicator calculations")],
        ["6", "Valuation analysis", "BLOCKED", "no share count for a multi-class filer; free cash flow negative every year (no DCF without inventing)", r("Valuation logic")],
        ["7", "Investment hypothesis", "PASS WITH LIMITATIONS", "bull / base / bear not computable (no valuation); evidence for and against recorded", "-"],
        ["8", "Adversarial review", "PASS WITH LIMITATIONS", f"{len(dec['challenges'])} deterministic challenge checks, {sum(1 for c in dec['challenges'] if c['result'] == 'FLAG')} flags, none HIGH; no separate reviewer agent exists", "-"],
        ["9", "Quantitative validation", "PASS WITH LIMITATIONS", "the CIO's rule on 105 months before the decision: t = -0.12, no validated edge", r("Quantitative validation")],
        ["10", "Portfolio allocation", "PASS", f"candidate 92 shares = $3,312 (3.3%), $497 at risk; not bought", r("Risk checks")],
        ["11", "Independent risk review", "PASS WITH LIMITATIONS", f"gate {dec['risk_review']['decision']} ({', '.join(dec['risk_review']['failed'])}): the two data flags were real moves", r("Risk checks")],
        ["12", "CIO decision", "PASS", f"{dec['spec_decision']}: {dec['why']}", r("Historical decision timestamp and outcome seal")],
        ["13", "Simulated trade execution", "PASS (counterfactual)", f"no order placed; the candidate order replayed: fill {sp['fill']['date']} {usd(sp['fill']['fill_price'])}, stop {sp['exit']['date']} {usd(sp['exit']['price'])}", r("Order simulation")],
        ["14", "Transaction accounting", "PASS", "event ledger, every cash change traced; SPY dividends with ex and pay dates", f"{r('Cash reconciliation')} / {r('Corporate actions')} / {r('Fees')}"],
        ["15", "Portfolio performance", "PASS", f"account {usd(sim['account']['end'])}; counterfactual {pct(sim['performance']['stock_position']['total_return'])}; SPY {pct(sim['performance']['spy_position']['total_return'])}", r("P&L")],
        ["16", "Historical investment outcome", "PASS", "prices checked against Alpaca on 304 sessions (max difference below 0.001%)", f"{r('Final historical outcome')} / {r('Benchmark returns')}"],
        ["17", "Decision post-mortem", "PASS", "14 questions answered from the records", "-"],
        ["18", "Lessons learned", "PASS", "3 lessons: 1 repaired, 1 proposed, 1 open hypothesis", "-"],
        ["19", "Obsidian research integration", "PASS", "this note, 2 Wiki lessons, checkpoint 63", "-"],
        ["20", "Independent verification", "PASS WITH LIMITATIONS", f"{aud['counts']['PASS']} PASS, {aud['counts']['PASS WITH LIMITATIONS']} with limitations, {aud['counts']['FAIL']} FAIL, {aud['counts']['NOT APPLICABLE']} not applicable; {aud['independent_numerical_checks']} numerical checks", "-"],
    ]


def build(tests: dict) -> str:
    pre, dec, sim, aud, pm = read_json(PREREG), read_json(DEC / "decision.json"), read_json(RES / "simulation.json"), read_json(RES / "audit.json"), read_json(RES / "postmortem.json")
    exp = read_json(RES / "expected.json") if (RES / "expected.json").exists() else {}
    v, ind = dec["views"], dec["views"]["technical"]["indicators"]
    fs = dec["fact_sheet"]
    y = fs["years"][-1]
    lq = fs["latest_quarter"]
    sp, bp = sim["performance"]["stock_position"], sim["performance"]["spy_position"]
    stk = sim["stock_position"]
    mac = dec["macro"]["series"]
    g = lambda s: (mac.get(s) or {}).get("last") or [None, None]  # noqa: E731
    sel = read_json(SNAP / "selection.json")
    L = ["---", "categories:", '  - "[[Research]]"', '  - "[[Decisions]]"', "tags:", "  - financial-brain-63", "  - historical-case",
         f"case: {dec['case']}", f"company: {dec['company']['name']}", f"ticker: {dec['company']['symbol']}", f"decision_date: 2025-09-30",
         f"decision: {dec['spec_decision']}", f"decision_sha256: {sha256_file(DEC / 'decision.json')}", "updated: 2026-12-05", "---",
         "# Financial Brain 63.0 Historical Investment Proof", "",
         "> [!important] One real decision, made with only what was knowable on 30 September 2025, frozen before the outcome was downloaded",
         "> Hypothetical $100,000 research account; no order was sent anywhere; the paper bots and the owner's 30-day experiment were not touched. "
         "Every number below comes from the case records in the repo (`data/fb63/`, branch `claude-3/fb63`).", "",
         "## Executive summary", ""]
    L += tbl(["", ""], [
        ["Selected company", f"{dec['company']['name']} ({dec['company']['symbol']}), SEC CIK {dec['company']['cik']}, SIC {dec['company']['sic']} ({dec['company']['sic_description']})"],
        ["Historical decision date", "Tuesday 30 September 2025, 16:30 New York (after the close)"],
        ["Evaluation horizon", "to the close of 30 September 2026 (12 months), or the stop"],
        ["Original decision", f"**{dec['spec_decision']}**: {dec['why']}"],
        ["Simulated allocation", "none (the candidate order, 92 shares = $3,312, was recorded and replayed only to measure the decision)"],
        ["Starting capital", usd(ACCOUNT)],
        ["Ending capital", f"{usd(sim['account']['end'])} (cash; {pct(sim['account']['return'])})"],
        ["Benchmark result", f"SPY, same $3,312 at the same open: {pct(bp['total_return'])} ({usd(bp['pnl'])}); the candidate SMR order: {pct(sp['total_return'])} ({usd(sp['pnl'])}), stopped on {stk['exit']['date']}; held to the end without the stop: {pct(sim['performance']['stock_without_stop']['total_return'])}"],
        ["Independent audit status", f"{aud['counts']['PASS']} PASS, {aud['counts']['PASS WITH LIMITATIONS']} pass with limitations, **{aud['counts']['FAIL']} FAIL** (one reporting entity in the financial history), {aud['counts']['NOT APPLICABLE']} not applicable"]])
    L += ["> [!warning] Not a complete success",
          "> The lifecycle ran end to end on real records and the decision was frozen before the outcome, but one essential input failed the audit: the "
          "first-filed history mixed the pre-merger SPAC shell's numbers into NuScale's FY2020-21. The decision did not depend on those years "
          "(the stance is NEGATIVE without them) and the CIO engine has been repaired, but the stage is recorded as FAIL. Valuation was blocked and "
          "no historical news archive exists.", "",
          "## Historical information set", "",
          f"Frozen by a separate GitHub job (commit `7593f59`) before the decision ran; manifest SHA-256 `{dec['integrity']['snapshot']['manifest_sha256'][:16]}…`. "
          "The decision ran as its own process with a file guard: it could open only the snapshot, the pre-registration and program code "
          f"(blocked reads: {len(dec['integrity']['guard']['blocked_attempts'])}, FB41's request for the cost setting, whose fallback equals the note's 10 bp).", ""]
    L += tbl(["Source", "Cutoff rule", "In the snapshot"], [
        ["Daily prices (Yahoo; Alpaca as a second source)", "bars dated on or before 2025-09-30; later splits undone; total return rebuilt from dividends to the cutoff", f"SMR 900 days from its May 2022 listing, SPY and XLI 2,702 days; Alpaca's as-traded closes agree to 6e-8 on all 900 SMR days"],
        ["SEC financial statements", "first filed before 2025-09-30", "3,670 values, latest filed 2025-08-07 (Q2 2025 10-Q)"],
        ["SEC filings list", "accepted before 16:30 New York", "400 most recent filings, latest accepted 2025-09-26"],
        ["News (Alpaca / Benzinga)", "created before 16:30 New York", "**0 stories**: the API returns nothing for any 2025 window (also for SPY and AAPL); its earliest SMR story is from 2026-05-01. Blocked."],
        ["Macro (FRED)", "daily series to 2025-09-29; weekly claims to 2025-09-18; monthly to July 2025 (today's vintage)", f"10-year {g('DGS10')[1]}%, 3-month bill {g('DTB3')[1]}%, fed funds {g('DFF')[1]}%, Baa spread {g('BAA10Y')[1]}, VIX {g('VIXCLS')[1]}, unemployment {g('UNRATE')[1]}% (July), Sahm indicator {g('SAHMREALTIME')[1]}"],
        ["Strategy research", "nothing of this Brain dated after the decision", "the ledger and FB40 records (Nov-Dec 2026) were not used; the quant test was re-run on data to Sep 2025"]])
    L += [f"Selection: the FB40 universe of {sel['universe_size']} stocks at the end of September 2025 was sorted by SHA-256 of 'FB63-CASE-1|' + ticker; the first in "
          f"that order, SMR (key `{sel['walk'][0]['order_key'][:12]}…`), passed every check: 5 annual revenue values first filed before the cutoff, SIC 3443 (not "
          "financial), 900 daily bars, close $36.00. Prices were not looked at to choose it. Not in the owner's warehouse as a security (the warehouse "
          "has its SEC facts but no prices), so it served as a cross-check of identity and revenue only.", "",
          "## Company research", ""]
    L += tbl(["Fiscal year", "Revenue", "Growth", "Operating income", "Net income (Class A)", "Operating cash flow", "Free cash flow", "Filed"],
             [[x["fiscal_year_end"][:4], usd(x["revenue"]), pct(x.get("revenue_growth")), usd(x.get("operating_income")), usd(x.get("net_income")), usd(x.get("ocf")),
               usd(x.get("fcf")), x["filed"]] for x in fs["years"]])
    L += [f"**Latest quarter** (to {lq['quarter_end']}, filed {lq['filed']}): revenue {usd(lq['revenue'])} ({pct(lq['revenue_yoy'])} on a year earlier), operating "
          f"income {usd(lq['operating_income'])}, net income {usd(lq['net_income'])}. **Balance sheet** (FY2024): cash {usd(y.get('cash'))}, no reported debt, "
          f"current ratio {y['current_ratio']:.2f}, equity {usd(y.get('equity'))}. Diluted shares {pct(y.get('diluted_shares_change'))} in a year.", "",
          f"**Fundamental stance: {v['fundamental']['stance']}** (tools/fb46/cio.py fundamental_view): revenue growth slowing (+93% to +62%) while the net margin "
          "worsened (-256% to -369%).", "",
          "> [!bug] Wrong reporting entity in two years",
          "> FY2020 and FY2021 net income (-$0.1 million and +$3.2 million) and FY2021 operating cash flow are the first filings of Spring Valley "
          "Acquisition Corp, the SPAC that became NuScale in May 2022. NuScale's own 10-K (filed 2024-03-15) shows FY2021 net income of -$102.5 million. "
          "The stance is NEGATIVE without those years too. Also: net income here is the Class A share only (FY2024 consolidated loss -$348.4 million, of "
          "which -$211.8 million belongs to non-controlling interests).", "",
          "## Technical analysis", ""]
    L += tbl(["Indicator (2025-09-30)", "Value"], [
        ["Close; 20 / 50 / 200-day average", f"${ind['close']:.2f}; ${ind['sma20']:.2f} / ${ind['sma50']:.2f} / ${ind['sma200']:.2f}"],
        ["Weekly 10 / 40-week average (last complete week ${:.2f})".format(ind["weekly_close_last_complete"]), f"${ind['weekly_sma10']:.2f} / ${ind['weekly_sma40']:.2f}"],
        ["RSI 14", f"{ind['rsi14']:.1f}"], ["MACD / signal / histogram", f"{ind['macd_macd']:+.3f} / {ind['macd_signal']:+.3f} / {ind['macd_histogram']:+.3f} (falling)"],
        ["ATR 14", f"${ind['atr14']:.2f} ({ind['atr14_pct'] * 100:.1f}% of price)"],
        ["Volatility 20 / 60 / 252 days (annualised)", f"{ind['vol20_annual']:.0%} / {ind['vol60_annual']:.0%} / {ind['vol252_annual']:.0%}"],
        ["52-week range; distance from the high", f"${ind['low_52w']:.2f}-${ind['high_52w']:.2f}; {pct(ind['from_52w_high'])}"],
        ["60-day support / resistance", f"${ind['support_60d']:.2f} / ${ind['resistance_60d']:.2f}"],
        ["Return 1 / 3 / 12 months; 12-1 momentum", f"{pct(ind['return_1m'])} / {pct(ind['return_3m'])} / {pct(ind['return_12m'])}; {pct(ind['momentum_12_1'])}"],
        ["Volume 20-day vs 60-day", f"{pct(ind['volume_trend'])} ({ind['volume_20d_avg'] / 1e6:.1f} million shares a day)"],
        ["Beta / correlation to SPY (1 year)", f"{v['technical']['beta']:.2f} / {dec['views']['exposure']['metrics']['corr']:.2f}"]])
    L += [f"**FB45 stance: {v['technical']['stance']}** ({v['technical']['fb45'].get('assessment')}): " + "; ".join(v["technical"]["evidence"][:3]) + ". "
          f"The CIO's older minimal view would have said {v['technical']['cio_minimal_technical_view']['stance']} (price above its 200-day average with +191% momentum). "
          "Only bars on or before 2025-09-30 were used; the incomplete week was excluded by FB45.", "",
          "## News and macro", "",
          "No dated news headline exists for 2025 in the Brain's news source, so the news line rests on SEC 8-K filings: " + v["news"]["evidence"][1] + ". "
          "No negative item (bankruptcy, impairment, delisting notice, non-reliance) in 90 days: **NEUTRAL**.", "",
          f"Macro backdrop (context, no CIO vote): 10-year Treasury {g('DGS10')[1]}% and 2-year {g('DGS2')[1]}% on {g('DGS10')[0]}, fed funds {g('DFF')[1]}%, "
          f"CPI inflation {mac.get('cpi_inflation_yoy', 0) * 100:.1f}% a year to July, unemployment {g('UNRATE')[1]}%, jobless claims {g('ICSA')[1]:,.0f} "
          f"(week to {g('ICSA')[0]}), VIX {g('VIXCLS')[1]}, Baa credit spread {g('BAA10Y')[1]} points. Industrials ETF XLI and SPY prices were frozen for context.", "",
          "## Investment thesis", ""]
    th = dec["thesis"]
    L += tbl(["", ""], [["Bull case", th["bull"]], ["Base case", th["base"]], ["Bear case", th["bear"]],
                        ["Supporting evidence", "; ".join(th["supporting_evidence"]) or "none"],
                        ["Contradictory evidence", "; ".join(th["contradictory_evidence"])],
                        ["Key assumptions", "; ".join(th["key_assumptions"])], ["Main risks", "; ".join(th["main_risks"])],
                        ["Horizon", th["time_horizon"]], ["Invalidation", "; ".join(th["invalidation"])]])
    L += ["Facts are the filed numbers and prices; nothing here is a forecast. No price target was produced: without a share count and with negative "
          "free cash flow, any target would have been invented.", "", "## Adversarial review", "",
          "No separate reviewer agent exists in the code (the research desk's skeptic angle is a scheduled prompt), so the thesis was challenged by "
          "deterministic checks. No message from an imaginary reviewer was written.", ""]
    L += tbl(["Check", "Result", "Detail", "Resolution"], [[c["check"], c["result"] + (f" ({c['severity']})" if c["severity"] else ""), c["detail"], c["resolution"]]
                                                          for c in dec["challenges"]])
    q = read_json(SNAP / "quant_validation.json")
    L += ["## Quantitative validation", "",
          f"The CIO approves only with a validated edge. Its own rule (fundamental SUPPORTIVE and trend SUPPORTIVE, equal weight, monthly, 20 bp per turnover) "
          f"was tested on the FB40 universe for {q['first_return_month']} to {q['last_return_month']} ({q['months']} months, all before the decision): excess over the "
          f"equal-weight universe {pct(q['excess_vs_equal_weight_universe']['full']['annualised'])} a year, t = {q['excess_vs_equal_weight_universe']['full']['t']:.2f}; "
          f"2017-2020 {pct(q['excess_vs_equal_weight_universe']['halves']['2017-01..2020-12']['annualised'])}, 2021-2025 "
          f"{pct(q['excess_vs_equal_weight_universe']['halves']['2021-01..2025-09']['annualised'])}. **{q['verdict']}** (bar: t of at least 2 and positive in both halves). "
          f"Holdings per month: median {q['holdings']['median']}. Limits: a monthly trend proxy, not FB45's daily analysis; no news in the rule.", "",
          "## Risk management", ""]
    L += tbl(["Check", "Result", "Detail"], [[f"{c['n']}. {c['check']}", c["result"], c["detail"]] for c in dec["risk_review"]["checks"]])
    al = dec["allocation"]
    L += [f"**Risk officer: {dec['risk_review']['decision']}.** The two failures are the data report's flags on real moves of +40.0% (2024-10-16) and -27.5% "
          "(2025-01-27), which Alpaca's prices confirm: the veto was right to be cautious, for the wrong stated reason (weakness 3).", "",
          f"Position risk of the candidate: {al['candidate_position']['shares']} shares, {usd(al['candidate_position']['notional'])} "
          f"({al['candidate_position']['share_of_account'] * 100:.1f}% of the account), {usd(-al['downside']['at_stop_usd'])} at the stop; one-year one-sigma move "
          f"{usd(al['volatility']['one_year_one_sigma_usd'])}; {al['downside']['max_loss_under_assumptions']}. Liquidity was no constraint "
          f"(the order was {al['liquidity']['order_vs_60d_dollar_volume'] * 1e6:.1f} millionths of 60-day dollar volume).", "",
          "## CIO decision", "",
          f"**{dec['spec_decision']}** (engine: {dec['cio_engine_decision']}). {dec['why']}. Stances: " +
          ", ".join(f"{k} {s}" for k, s in dec["stances"].items()) + f". Dissent: {', '.join(dec['dissent']) or 'none'}. "
          f"Decision record `data/fb63/decision/decision.json`, SHA-256 `{sha256_file(DEC / 'decision.json')}`, committed in `7e457bd` at 16:23:26 UTC on "
          "5 December 2026; the outcome job started 11 seconds later (16:23:37 UTC) and its data commit is 16:23:51 UTC. Engine source hashes are inside the record.", "",
          "## Execution", "",
          "No order: the decision was NO TRADE. The candidate order was replayed under the pre-registered rules to measure the decision (counterfactual, "
          "clearly not a trade):", ""]
    L += tbl(["Step", "Date", "Detail"], [
        ["Market buy at the open + 10 bp", stk["fill"]["date"], f"{stk['fill']['qty']} shares at {usd(stk['fill']['fill_price'])} (open {usd(stk['fill']['open'])}); {stk['fill']['qty'] / stk['fill']['session_volume'] * 100:.4f}% of the session's volume, no partial fill"],
        ["Stop (85% of $36.00 = $30.60)", stk["exit"]["date"], f"Q3 results after the close on 2025-11-06; the next open $29.65 was already below the stop: filled at the open - 10 bp = {usd(stk['exit']['price'])}"],
        ["Costs", "", f"{usd(stk['costs_usd'])} (10 bp each way, no commission)"]])
    L += ["## Accounting", ""]
    L += tbl(["Ledger", "Events", "Final cash", "Reconciled"], [
        ["Research account (actual)", 1, usd(ACCOUNT), "yes (cash only)"],
        ["SMR counterfactual", len(stk["ledger"]), usd(stk["ledger"][-1]["cash_after"]), "yes" if stk["reconciliation"]["ok"] else "NO"],
        ["SPY benchmark", len(sim["benchmark_spy"]["ledger"]), usd(sim["benchmark_spy"]["ledger"][-1]["cash_after"]) + f" + {usd(sim['benchmark_spy']['dividends_receivable_at_end'])} dividend receivable",
         "yes" if sim["benchmark_spy"]["reconciliation"]["ok"] else "NO"]])
    L += ["Every change of cash or shares is one event with its source (`data/fb63/results/ledger_*.csv`). SMR paid no dividend and had no split in the "
          "horizon (Yahoo and Alpaca agree); SPY paid four dividends while held, booked on their ex dates and settled on their pay dates (the last is "
          "paid 2026-10-30, after the horizon, and is carried as a receivable).", "", "## Performance", ""]
    L += tbl(["", "Total return", "P&L", "Max drawdown", "Volatility"], [
        ["Decision: cash", "+0.0%", "$0.00", "0%", "0%"],
        ["Counterfactual SMR order (with the stop)", pct(sp["total_return"]), usd(sp["pnl"]), pct(sp["max_drawdown"]), f"{sp['vol_annual']:.0%}"],
        ["SMR held to the horizon without the stop (same fill and costs)", pct(sim["performance"]["stock_without_stop"]["total_return"]),
         usd(sim["performance"]["stock_without_stop"]["pnl"]), pct(sim["performance"]["stock_without_stop"]["max_drawdown"]),
         f"{sim['performance']['stock_without_stop']['vol_annual']:.0%}"],
        ["SPY, same notional and costs", pct(bp["total_return"]), usd(bp["pnl"]), pct(bp["max_drawdown"]), f"{bp['vol_annual']:.0%}"]])
    ck = sim["cio_63_session_checkpoint"]
    L += [f"CIO's own 63-session checkpoint ({ck['date']}): SMR {pct(ck['stock_total_return'])} vs SPY {pct(ck['spy_total_return'])}: the NO TRADE was "
          f"**{ck['verdict']}**. Opportunity cost against SPY: {usd(bp['pnl'])} on the candidate notional; cash earned 0 by the pre-registered rule "
          f"(3-month bills paid {g('DTB3')[1]}% at the decision). Path: SMR rose 48% to a $53.43 close on 2025-10-15, then fell to $7.90 on 2026-09-30.", "",
          "## Post-mortem", ""]
    L += tbl(["Question", "Answer"], [[x["q"], x["a"]] for x in pm["questions"]])
    L += ["## Learning", ""]
    L += tbl(["Lesson", "Observation", "Weakness or safeguard", "Improvement", "Validation", "Generalizable", "Memory status"],
             [[f"{x['id']} {x['title']}", x["observation"], x["type"], x["improvement"], x["validation"], x["generalizable"], x["memory_status"]] for x in pm["lessons"]])
    L += ["Wiki: [[First-filed early years of a SPAC successor belong to the shell]], [[A big one-day move confirmed by a second source is news, not a data error]]. "
          "Related: [[A backtest must use the numbers as first filed]], [[A small sample cannot tell skill from luck]].", "",
          "## System audit", "",
          "A separate pass (`tools/fb63/audit.py`) re-derived the critical numbers with its own code: a separate SEC parser, pandas indicators, a "
          "closed-form valuation check, an independent replay of the order, ledger sums, a total-return benchmark, and Alpaca and the owner's warehouse as "
          "second sources. It does not import the research or simulation modules.", ""]
    L += tbl(["Stage", "Result", "Evidence", "Discrepancies"], [[s["stage"], s["result"], s["evidence"], "; ".join(s["discrepancies"]) or "none"] for s in aud["stages"]])
    L += ["## Stage-by-stage result", ""]
    L += tbl(["#", "Stage", "Result", "Evidence", "Audit"], stages(dec, sim, aud, pm))
    L += ["## Failure tests", "",
          f"`tests/test_fb63.py`: {tests.get('passed', '?')} of {tests.get('total', '?')} pass (synthetic data only).", ""]
    L += tbl(["Scenario", "What the system did"], [
        ["Missing historical prices", "no tradable open: waits up to 5 sessions, then cancels; untradable opens are skipped and counted"],
        ["Future financial information included", "values filed on or after the cutoff are dropped; a snapshot with a later price or story is refused by the manifest"],
        ["A later split hidden in the history", "detected from the as-traded price and undone; a ratio that matches no split is refused"],
        ["Invalid security identifier", "the risk gate fails 'instrument eligible'; the identity check fails"],
        ["Risk limit exceeded", "the gate rejects an order risking $6,000; the CIO cannot approve over the veto"],
        ["Portfolio accounting discrepancy", "an untraceable $25 in the ledger fails reconciliation"],
        ["Corporate-action error", "a forgotten 2-for-1 split triggers a false stop, which the audit's replay would contradict; with the split, quantities and dividends reconcile"],
        ["Unrealistic execution", "an order above 1% of volume fills partially; never at the decision day's close; a gap fills at the open, not the stop"],
        ["Missing benchmark", "no matching fill: the benchmark is blocked, not invented"],
        ["Decision process reading today's files", "the file guard refuses the read (separate process)"],
        ["Outcome before a frozen decision", "refused"],
        ["SPAC shell years (the repair)", "excluded and said so; a clean history is unchanged"]])
    L += ["## Weaknesses found", ""]
    L += tbl(["#", "Weakness", "Component", "Severity", "Evidence", "Effect", "Repair", "Repaired now", "Remaining"],
             [[w["rank"], w["weakness"], w["component"], w["severity"], w["evidence"], w["effect"], w["repair"], w["repaired"], w["remaining"]] for w in pm["weaknesses"]])
    c = source_counts()
    L += ["## Measurement", ""]
    L += tbl(["Measure", "Value"], [
        ["Required stages", 20], ["Executed", "19 (valuation blocked)"], ["Independently verified", f"{aud['counts']['PASS'] + aud['counts']['PASS WITH LIMITATIONS']} audit stages passed of {len(aud['stages'])}"],
        ["Failed", "1 (point-in-time financial data: one reporting entity)"], ["Blocked", "1 stage (valuation) and 1 source (news archive)"],
        ["Working agents used", "4 existing: CIO and risk officer (FB46), technical analyst (FB45), opportunity analyst's bar checks (FB41)"],
        ["Working engines used", "6 existing (FB40 universe and SEC extract, FB46 CIO rules, FB46 risk gate, FB46 hash chain, FB45 analysis, FB41 indicators) + 6 FB63 modules"],
        ["Source records accessed", "; ".join(f"{k} {v:,}" for k, v in c.items())],
        ["Data-quality problems detected", "SPAC shell values (3); two real moves flagged as faults; no news before May 2026; no share count; SPY Yahoo vs Alpaca off by more than 0.5% on 5 days in 2020; warehouse dates not first-filed"],
        ["Independent numerical checks", aud["independent_numerical_checks"]], ["Portfolio reconciliation", "PASS (all three ledgers)"],
        ["Historical outcome", f"NO TRADE: {usd(ACCOUNT)} kept; the candidate would have lost {usd(-sp['pnl'])}"],
        ["Benchmark", f"SPY {pct(bp['total_return'])} on the same notional"], ["Lessons recorded", "3 (1 repaired in code, 1 proposed, 1 open hypothesis)"],
        ["Obsidian notes", "this note (new), 2 Wiki notes (new, mirrored to Bot/Wiki), 3 Wiki notes updated with links, checkpoint 63, today's daily note"], ["Broken links in this note", "0 (all 10 resolve in the vault)"],
        ["Remaining critical weaknesses", "the same first-filed problem in FB40's factor data; no news archive"]])
    L += ["## Reproduce", "", "```bash",
          "git checkout claude-3/fb63",
          "python -m tools.fb63 verify          # decision d45e1d92 intact, committed, snapshot unchanged",
          "python -m tools.fb63 decide          # refuses: the decision is frozen and is never re-made",
          "python -m tools.fb63 simulate        # execution, ledgers, benchmark -> data/fb63/results/",
          "python -m tools.fb63 audit           # independent re-derivation -> data/fb63/results/audit.json",
          "python -m unittest tests.test_fb63   # failure scenarios + the reproduction check against expected.json",
          "```", "",
          "From scratch on a new branch: remove `data/fb63/snapshot`, `decision`, `outcome`, `results`, then set `data/fb63/STAGE` to `snapshot` (GitHub "
          "freezes the information set), run `python -m tools.fb63 decide` and commit, then set STAGE to `outcome`. The same pick follows from the hash order; "
          "the news and macro sources may have changed since.", "",
          f"Expected results: `data/fb63/results/expected.json`. Pre-registration: `data/fb63/preregistration.json` (SHA-256 `{sha256_file(PREREG)[:16]}…`, two "
          "amendments, both before the snapshot was read).", "",
          "## Limitations", ""]
    L += [f"- {x}" for x in [
        "One case. A good outcome for a NO TRADE says nothing about whether the rule works ([[A small sample cannot tell skill from luck]]).",
        "No historical news: the news source keeps stories only from May 2026.",
        "Valuation blocked: no share count for this multi-class filer; free cash flow negative.",
        "First-filed history mixed the SPAC shell's FY2020-21 numbers into the company's (audit FAIL; the CIO repaired afterwards).",
        "The quant test used a monthly trend proxy, not the FB45 analysis the CIO used.",
        "The universe uses today's Alpaca symbol mapping; SIC codes are SEC's current ones; monthly macro values are today's vintage.",
        "Amendment 2 of the pre-registration was committed 54 seconds after the selection ran in GitHub (before its result was visible); the decision "
        "modules were committed with the run-2 fix, after the pick but written before it was visible. Neither changed a pre-registered rule.",
        "After the outcome, the SPY benchmark was corrected from whole shares (80% of the notional) to the pre-registered same notional (fractional).",
        "The rules themselves were written in November-December 2026; they did not look at this case, but general hindsight in their design cannot be ruled out."]]
    L += ["", "Related: [[00 - Financial Brain 46.0 Master Command Center]] (the CIO and risk officer), [[00 - Technical Analysis Command Center]] (FB45), "
          "[[02 - Risk Limits]], [[PLAYBOOK]].", ""]
    return "\n".join(L)


def main(out: Path, tests: dict = None) -> int:
    tests = tests or {}
    t = build(tests)
    out.mkdir(parents=True, exist_ok=True)
    (out / NOTE).write_text(t)
    print(f"wrote {out / NOTE} ({len(t.split())} words)")
    return 0
