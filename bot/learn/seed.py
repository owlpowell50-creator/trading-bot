"""
seed.py - the registries' first entries, all from real records (git history, the hypothesis ledger, the bots' trades
and runs, this week's workflow runs). Idempotent: ids are fixed, so running it again adds nothing.

Strategy versions: the four rules the bots have run, with the commits that introduced them. Champions are the
versions the owner marked alive in the hypothesis ledger; nothing here promotes anything.
Lessons: what this week's records taught, each with its evidence, scope and the status the evidence supports.
"""
from __future__ import annotations

from .core import (Log, add_evidence, add_lesson, add_version, fold_lessons, lessons_log, request_transfer, set_status,
                   strategies_log, versions)


def seed_versions(V: Log) -> int:
    have = set(versions(V))
    n = 0
    specs = [
        ("orb", "v0", dict(
            family="day-trader ORB", bot="day-trader", role="retired",
            spec="Opening-range breakout on SPY and QQQ separately: a 5-minute close outside the 09:30-09:45 range, "
                 "stop at the far side, target 1.5x the range, flat by 15:55 New York.",
            params={"symbols": ["SPY", "QQQ"], "range": "09:30-09:45", "pair_confirmation": False, "trend_filter": None,
                    "target_x_range": 1.5, "stop": "far side of the range", "flat_by": "15:55",
                    "risk_usd": "76-236 until 21 Nov 2026, 500 from 22 Nov", "second_same_direction": "half risk from 24 Nov",
                    "no_new_entries_after": "15:00"},
            code_ref="78ae1e1 (16 Nov 2026) to def8a5f (24 Nov 2026), bot/daytrade_live.py",
            dataset="Alpaca SIP 5-minute bars, SPY and QQQ, 2016-2026 (tools/orb_research.py)",
            hypothesis="H-001", validation={"trades": 5352, "avg_r": -0.021, "profit_factor": 0.96, "verdict": "dead"},
            limitations=["single-symbol breakouts were a coin flip after costs"],
            reason="the first live day-trading rule (paper)", live_from="2026-11-16", live_to="2026-11-26")),
        ("orb-pair", "v1", dict(
            family="day-trader ORB", bot="day-trader", role="champion", parent="orb@v0",
            spec="SPY and QQQ must both close a 5-minute bar outside their 09:30-09:45 range the same way, each on that "
                 "side of its 20-day average; stop at the far side, target 3x the range, flat by 15:55; $500 risk, half "
                 "on a second same-direction trade, position up to 2x the account, $5,000 a day, no entries after 15:00.",
            params={"symbols": ["SPY", "QQQ"], "range": "09:30-09:45", "pair_confirmation": True, "trend_filter": "20-day average",
                    "target_x_range": 3.0, "stop": "far side of the range", "flat_by": "15:55", "risk_usd": 500,
                    "second_same_direction": "half risk", "position_cap_x_equity": 2.0, "daily_risk_usd": 5000,
                    "no_new_entries_after": "15:00"},
            code_ref="1ef9def + 98f7b1a (27 Nov 2026), bot/daytrade_live.py",
            dataset="Alpaca SIP 5-minute bars, SPY and QQQ, 2016-01-04 to 2026-12-02 (research-data branch, 3 Dec 2026)",
            hypothesis="H-006", validation={"trades": 2368, "avg_r": 0.083, "deflated_avg_r": 0.027, "variants_tried": 57,
                                            "last_30pct_avg_r": 0.144, "double_cost_avg_r": 0.089,
                                            "walk_forward_sharpe_2017_2026": 0.67},
            limitations=["chosen on the same 2016-2026 history (in-sample)", "first half 2016-2020 flat (+0.002R)"],
            reason="pair confirmation and the trend filter beat single-symbol breakouts in both halves of the history",
            approval={"by": "owner", "ref": "hypothesis ledger H-006 marked alive (2 Dec 2026)"}, live_from="2026-11-30")),
        ("skill-pack", "v1", dict(
            family="day-trader skill pack", bot="day-trader", role="live-trial",
            spec="30 large US stocks, long only: a 5-minute close above the 09:30-09:45 high between 09:50 and 10:45, if "
                 "the news check is clear and the time machine (42 past sessions) does not lean toward the stop; stop at "
                 "mid-range, target 2R, flat by 15:55; $500 risk, position up to 1x, 3 trades a day.",
            params={"universe": "30 large US stocks", "side": "long", "entry_window": "09:50-10:45", "stop": "mid-range",
                    "target_r": 2.0, "max_trades_per_day": 3, "risk_usd": 500, "position_cap_x_equity": 1.0,
                    "filters": ["news check", "time machine (42-session replay)"]},
            code_ref="83e50f6 (18 Nov 2026), bot/skill_trader.py",
            dataset="Alpaca 5-minute bars of the 30 stocks (the time machine replays 42 sessions at run time)",
            hypothesis="H-007", validation={"mechanical_core_trades_2016_2026": 8110, "mechanical_core_avg_r": -0.054,
                                            "filters": "not replayable on history; under prospective test"},
            limitations=["the core without its filters loses on history (H-033)", "the filters have no validated record yet"],
            reason="paper trial of a third-party breakout pipeline", live_from="2026-11-18")),
        ("core", "v1", dict(
            family="long-term rotation", bot="long-term", role="champion",
            spec="Each month-end, rank 7 asset-class ETFs by the average of their 3-, 6- and 12-month returns and hold "
                 "the top three that beat T-bills, inverse-volatility weighted, portfolio volatility capped at 22.34%, at "
                 "most 80% in one ETF, the rest in T-bills; 10% no-trade band; halt at a 25% drawdown.",
            params={"universe": ["VOO", "IEFA", "IEF", "TLT", "VNQ", "GLDM", "PDBC"], "cash": "SGOV", "lookbacks_days": [63, 126, 252],
                    "top_k": 3, "vol_cap": 0.2234, "max_single": 0.8, "no_trade_band": 0.10, "rebalance": "month-end signal",
                    "halt_drawdown": 0.25},
            code_ref="4927196 (12 Nov 2026), bot/strategies.py",
            dataset="daily adjusted closes 1986-2026 (data/history.csv, proxies before the ETFs existed)",
            hypothesis="H-008", validation={"cagr_1987_2026": 0.096, "worst_month_end_fall": -0.176,
                                            "walk_forward_family_sharpe_1999_2026": [0.61, 0.60]},
            limitations=["trailed the S&P 500 fund in 2017-2026 (+7.8% vs +13.9% a year in the ecosystem test)",
                         "paper equity misses fund payouts (see L-003)"],
            reason="the long-term rule of the one-quarter paper trial",
            approval={"by": "owner", "ref": "hypothesis ledger H-008 marked alive (1 Dec 2026)"}, live_from="2026-11-12")),
    ]
    for strat, ver, f in specs:
        if f"{strat}@{ver}" not in have:
            add_version(V, strat, ver, source="bot/learn/seed.py (git history, hypothesis ledger)", **f)
            n += 1
    return n


