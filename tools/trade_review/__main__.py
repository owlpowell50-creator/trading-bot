"""Command line and Obsidian dashboard for the trade review agent (Financial Brain 44.0)."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from . import core as C


def money(x):
    return "—" if x is None else (f"−${abs(x):,.2f}" if x < 0 else f"${x:,.2f}")


def pc(x, d=0):
    return "—" if x is None else f"{x:.{d}%}"


def tbl(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"] + \
        ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def trades_for(bot: str) -> List[C.Trade]:
    return C.day_trades() if bot == "day-trader" else C.long_term_trades()


def effectiveness(trades: List[C.Trade]) -> List[dict]:
    """Each rule's metric before and after the date it took effect, from completed trades only."""
    def split(d):
        return ([t for t in trades if t.entry_ny.strftime("%Y-%m-%d") < d], [t for t in trades if t.entry_ny.strftime("%Y-%m-%d") >= d])
    out = []
    b, a = split("2026-12-04")
    out.append({"rule": "R44-1", "metric": "overnight carries / trades", "before": f"{sum(t.overnight for t in b)} / {len(b)}",
                "after": f"{sum(t.overnight for t in a)} / {len(a)}", "since": "2026-12-04"})
    b, a = split("2026-12-07")
    unval = lambda ts: sum(1 for t in ts if (t.expected_avg_r is not None and t.expected_avg_r <= 0) or
                           (t.expected_source and "no validated expectation" in t.expected_source))
    out.append({"rule": "R44-2", "metric": "orders from versions without a validated positive expectation / trades",
                "before": f"{unval(b)} / {len(b)}", "after": f"{unval(a)} / {len(a)}" if a else "no trades yet (no-trade policy)",
                "since": "2026-12-07"})
    cd = C.correlated_days(trades)
    worst = lambda cs: min((c["combined_pnl"] for c in cs), default=None)
    over = lambda cs: sum(1 for c in cs if c["combined_risk"] > 1.5 * C.PER_TRADE_RISK + 1)
    bc, ac = [c for c in cd if not c["rule_in_force"]], [c for c in cd if c["rule_in_force"]]
    out.append({"rule": "R44-3", "metric": "paired days above 1.5R combined risk; worst paired day",
                "before": f"{over(bc)} of {len(bc)}; {money(worst(bc))}", "after": f"{over(ac)} of {len(ac)}; {money(worst(ac))}",
                "since": "2026-11-24 (half-size rule)"})
    return out


