"""
report.py - run the one-year simulation, turn its mistakes and wins into PROPOSED lessons, write the vault note.

Lessons are derived from the numbers by fixed rules below (not chosen after looking), recorded in the hash-chained
state/yearsim/lessons.jsonl (bot.learn.core.Log) at status DISCOVERED (an observation) or HYPOTHESIS PROPOSED (a change
worth testing FORWARD). None is approved; none changes a rule. Owner's rule for this data: replay and learn, no new rules.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from bot import backtest as bt
from bot import config as cfgmod
from bot import data
from bot import strategies as st
from bot.data import ROOT
from bot.learn import core as LC

from . import daytrade as DT
from . import sim

OUT_DIR = ROOT / "state" / "yearsim"
OUT = OUT_DIR / "result.json"
LESSONS = OUT_DIR / "lessons.jsonl"
NOTE = ROOT / "23 - One-Year Learning Simulation.md"
SOURCE = "tools/yearsim (one-year learning simulation)"
RULE = ("Owner's rule for Dec 2025 - Dec 2026 data (Oliver, 9 Dec 2026): replay and learn, no new rules. "
        "Nothing here may be tuned or selected on this year; a fix must pass forward shadow data first.")


def pct(x, d=1):
    return "n/a" if x is None else f"{x * 100:+.{d}f}%"


def monthly_signals(s, core, r, start=sim.START):
    """Every month-end signal in the window, whether the no-trade band let it trade, and what following it fully would
    have earned until the next signal versus what the account actually held (descriptive: the band is not re-tuned)."""
    me = st.MonthEnds(s)
    traded = {d for d, _ in r.weights_log}
    held = {"CASH": 1.0}
    log = r.weights_log
    out = []
    ends = [i for i in me.me if s.dates[i] >= start]
    for k, i in enumerate(ends):
        d_exec = s.dates[i + 1] if i + 1 < len(s.dates) else None
        prior = [w for dd, w in log if d_exec and dd <= d_exec]
        held = prior[-1] if prior else held
        j = ends[k + 1] if k + 1 < len(ends) else len(s.dates) - 1
        tgt = core.target(s, me, i)
        a0 = i + 1 if i + 1 < len(s.dates) else i
        out.append({"signal_date": s.dates[i], "traded": d_exec in traded,
                    "target": {a: round(x, 3) for a, x in sorted(tgt.items(), key=lambda kv: -kv[1]) if x > 0.005},
                    "held": {a: round(x, 3) for a, x in sorted(held.items(), key=lambda kv: -kv[1]) if x > 0.005},
                    "ret_target": round(sim.drift_return(s, tgt, a0, j), 5) if j > a0 else None,
                    "ret_held": round(sim.drift_return(s, held, a0, j), 5) if j > a0 else None})
    return out


def derive_lessons(doc: dict) -> list:
    """Fixed rules from numbers to proposed lessons. Each lesson states its evidence and what it does NOT license."""
    c, spy, L = doc["core"], doc["spy"], []
    ex = c["total_return"] - spy["total_return"]
    L.append(dict(lid="LY-01", kind="win" if ex > 0 else "mistake", status="DISCOVERED", category="non-error",
                  subcategory="insufficient evidence", scope="strategy", bot="long-term", strategy="core@v1",
                  title=f"core@v1 beat SPY by {ex * 100:+.1f} points over the year, but one year cannot tell skill from luck",
                  evidence=f"core {pct(c['total_return'])} vs SPY {pct(spy['total_return'])} after 10 bp costs "
                           f"({doc['window'][0]} to {doc['window'][1]}); block-bootstrap p = {doc['p_core_beats_spy']:.2f} "
                           f"(one-sided, 21-day blocks); beta {c['beta']:.2f}; still {pct(doc['core_double_costs']['total_return'])} at double costs",
                  meaning="Not evidence of an edge (p well above 0.05; the rules were already replayed on most of this year in note 08). "
                          "Keep the paper trial running; judge it on the forward quarter, not on this replay."))
    if c.get("first_8pct_dd"):
        L.append(dict(lid="LY-02", kind="mistake", status="HYPOTHESIS PROPOSED", category="risk",
                      subcategory="poor downside scenario", scope="strategy", bot="long-term", strategy="core@v1",
                      title=f"core@v1 fell {abs(c['max_dd']) * 100:.1f}% from its peak (low {c['max_dd_date']}), past the 8% level of the day trader's kill switch",
                      evidence=f"first 8% drawdown {c['first_8pct_dd']}; long-term halt is {sim.HALT_LONG_TERM:.0%} so nothing stopped it; "
                               f"SPY's own worst fall in the window {pct(spy['max_dd'])}",
                      meaning="The 8% limit does not cover the long-term account today. Whether it should is the owner's open question "
                              "('scope of 8% limit for long-only research'). Proposed test, FORWARD only: log the days a long-term 8% "
                              "trip would have fired and what it would have cost or saved."))
    bad = [m for m in doc["months"] if m["core"] - m["spy"] <= -0.03]
    if bad:
        L.append(dict(lid="LY-03", kind="mistake", status="DISCOVERED", category="strategy", subcategory="regime mismatch",
                      scope="regime", bot="long-term", strategy="core@v1",
                      title="Monthly momentum lagged sharp stock rebounds: it holds last quarter's winners while SPY snaps back",
                      evidence="; ".join(f"{m['month']} core {pct(m['core'])} vs SPY {pct(m['spy'])}" for m in bad),
                      meaning="Expected behaviour of 3/6/12-month momentum (it reacts with a lag of weeks). Not a reason to shorten "
                              "lookbacks: that would be tuning on this year. Watch the same pattern in forward data."))
    att = doc["attribution"]
    top = [a for a in att if a != "CASH"][:2]
    share = sum(att[a] for a in top) / c["total_return"] if c["total_return"] else 0
    L.append(dict(lid="LY-04", kind="win", status="DISCOVERED", category="non-error", subcategory="valid thesis, unfavourable outcome"
                  if c["total_return"] <= 0 else "ordinary randomness", scope="asset", bot="long-term", strategy="core@v1",
                  title=f"The year's gain came mostly from {top[0]} and {top[1]} ({share:.0%} of it), not from US stocks",
                  evidence="contribution to return: " + ", ".join(f"{a} {pct(v)}" for a, v in att.items()),
                  meaning="Diversifying into real assets did what it is meant to do this year. Two assets carrying most of the "
                          "result means the year is one draw; it says little about next year."))
    band = doc.get("band_effect")
    if band:
        L.append(dict(lid="LY-05", kind="win" if band["with_band"] > band["without_band"] else "mistake", status="DISCOVERED",
                      category="execution", subcategory="unfavourable execution assumption", scope="strategy", bot="long-term",
                      strategy="core@v1",
                      title=f"The 10% no-trade band skipped {band['signals'] - band['trades_with_band']} of {band['signals']} monthly "
                            f"signals and the account ended {(band['with_band'] - band['without_band']) * 100:+.1f} points vs trading every signal",
                      evidence=f"with band {pct(band['with_band'])} ({band['trades_with_band']} trades), without {pct(band['without_band'])} "
                               f"({band['trades_without_band']} trades)",
                      meaning="Descriptive only. The band was set before this year; do NOT change it on this result."))
    worst = min(doc["decisions"], key=lambda d: d["excess_vs_spy"]) if doc["decisions"] else None
    best = max(doc["decisions"], key=lambda d: d["trade_value"]) if doc["decisions"] else None
    if best:
        L.append(dict(lid="LY-06", kind="win", status="DISCOVERED", category="non-error", subcategory="ordinary randomness",
                      scope="strategy", bot="long-term", strategy="core@v1",
                      title=f"Best call: the {best['date']} switch into {', '.join(best['picks'])} added {pct(best['trade_value'])} "
                            f"over keeping the old mix until {best['until']}",
                      evidence=f"scores at {best['signal_date']}: {best['scores']}; realised: {best['realized']}",
                      meaning="The rule worked as designed (it followed 3-12 month leaders). One good switch is not a pattern."))
    if worst and worst["excess_vs_spy"] < 0:
        L.append(dict(lid="LY-07", kind="mistake", status="DISCOVERED", category="strategy", subcategory="regime mismatch",
                      scope="strategy", bot="long-term", strategy="core@v1",
                      title=f"Worst call vs SPY: the {worst['date']} mix ({', '.join(worst['picks'])}) trailed SPY by "
                            f"{abs(worst['excess_vs_spy']) * 100:.1f} points until {worst['until']}",
                      evidence=f"model {pct(worst['ret_model'])} vs SPY {pct(worst['ret_spy'])}; best asset then {worst['best_asset']}; "
                               f"picks in the realised top 3: {worst['picks_in_realized_top3'] or 'none'}",
                      meaning="Momentum picks what led the last months; a turn in leadership costs one to two months. Ordinary for this rule."))
    comp = doc.get("comparison", {})
    if comp:
        L.append(dict(lid="LY-08", kind="warning", status="DISCOVERED", category="process", subcategory="parameter change after a loss without evidence", scope="general", bot="long-term",
                      strategy="core@v1",
                      title="Do not pick a strategy because it won this replay year",
                      evidence="other strategies in the code, same costs: " + ", ".join(
                          f"{n} {pct(v['total_return'])}" for n, v in comp.items() if "total_return" in v),
                      meaning="Choosing the year's winner would be selection on this data, which the owner ruled out. "
                              "Any switch goes through PLAYBOOK section 13 with forward evidence."))
    dt = doc.get("daytrade")
    if dt:
        L.append(dict(lid="LY-09", kind="win" if dt["return"] > 0 else "mistake", status="DISCOVERED", category="strategy",
                      subcategory="signal not validated", scope="strategy", bot="day-trader", strategy="orb (daytrade_month rules)",
                      title=f"The ORB rules would have made {pct(dt['return'])} on the day-trading account over the year "
                            f"({dt['trades']} trades, max drawdown {pct(dt['max_dd'])})",
                      evidence=f"win rate {pct(dt['win_rate'], 0) if dt['win_rate'] is not None else 'n/a'}, expectancy "
                               f"{dt['expectancy_r']:+.3f} R, profit factor {dt['profit_factor'] or 0:.2f}; by symbol {dt['by_symbol']}",
                      meaning="The day trader itself held cash (policy since 4 Dec 2026). This scores what its rule family would have "
                              "done; it does not reopen the FB40 verdict."))
    else:
        L.append(dict(lid="LY-09", kind="mistake", status="DISCOVERED", category="process", subcategory="operations",
                      scope="general", bot="day-trader", strategy="orb (daytrade_month rules)",
                      title="The day trader's ORB year could not be replayed yet: its market-data keys were empty in the work branch's runs",
                      evidence="9 Dec 2026: 'Day trader month simulation' and 'One-year simulation' runs on the work branch got an empty "
                               "APCA_DT_KEY_ID (MissingKeys); the same secret is present in main's runs (Technical analysis, 8 Dec)",
                      meaning="Run Actions -> One-year simulation from main after merge. Under today's policy (cash since 4 Dec 2026) "
                              "the current day-trader model makes zero trades, so the open question is only what its ORB rules would have done."))
    for x in L:
        x["window"] = doc["window"]
        x["rule"] = RULE
    return L


def record_lessons(lessons: list, path: Path = LESSONS) -> list:
    log = LC.Log(path)
    out = []
    for x in lessons:
        f = dict(x)
        lid = f.pop("lid")
        import hashlib
        key = f"{lid}@{x['window'][1]}-{hashlib.sha256(x['title'].encode()).hexdigest()[:8]}"   # same finding twice = one record
        rec = LC.add_lesson(log, key, source=SOURCE, **f)
        out.append(rec)
    return out


def verify(path: Path = LESSONS):
    ok, probs = LC.Log(path).verify()
    return ok, f"lessons log {path.name}: " + ("chain OK" if ok else "CHAIN BROKEN: " + "; ".join(probs))


def run_all(write: bool = True) -> dict:
    cfg = cfgmod.load()
    s = data.build_series()
    doc = sim.run(cfg, s)
    core = st.Core(vol_cap=cfg["vol_cap"], max_weight=cfg["max_single_asset"])
    r_band = sim.run_strategy(s, core, cfg["cost_bps"], cfg["no_trade_band"])
    r_free = sim.run_strategy(s, core, cfg["cost_bps"], 0.0)
    sig = monthly_signals(s, core, r_band)
    doc["monthly_signals"] = sig
    _, e_b = sim.rebase(r_band, sim.START)
    _, e_f = sim.rebase(r_free, sim.START)
    doc["band_effect"] = {"with_band": e_b[-1] - 1, "without_band": e_f[-1] - 1, "signals": len(sig),
                          "trades_with_band": sum(1 for x in sig if x["traded"]),
                          "trades_without_band": len([d for d, _ in r_free.weights_log if d > sim.START])}
    dts = DT.load()
    doc["daytrade"] = DT.summary(dts) if dts else None
    doc["day_trader_policy"] = "CASH / NO-TRADE since 2026-12-04 (state/strategy_config.json): zero trades under the current model"
    doc["lessons"] = derive_lessons(doc)
    doc["rule"] = RULE
    doc["generated"] = date.today().isoformat()
    if write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(doc, indent=1, default=str))
        record_lessons(doc["lessons"])
        NOTE.write_text(note(doc))
    return doc


def load():
    try:
        return json.loads(OUT.read_text())
    except (OSError, ValueError):
        return None


def headline(doc: dict) -> str:
    c, s = doc["core"], doc["spy"]
    return (f"One-year replay {doc['window'][0]} to {doc['window'][1]}: core@v1 {pct(c['total_return'])} (max drawdown "
            f"{pct(c['max_dd'])}) vs SPY {pct(s['total_return'])} ({pct(s['max_dd'])}); p={doc['p_core_beats_spy']:.2f}; "
            f"look-ahead check {'passed' if doc['pit_check']['ok'] else 'FAILED'}; {len(doc['lessons'])} proposed lessons")


def note(doc: dict) -> str:
    c, s, c2 = doc["core"], doc["spy"], doc["core_double_costs"]
    w0, w1 = doc["window"]
    L = ["---", "categories:", '  - "[[Research]]"', "type: simulation", f"updated: {doc['generated']}",
         "generated: tools/yearsim", "tags:", "  - simulation", "  - learning", "  - trading-bot", "---", "",
         "# 23 - One-Year Learning Simulation", "",
         "> [!note] A replay, not trading",
         f"> The current paper model and its agents replayed day by day from {w0} to {w1} on real closing prices, costs "
         "included. No orders, no broker calls, no change to any strategy, limit or kill switch. Generated by "
         "`python -m tools.yearsim run`; do not edit by hand.", "",
         "> [!warning] The owner's rule for this year of data",
         f"> {RULE}", "",
         "## Result", "",
         "| | core@v1 (long-term bot) | SPY | core@v1 at double costs |", "|---|---|---|---|",
         f"| Return | **{pct(c['total_return'])}** | {pct(s['total_return'])} | {pct(c2['total_return'])} |",
         f"| Worst fall from peak | {pct(c['max_dd'])} ({c['max_dd_date']}) | {pct(s['max_dd'])} ({s['max_dd_date']}) | {pct(c2['max_dd'])} |",
         f"| Volatility (yearly) | {c['vol'] * 100:.1f}% | {s['vol'] * 100:.1f}% | |",
         f"| Sharpe (vs T-bills) | {c['sharpe']:.2f} | {s['sharpe']:.2f} | {c2['sharpe']:.2f} |",
         f"| Beta to SPY | {c['beta']:.2f} | 1.00 | |",
         f"| Days losing 2% or more | {c['days_loss_over_2pct']} | {s['days_loss_over_2pct']} | |",
         f"| First 8% fall from peak | {c['first_8pct_dd'] or 'never'} | {s['first_8pct_dd'] or 'never'} | |", "",
         f"T-bills (cash) earned {pct(doc['cash']['total_return'])}. The chance that core's lead over SPY is luck: "
         f"p = {doc['p_core_beats_spy']:.2f} (block bootstrap of daily excess returns, one-sided). **Not significant.**", "",
         f"Look-ahead check: every signal was rebuilt from prices cut at its own date; {doc['pit_check']['checked']} checked, "
         f"{len(doc['pit_check']['mismatches'])} mismatches.", "",
         "## Month by month", "", "| Month | core@v1 | SPY | Difference |", "|---|---|---|---|"]
    for m in doc["months"]:
        L.append(f"| {m['month']} | {pct(m['core'])} | {pct(m['spy'])} | {pct(m['core'] - m['spy'])} |")
    L += ["", "## Every decision the long-term bot made", "",
          "A decision is a rebalance that traded. *Trade value* = what the new mix earned until the next trade, after costs, "
          "minus what keeping the old mix would have earned.", "",
          "| Date | New mix | Until | Model | SPY | Trade value | Best asset then | Regime |", "|---|---|---|---|---|---|---|---|"]
    for d in doc["decisions"]:
        mix = ", ".join(f"{a} {x:.0%}" for a, x in d["weights"].items())
        L.append(f"| {d['date']} | {mix} | {d['until']} | {pct(d['ret_model'])} | {pct(d['ret_spy'])} | "
                 f"{pct(d['trade_value'])} | {d['best_asset']} | {doc['regimes'].get(d['date'], '')} |")
    b = doc["band_effect"]
    L += ["", f"The 10% no-trade band let {b['trades_with_band']} of {b['signals']} month-end signals trade. Trading every "
          f"signal would have ended at {pct(b['without_band'])} instead of {pct(b['with_band'])} (descriptive; the band is not re-tuned).", "",
          "## Where the return came from", "", "| Asset | Contribution |", "|---|---|"]
    for a, v in doc["attribution"].items():
        L.append(f"| {a} | {pct(v)} |")
    L += ["", "## The other strategies in the code (same costs, descriptive only)", "", "| Strategy | Return | Worst fall |", "|---|---|---|"]
    for n, v in doc["comparison"].items():
        if "total_return" in v:
            L.append(f"| {n} | {pct(v['total_return'])} | {pct(v['max_dd'])} |")
    L += ["", "Oliver's QuantConnect momentum test (2017 onwards, top 50 of 500 stocks by momentum, SPY 200-day filter; not in "
          "this repo) made 17.3% a year with a 35% drawdown and beta 1.18, and its edge over SPY was not significant (p = 0.26). "
          "It is a different universe and period, so it is context, not a benchmark for this table.", "",
          "## Day trader", "", f"Current model: {doc['day_trader_policy']}.", ""]
    dt = doc.get("daytrade")
    if dt:
        L += [f"What its ORB rules would have done ({dt['window'][0]} to {dt['window'][1]}, {dt['source']}): "
              f"{pct(dt['return'])}, {dt['trades']} trades, max drawdown {pct(dt['max_dd'])}, expectancy "
              f"{dt['expectancy_r']:+.3f} R, profit factor {dt['profit_factor'] or 0:.2f}.", ""]
    else:
        L += ["> [!todo] Not replayed yet",
              "> The 5-minute bars need the day trader's market-data keys, which were empty in this branch's runs (main's runs have them). After this "
              "branch is merged: Actions -> One-year simulation -> Run, then `python -m tools.yearsim run`.", ""]
    L += ["## Mistakes and wins: proposed lessons", "",
          "Recorded in `state/yearsim/lessons.jsonl` (hash-chained). **None is approved**; only Oliver approves a lesson, "
          "and none changes a rule.", ""]
    for x in doc["lessons"]:
        icon = {"win": "success", "mistake": "failure", "warning": "warning"}.get(x["kind"], "note")
        L += [f"> [!{icon}] {x['lid']} ({x['kind']}, {x['status']}): {x['title']}",
              f"> **Evidence:** {x['evidence']}", f"> **What it means:** {x['meaning']}", ""]
    L += ["## Related", "", "- [[08 - Last 12 Months Replay]]", "- [[02 - Risk Limits]]", "- [[21 - Best Strategies]]", ""]
    return "\n".join(L)