def seed_lessons(L: Log, J: Log | None = None) -> int:
    have = fold_lessons(L)
    n = 0

    def lesson(lid, **f):
        nonlocal n
        if lid not in have:
            add_lesson(L, lid, source="bot/learn/seed.py", **f)
            n += 1

    carried = ["DT-2026-11-18-orb-SPY-1450", "DT-2026-11-23-orb-SPY-1525", "DT-2026-11-23-orb-QQQ-1525", "DT-2026-11-24-orb-SPY-1450"]
    lesson("L-001", title="An open day trade must be closed, and checked, before 16:00: four were carried overnight",
           kind="operational", category="execution", subcategory="position carried overnight", bots=["day-trader"],
           strategies=["orb", "orb-pair", "skill-pack"], scope="general", transferable=True,
           supporting=carried + ["DT-2026-12-03-orb-pair-QQQ-1500"],
           evidence="4 of 18 day trades (18, 23 and 24 Nov 2026) were not closed at 15:55; two then lost beyond 1R "
                    "(-1.38R and -3.6R, -$1,777 on 24 Nov). On 3 Dec QQQ's bracket legs held its shares at 15:55 and the "
                    "first close job failed; a second trigger closed it at 15:56.",
           confidence="4 of 18 trades before the fixes; a mechanism, not a statistic: each case has a log",
           correction="close is verified against the broker (1142c18, 27 Nov), brackets are GTC so the stop still "
                      "protects a left-over (23399c3), the close cancels bracket legs one by one and waits (15a36bc, 3 Dec), "
                      "and a failed close opens a GitHub Issue",
           validation="pass when 10 sessions in a row with a position open at 15:55 are closed by the first close job",
           status="HYPOTHESIS PROPOSED", regime={}, date_recorded="2026-12-04")
    lesson("L-002", title="A queued scheduled run must read the newest state",
           kind="operational", category="process", subcategory="operations", bots=["day-trader"], strategies=["all"],
           scope="general", transferable=True,
           supporting=[], evidence="3 Dec 2026: a morning trigger queued behind the session checked out the commit from its "
                                   "queue time and missed the 'already ran' marker (run 47138482917). Fix: check out main "
                                   "(ref: main). 4 Dec: the queued trigger exited correctly (run 47358439618).",
           confidence="one failure and one confirmed fix, each with a run log", correction="actions/checkout with ref: main",
           validation="4 Dec 2026 run 47358439618: 'the morning session already ran today'", status="DISCOVERED",
           date_recorded="2026-12-04")
    lesson("L-003", title="Alpaca's paper account omits fund payouts: compare like with like",
           kind="research", category="research", subcategory="incorrect financial data", bots=["long-term"],
           strategies=["core"], scope="asset", transferable=False, symbols=["PDBC", "SGOV", "VNQ"],
           supporting=["CA-PDBC-2026-12-03"],
           evidence="PDBC went ex on 3 Dec 2026 ($4.4871 a share x 1,280.76 = $5,746.87, never credited). The paper equity "
                    "fell 5.7% while the backtest (adjusted prices) includes payouts, so three Brain alerts stayed amber.",
           confidence="exact: the payout is a published corporate action",
           correction="state/distributions.json payout ledger; reports show equity with payouts; risk limits keep the "
                      "broker's figure", validation="4 Dec run recorded the payout and equity with payouts ($97,698)",
           status="DISCOVERED", date_recorded="2026-12-04")
    lesson("L-004", title="A leftover cash weight must add to the cash fund, not replace it",
           kind="research", category="research", subcategory="incorrect calculation", bots=["long-term"], strategies=["core"],
           scope="general", transferable=True, supporting=[],
           evidence="Research desk, 3 Dec 2026: bot/brain.py overwrote the T-bill fund's 42% weight with the 0.9% left over, "
                    "so the rebalance preview read 'cash 1% -> 33%' instead of 42% -> 33%; GLDM was not mapped.",
           confidence="exact (code defect)", correction="add the residual to the cash bucket; map GLDM; unit test",
           validation="tests.test_bot.BrainWeights passes; first live check at the next daily run after the push",
           status="HYPOTHESIS PROPOSED", date_recorded="2026-12-04")
    lesson("L-005", title="The skill pack's mechanical core loses money on history; its filters are unproven",
           kind="strategy", category="strategy", subcategory="signal not validated", bots=["day-trader"],
           strategies=["skill-pack"], scope="strategy", transferable=False, supporting=[],
           evidence="Exact replay 2016-2026 without the news filter and time machine: 8,110 trades at -0.054R after 4 bp "
                    "costs (H-033). Live, the time machine skips most candidates; whether that adds value is now measured "
                    "prospectively (forecast calibration and the outcome of every skipped candidate).",
           confidence="large sample for the core (8,110 trades); none yet for the filters",
           correction="owner's decision: keep the paper trial while the filters are measured, or pause the skill pack",
           validation="needs 100 scored time-machine forecasts before any verdict", status="BACKTESTED",
           date_recorded="2026-12-04")
    lesson("L-006", title="Intraday RSI, stochastic and MACD signals lose after costs",
           kind="strategy", category="strategy", subcategory="signal not validated", bots=["day-trader"], strategies=["all"],
           scope="horizon", transferable=False, negative_knowledge=True, supporting=[],
           evidence="Day-trading ecosystem, walk-forward 2017-2026, seeds 7/11: RSI -0.17/-1.10, stochastic -1.35/-0.54, MACD "
                    "-1.74/-1.86 Sharpe; MACD no better than random entries (-1.76/-1.51). H-032.",
           confidence="46,673 and 46,769 simulated bots; two seeds agree on the sign", correction="do not trade them intraday",
           validation="out of sample 2017-2026 in both seeds", status="BACKTESTED", date_recorded="2026-12-04")
    lesson("L-007", title="Only the ORB pair beat cash out of sample in day trading, and nothing did after tax",
           kind="research", category="strategy", subcategory="inadequate testing", bots=["day-trader"], strategies=["all"],
           scope="strategy", transferable=False, negative_knowledge=True, supporting=[],
           evidence="Walk-forward family ranking 2017-2026: ORB pair Sharpe 0.22/0.07 (seeds 7/11), every other family below "
                    "cash in at least one seed; after 29% short-term tax no family beat cash (21 - Best Strategies).",
           confidence="two seeds; deflated Sharpe below 95% for every family", correction="no new day-trading rule",
           validation="out of sample 2017-2026", status="BACKTESTED", date_recorded="2026-12-04")
    lesson("L-008", title="Day-trading decisions must store their evidence at decision time",
           kind="operational", category="process", subcategory="operations", bots=["day-trader"], strategies=["orb", "orb-pair"],
           scope="general", transferable=True, supporting=[],
           evidence="Before 4 Dec 2026 the ORB decisions stored only the fill (no signal bar, range, trend values or skip "
                    "reasons), so 17 of 17 ORB entries could not be checked against their entry rule in review.",
           confidence="exact (all ORB records)", correction="log every ORB decision, taken or skipped, with its range, trend "
                                                              "values and reason (state/daytrade_live.json orb_log)",
           validation="the first session after the change logs every SPY/QQQ decision", status="HYPOTHESIS PROPOSED",
           date_recorded="2026-12-04")
    # move the walk-forward lessons to their measured stage (the steps are what the record shows)
    for lid in ("L-006", "L-007"):
        if fold_lessons(L)[lid]["status"] == "BACKTESTED":
            set_status(L, lid, "OUT-OF-SAMPLE TESTED", "walk-forward 2017-2026, two seeds (evolution/daytrade.py)")
    st = fold_lessons(L)
    if st["L-002"]["status"] == "DISCOVERED":
        set_status(L, "L-002", "HYPOTHESIS PROPOSED", "fix: check out main in both day-trader jobs (15a36bc follow-up)")
        set_status(L, "L-002", "PAPER VALIDATED", "4 Dec 2026: the queued morning trigger read the newest state and exited (run 47358439618)")
    if st["L-003"]["status"] == "DISCOVERED":
        set_status(L, "L-003", "HYPOTHESIS PROPOSED", "payout ledger and adjusted equity (15a36bc)")
        set_status(L, "L-003", "PAPER VALIDATED", "4 Dec 2026 daily run recorded PDBC's payout: $5,746.87; equity with payouts $97,698")
    # controlled knowledge transfer: never automatic
    request_transfer(L, "L-002", "long-term", "same mechanism (a queued run reading old state) but the daily run's two triggers "
                     "are 3.5 hours apart", None, "candidate: check out main in daily.yml too; not applied until reviewed")
    request_transfer(L, "L-006", "long-term", "different horizon: daily closes held for weeks", True,
                     "not transferred: tested separately in the long-term ecosystem (H-027 MACD, H-028 stochastic, H-029 RSI), "
                     "all below the live rule")
    request_transfer(L, "L-003", "day-trader", "the day trader is flat every night, so it never holds through an ex-date", False,
                     "does not apply")
    request_transfer(L, "L-001", "long-term", "the long-term bot holds overnight by design", False, "does not apply")
    if J is not None:
        for lid, ids in (("L-001", carried),):
            for tid in ids:
                rv = J.get(f"{tid}~REV-RV1")
                if rv:
                    add_evidence(L, lid, tid.replace("DT-", ""), supporting=[tid],
                                 note=f"review: {', '.join(m['kind'] for m in rv['data']['mistakes'])}, {rv['data']['r']:+.2f}R")
    return n