def build(n: int = 20) -> (str, dict):
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    alltr = C.day_trades()
    T = C.last_n(alltr, n)
    LT = C.long_term_trades()
    perf, perf_all = C.performance(T), C.performance(alltr)
    ms = C.mistakes(T)
    beh = C.behaviour(T)
    mi = C.missed()
    rl = C.rules(T, ms)
    mem = C.update_memory(ms, alltr, today)
    eff = effectiveness(alltr)
    L = ["---", "categories:", '  - "[[Research]]"', "tags:", "  - trade-review", "  - financial-brain-44",
         f"updated: {now:%Y-%m-%d %H:%M} UTC", "source: tools/trade_review (repo)", "---",
         "# Trade Performance and Mistake Analysis", "",
         "> [!important] Paper accounts only, research only",
         "> Built from the bots' own records: broker fills from the Alpaca paper accounts, the trade ledger and the learning journal. "
         "No personal brokerage account is used. Nothing here places orders or changes a bot's rules; the three rules below are "
         "proposals for you to approve.", "",
         f"**Trades on record:** {len(alltr)} completed day-trading round trips ({alltr[0].entry_ny:%d %b} to {alltr[-1].exit_ny:%d %b %Y}); "
         f"{len(LT)} completed long-term round trips. This review covers the **last {len(T)} day trades**; the long-term bot is reviewed "
         "separately below (accounts are not mixed). No manually entered trades are on record.", "",
         "## Realized performance (last %d day trades)" % len(T), ""]
    L += tbl(["Measure", "Value"], [
        ["Net P&L (broker fills)", f"**{money(perf['net'])}**"], ["Fees", f"{money(perf['fees'])} (Alpaca paper charges no commission; regulatory fees are not simulated)"],
        ["Win rate", pc(perf["win_rate"])], ["Average win / loss", f"{money(perf['avg_win'])} / {money(perf['avg_loss'])}"],
        ["Average R / win R / loss R", f"{perf['avg_r']:+.2f}R / {perf['avg_win_r']:+.2f}R / {perf['avg_loss_r']:+.2f}R"],
        ["Profit factor", f"{perf['profit_factor']:.2f}"], ["Largest loss / win", f"{money(perf['largest_loss'])} / {money(perf['largest_win'])}"],
        ["Average holding", f"{perf['avg_holding_minutes']:.0f} minutes (overnight carries included)"],
        ["Worst run of the trade sequence", money(perf["max_drawdown_trade_sequence"])],
        ["All 21 trades", f"{money(perf_all['net'])}; the account went from $100,000 to $98,281.36 (another −$17.77 is not from any fill)"],
        ["Sample warning", perf["caveat"] + "; no Sharpe ratio is reported"]])
    L += tbl(["Strategy version", "Trades", "Net", "Average R"], [[k, v["n"], money(v["net"]), f"{v['avg_r']:+.2f}R"] for k, v in perf_all["by_strategy"].items()])
    L += tbl(["Market condition at entry (stored regime)", "Trades", "Net", "Average R"],
             [[k, v["n"], money(v["net"]), f"{v['avg_r']:+.2f}R" if v["avg_r"] is not None else "—"] for k, v in perf["by_regime"].items()])
    L += ["## The trades", "", "Decision quality is judged separately from the outcome (grid from the learning journal's reviews).", ""]
    rows = []
    for t in T:
        q = C.quality(t, T)
        rows.append([t.id, t.version or t.strategy, t.side, f"{t.qty:g}", f"{t.entry:.2f} → {t.exit:.2f}",
                     f"{t.entry_ny:%d %b %H:%M} → {t.exit_ny:%d %b %H:%M}", money(t.pnl), f"{t.r:+.2f}R" if t.r is not None else "—",
                     money(t.risk) if t.risk else "—", q["entry"], q["exit"], q["execution"], q["decision_vs_outcome"]])
    L += tbl(["Trade", "Version", "Side", "Qty", "Entry → exit", "Time (New York)", "P&L", "R", "Planned risk", "Entry", "Exit", "Execution", "Decision / outcome"], rows)
    L += ["Times are New York. Planned stops and targets were stored from 30 Nov; earlier trades have risk in dollars only.", "",
          "## Recurring mistakes (evidence required)", ""]
    for m in ms:
        mm = mem["mistakes"][m["key"]]
        L += [f"### {mm['id']} · {m['category']}", "",
              f"- **Frequency:** {m['frequency']}. **Measured impact:** {money(m['impact_usd'])} ({m['impact_note']}). **Confidence:** {m['confidence']}.",
              f"- **Evidence:** {m['evidence']}.", f"- **Process weakness:** {m['process_weakness']}.", f"- **Status:** {m['status']}.",
              f"- **Trades:** " + ", ".join(m["trades"]), ""]
    rc = C.regime_check(T)
    if rc and not rc["supported"]:
        L += [f"**Checked and not supported:** trading against the stored market trend. The {rc['against_n']} trades against it lost "
              f"{money(rc['raw_against_net'])} in total, but once the overnight carries are capped at their planned −1R they averaged "
              f"{rc['against_avg_r_capped']:+.2f}R against {rc['with_avg_r_capped']:+.2f}R for the {rc['with_n']} trades with the trend. The "
              "apparent pattern came from the close-out fault, so it is not listed as a mistake.", ""]
    L += ["Not found: entries without a valid signal (the entries rebuilt from price bars all followed their rule; see [[A trade ledger must be "
          "checked against the broker's fills]]), exits before plan, overtrading, stale information.", "",
          "## Possible behavioural patterns", "",
          "Bots act from code, so a pattern that looks like a bias is checked against the recorded reason first.", ""]
    L += tbl(["Pattern", "Observed behaviour", "Possible explanation (recorded)", "Verdict"], [[b["pattern"], b["observed"], b["explanation"] or "—", b["verdict"]] for b in beh])
    L += ["## Missed opportunities (no hindsight)", "",
          f"{mi['candidates']} skill-pack candidates were skipped and recorded at the time ({mi['first']} to {mi['last']}). "
          f"**Valid missed opportunities: {len(mi['valid_missed'])}.** In every case the written rule called for the skip with the information "
          f"available then. Replayed afterwards on the same stop and target, the skipped trades averaged **{mi['skipped_avg_r']:+.2f}R**: "
          f"{mi['outcomes']['target']} reached the target, {mi['outcomes']['stop']} the stop, {mi['outcomes']['neither']} neither. "
          f"Method: {mi['method']}.", ""]
    L += tbl(["Skip reason", "Candidates", "Average R if taken (replayed)"], [[k, v["n"], f"{v['avg_r']:+.2f}R"] for k, v in mi["by_reason"].items()])
    news = [v for k, v in mi["by_reason"].items() if k.startswith("news")]
    if news:
        L += [f"> [!note] Watch, not a finding: the {sum(v['n'] for v in news)} news-day skips would have averaged above zero. That is too few "
              "candidates and judged after the fact, so it is a hypothesis for the ledger, not a missed opportunity.", ""]
    L += ["## Three personalized rules", ""]
    for r in rl:
        L += [f"### {r['id']} · {r['name']} ({r['type']})", "",
              f"1. **Problem:** {r['problem']}.", f"2. **Supporting trades:** {', '.join(r['supporting_trades']) or '—'}.",
              f"3. **Change:** {r['change']}", f"4. **Execution condition:** `{r['condition']}`.", f"5. **Why it should help:** {r['mechanism']}.",
              f"6. **Trade-off:** {r['tradeoff']}.", f"7. **Success metric:** {r['metric']}.", f"8. **Validation:** {r['validation']}", ""]
    L += ["## Rule tracking (future trades)", ""]
    L += tbl(["Rule", "Metric", "Before", "After", "Since"], [[e["rule"], e["metric"], e["before"], e["after"], e["since"]] for e in eff])
    L += ["Accepted or rejected: none yet. R44-1 is already in the code; R44-2 is in force as the 7 Dec policy; R44-3 is provisional. "
          "Only you adopt a rule (PLAYBOOK section 13).", "", "## Mistake memory", ""]
    L += tbl(["ID", "Mistake", "Identified", "Severity", "Trades then", "Since then", "Correction"],
             [[v["id"], v["category"], v["date_identified"], v["severity"], len(v["trades_at_identification"]), len(v["future_occurrences"]),
               v["proposed_correction"]] for v in mem["mistakes"].values()])
    L += ["## Long-term bot", ""]
    lp = C.performance(LT)
    L += tbl(["Trade", "Held", "Qty", "Entry → exit", "P&L", "How"],
             [[t.id, f"{t.entry_ny:%d %b} → {t.exit_ny:%d %b}", f"{t.qty:,.2f}", f"{t.entry:.2f} → {t.exit:.2f}", money(t.pnl), t.how] for t in LT])
    L += [f"{lp['n']} completed round trips, net {money(lp.get('net'))}: both sold at the 1 Dec monthly rebalance as the rule required. Two trades say "
          "nothing about the strategy; the decision records show both followed the rotation rule. From 7 Dec the bot is on the cash policy.", "",
          "## Rule history used to judge the trades", ""]
    L += tbl(["Date", "Change", "Source"], [[h["date"], h["change"], h["commit"]] for h in C.RULE_HISTORY])
    L += ["## Commands", "", "```", "python -m tools.trade_review review --bot day-trader --last 20   # REVIEW LAST 20 TRADES / DAY-TRADING BOT",
          "python -m tools.trade_review review --bot long-term              # REVIEW LONG-TERM INVESTMENT BOT",
          "python -m tools.trade_review mistakes                            # FIND RECURRING MISTAKES",
          "python -m tools.trade_review missed                              # FIND MISSED OPPORTUNITIES",
          "python -m tools.trade_review rules                               # GENERATE THREE IMPROVEMENT RULES",
          "python -m tools.trade_review versions                            # COMPARE STRATEGY VERSIONS",
          "python -m tools.trade_review effectiveness                       # EVALUATE RULE EFFECTIVENESS",
          "python -m tools.trade_review report --out <vault note> --json state/trade_review.json", "```", "",
          "> [!note] Not automatic yet", "> No scheduler runs this after every 20 new trades. With both bots on the no-trade policy there are no new "
          "trades to review; a scheduled run can be added when trading resumes.", "",
          "## Data limitations", "",
          "- 21 day trades over 14 sessions and 2 long-term trades: enough to find process faults, not to judge a strategy's edge.",
          "- Signal bars were not stored before 4 Dec; earlier entries were checked by rebuilding them from Alpaca 5-minute bars afterwards.",
          "- Stop and target levels exist only from 30 Nov, so slippage is measurable on 4 exits.",
          "- Paper fills are Alpaca's simulation, not exchange fills; fees are zero.",
          "- Replays of skipped trades use IEX 5-minute bars after the fact and are reported, never used to call a skip a mistake.", ""]
    js = {"generated": now.isoformat(), "last_n": len(T), "performance": perf, "mistakes": mem["mistakes"], "runs": mem["runs"],
          "rules": rl, "effectiveness": eff, "missed": {k: v for k, v in mi.items() if k != "valid_missed"} | {"valid_missed": len(mi["valid_missed"])},
          "behaviour": beh}
    return "\n".join(L), js


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.trade_review")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("review"); a.add_argument("--bot", default="day-trader", choices=["day-trader", "long-term"]); a.add_argument("--last", type=int, default=20)
    for c in ("mistakes", "missed", "rules", "versions", "effectiveness"):
        sp.add_parser(c)
    a = sp.add_parser("report"); a.add_argument("--out"); a.add_argument("--json"); a.add_argument("--last", type=int, default=20)
    args = ap.parse_args(argv)
    if args.cmd == "review":
        T = C.last_n(trades_for(args.bot), args.last)
        print(f"{len(T)} completed {args.bot} trades" + (f" (fewer than {args.last} exist)" if len(T) < args.last else ""))
        for t in T:
            print(f"{t.id}: {t.side} {t.qty:g} {t.symbol} {t.entry:.2f}->{t.exit:.2f} {money(t.pnl)}" + (f" {t.r:+.2f}R" if t.r is not None else "")
                  + (" OVERNIGHT" if t.overnight else ""))
        print(json.dumps({k: v for k, v in C.performance(T).items() if not k.startswith("by_")}, indent=1, default=str))
    elif args.cmd == "mistakes":
        for m in C.mistakes(C.last_n(C.day_trades())):
            print(f"- {m['category']}: {m['frequency']}, {money(m['impact_usd'])}. {m['evidence']}")
    elif args.cmd == "missed":
        print(json.dumps(C.missed(), indent=1))
    elif args.cmd == "rules":
        T = C.last_n(C.day_trades())
        for r in C.rules(T, C.mistakes(T)):
            print(f"{r['id']} {r['name']} [{r['status']}]: {r['change']}\n   condition: {r['condition']}\n   metric: {r['metric']}")
    elif args.cmd == "versions":
        print(json.dumps(C.performance(C.day_trades())["by_strategy"], indent=1))
    elif args.cmd == "effectiveness":
        print(json.dumps(effectiveness(C.day_trades()), indent=1))
    elif args.cmd == "report":
        md, js = build(args.last)
        if args.out:
            Path(args.out).write_text(md)
            print("wrote", args.out)
        if args.json:
            Path(args.json).write_text(json.dumps(js, indent=1, default=str))
            print("wrote", args.json)
        if not args.out:
            print(md)


if __name__ == "__main__":
    main()