PAYOUT_FIX = "PDBC payout omitted"


def corrections(J: Log) -> int:
    """Known data errors in journal records, corrected by amendment (the original stays). Idempotent."""
    n = 0
    rid = "LT-2026-12-03"
    rec = J.get(rid)
    if rec and rec["data"].get("equity") and not any(a["kind"] == "amendment" and a["data"]["reason"].startswith(PAYOUT_FIX)
                                                     for a in J.by_ref(rid)):
        ca = J.get("CA-PDBC-2026-12-03")
        owed = round(float(ca["data"]["amount"]), 2) if ca and ca["data"].get("amount") is not None else 5746.87
        J.amend(rid, {"equity_with_payouts": round(rec["data"]["equity"] + owed, 2), "payout_omitted": owed},
                f"{PAYOUT_FIX}: PDBC went ex on 3 Dec 2026 and Alpaca's paper account never credits fund payouts; the 3 Dec "
                f"run stored only the broker's equity (see CA-PDBC-2026-12-03 and lesson L-003)", "bot/learn/seed.py",
                by="learning system (data correction)")
        n += 1
    return n


def run(J: Log | None = None) -> dict:
    V, L = strategies_log(), lessons_log()
    out = {"versions_added": seed_versions(V), "lessons_added": seed_lessons(L, J)}
    if J is not None:
        out["corrections"] = corrections(J)
    return out
