"""The weekly lessons note and the index note (Obsidian Flavored Markdown). Generated: never edit by hand."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "Trade Lessons"
INDEX = NOTES / "00 - Trade Lessons.md"
GEN = "tools/tradelearn/note.py (never edit by hand)"


def note_name(week: str) -> str:
    return f"{week} Trade Lessons"


def _n(x, fmt="{:+.2f}"):
    return "–" if x is None else fmt.format(x)


def _usd(x):
    return "–" if x is None else f"${x:,.2f}"


def _metric(g: dict) -> str:
    return "R" if (g.get("summary") or {}).get("metric") == "R" else "return"


def _fmt_mean(v, metric):
    if v is None:
        return "–"
    return f"{v:+.2f}R" if metric == "R" else f"{v:+.2%}"


def _verdict(n, n_rest):
    return "" if (n >= 20 and n_rest >= 20) else " *(no verdict: under 20 trades)*"


def lessons(a: dict) -> List[str]:
    """Plain-English lessons, every number from the analysis."""
    out = []
    for label, g in a["groups"].items():
        s, m = g["summary"], _metric(g)
        name = {"paper": "Paper", "shadow": "Shadow (rule fired, no order)", "counterfactual": "Skipped candidates (replayed)"}[g["class"]]
        out.append(f"**{name}, {g['bot']}**, to {a['to']}: {s['trades']} trades, {s['wins']} wins, {s['losses']} losses, "
                   f"mean {_fmt_mean(s['mean'], m)}" + (f", P&L {_usd(s['total_pnl_usd'])}" if s.get("total_pnl_usd") is not None else "") + ".")
        if g["winners_had"]:
            w = g["winners_had"][0]
            out.append(f"Winners most often had **{w['feature']} = {w['value']}** ({w['share_of_wins']:.0%} of winners, "
                       f"{w['share_of_losses']:.0%} of losers; mean {_fmt_mean(w['mean'], m)} with it, {_fmt_mean(w['mean_rest'], m)} "
                       f"without, {w['n']} vs {w['n_rest']} trades){_verdict(w['n'], w['n_rest'])}.")
        if g["losers_had"]:
            w = g["losers_had"][0]
            out.append(f"Losers most often had **{w['feature']} = {w['value']}** ({w['share_of_losses']:.0%} of losers, "
                       f"{w['share_of_wins']:.0%} of winners; mean {_fmt_mean(w['mean'], m)} with it, {_fmt_mean(w['mean_rest'], m)} "
                       f"without){_verdict(w['n'], w['n_rest'])}.")
        if g["class"] == "counterfactual" and s.get("mean") is not None:
            out.append(f"The skip rule's choices: taken, these skipped candidates would have averaged {_fmt_mean(s['mean'], m)} "
                       + ("each, so skipping them was right on average." if s["mean"] < 0 else "each, so the skips cost money on average."))
        rb = g["rule_breaks"]
        if rb["trades_with_breaks"]:
            kinds = ", ".join(f"{k} {v}" for k, v in rb["by_kind"].items())
            out.append(f"{rb['trades_with_breaks']} of {rb['trades']} trades broke their own rules ({kinds}); they averaged "
                       f"{_fmt_mean(rb['mean_with_breaks'], m)} against {_fmt_mean(rb['mean_without'], m)} for the rest and cost "
                       f"{_usd(rb['cost_of_breaks_usd'])} in total. These are bugs to fix (PLAYBOOK section 4), not rule changes.")
        sl = g["slippage"]
        if sl.get("measured"):
            out.append(f"Slippage: median round trip {sl['median_round_trip_bp']} bp against the {sl['model_round_trip_bp']} bp the "
                       f"research assumes ({sl['above_model']} of {sl['measured']} fills above it, {sl['above_2x_model']} above twice it)"
                       + ("; the cost model is too optimistic for these fills." if sl.get("problem") else "."))
    if not a["candidates"]:
        out.append(f"No finding passed the bar for a proposal ({a['tests_run']} tests; a proposal needs at least 20 trades with and "
                   f"without the feature, a losing group and p < 0.05 after Holm). Nothing is proposed this week.")
    return out


def _table(rows: List[dict], cols: List[tuple]) -> str:
    if not rows:
        return "_none_\n"
    head = "| " + " | ".join(c[0] for c in cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "".join("| " + " | ".join(str(f(r)).replace("|", "/") for _, f in cols) + " |\n" for r in rows)


def weekly(a: dict, props: Dict[str, dict], new: List[dict], rec: dict, gen_at: str) -> str:
    lo, hi = a["from"], a["to"]
    tw = a["this_week"]
    week_rows = [{"g": k, **v} for k, v in tw.items()]
    t = f"""---
categories:
  - "[[Research]]"
type: trade-lessons
week: "{a['week']}"
from: {lo}
to: {hi}
generated: {GEN}
updated: {gen_at}
tags:
  - trade-lessons
  - paper-trading
---

# Trade lessons, {a['week']} ({lo} to {hi})

> [!info] Research only
> What the bots' own trades taught this week. Every number comes from the trade records in `state/tradelearn/trades.jsonl` (built from the learning journal). Findings become **proposals** only; each goes through the experiment memory, the evidence pipeline on forward trades, the overfitting audit and the version gate like any new strategy, then Claude 3's and the Auditor's review and the owner. Nothing here changes what a bot does.

> [!warning] Owner's rule for this data
> Trades from Dec 2025 on: replay and learn, no new rules. A proposal is tested only on trades entered **after** it was written.

## This week

{_table(week_rows, [("records", lambda r: r["g"]), ("trades", lambda r: r["trades"]), ("wins", lambda r: r["wins"]), ("losses", lambda r: r["losses"]), ("mean", lambda r: _fmt_mean(r["mean"], r["metric"])), ("P&L", lambda r: _usd(r["total_pnl_usd"]))])}
{"Both paper bots have been on the cash / no-trade policy since 7 Dec 2026, so new paper fills are rare; shadow entries are the rule firing without an order." if not any(k.startswith("paper day") for k in tw) else ""}

Records written this run: {rec.get('added', 0)} new, {rec.get('amended', 0)} amended, {rec.get('total', 0)} in total.

## Lessons

""" + "".join(f"- {x}\n" for x in lessons(a))
    for label, g in a["groups"].items():
        m = _metric(g)
        t += f"\n## {label} (to date)\n\n"
        t += "**What winners had in common** (feature values over-represented among winners)\n\n"
        t += _table(g["winners_had"], [("feature", lambda r: r["feature"]), ("value", lambda r: r["value"]), ("share of winners", lambda r: f"{r['share_of_wins']:.0%}"), ("share of losers", lambda r: f"{r['share_of_losses']:.0%}"), ("mean with", lambda r: _fmt_mean(r["mean"], m)), ("mean without", lambda r: _fmt_mean(r["mean_rest"], m)), ("trades", lambda r: f"{r['n']} / {r['n_rest']}")])
        t += "\n**What losers had in common**\n\n"
        t += _table(g["losers_had"], [("feature", lambda r: r["feature"]), ("value", lambda r: r["value"]), ("share of losers", lambda r: f"{r['share_of_losses']:.0%}"), ("share of winners", lambda r: f"{r['share_of_wins']:.0%}"), ("mean with", lambda r: _fmt_mean(r["mean"], m)), ("mean without", lambda r: _fmt_mean(r["mean_rest"], m)), ("trades", lambda r: f"{r['n']} / {r['n_rest']}")])
        rb = g["rule_breaks"]
        t += f"\n**Rule breaks**: {rb['trades_with_breaks']} of {rb['trades']} trades\n\n"
        t += _table(rb["list"], [("trade", lambda r: r["trade"]), ("what broke", lambda r: "; ".join(r["breaks"])), ("result", lambda r: _fmt_mean(r["result"], m))])
        sl = g["slippage"]
        t += "\n**Slippage**: " + (f"{sl['measured']} measured fills, median round trip {sl['median_round_trip_bp']} bp vs model {sl['model_round_trip_bp']} bp, mean cost {_n(sl.get('mean_cost_r'))}R a trade\n\n" + _table(sl["worst"], [("worst fills", lambda r: r["trade"]), ("round trip bp", lambda r: r["round_trip_bp"]), ("cost R", lambda r: r["cost_r"])]) if sl.get("measured") else sl["note"] + "\n")
        t += "\n**Regime at entry**\n\n"
        t += _table(g["regimes"], [("regime", lambda r: r["part"]), ("value", lambda r: r["value"]), ("trades", lambda r: r["n"]), ("mean", lambda r: _fmt_mean(r["mean"], m)), ("win rate", lambda r: f"{r['win_rate']:.0%}"), ("verdict", lambda r: r["verdict"])])
        oe = [r for r in g["after_entry"] if r["n"]]
        t += "\n**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)\n\n"
        t += _table(oe, [("feature", lambda r: r["feature"]), ("value", lambda r: r["value"]), ("trades", lambda r: r["n"]), ("mean", lambda r: _fmt_mean(r["mean"], m)), ("win rate", lambda r: f"{r['win_rate']:.0%}" if r["win_rate"] is not None else "–")])
    t += f"\n## Tests\n\n{a['tests_run']} entry-time tests (permutation, {a['rules']['PERMUTATIONS']} draws, Holm across all of them). Candidates for a proposal: {len(a['candidates'])}.\n\n"
    t += "**Watch list** (p < 0.10 before correction, losing group: too weak to act on, shown so nobody acts on it by eye)\n\n"
    t += _table(a["watch"][:10], [("test", lambda r: r["test"]), ("trades", lambda r: f"{r['n']} / {r['n_rest']}"), ("mean with", lambda r: _n(r["mean"])), ("mean without", lambda r: _n(r["mean_rest"])), ("p", lambda r: r["p"]), ("p after Holm", lambda r: r["p_holm"]), ("verdict", lambda r: r["verdict"])])
    t += "\n## Proposals\n\n"
    t += (f"New this week: {', '.join(p['id'] for p in new)}.\n\n" if new else "New this week: none.\n\n")
    t += _table(list(props.values()), [("id", lambda r: r["id"]), ("proposed rule", lambda r: r["rule_text"]), ("status", lambda r: r["status"])] + [(s, (lambda s: lambda r: r["stages"][s]["state"])(s)) for s in ("memory", "evidence", "overfit", "gate")])
    t += "\n## What the records could not tell\n\n"
    t += "".join(f"- {k}: {v} trades\n" for k, v in sorted(a.get("missing", {}).items(), key=lambda x: -x[1])) or "- nothing missing\n"
    t += "\nSee also: [[00 - Trade Lessons]] · [[00 - Research Loop]] · [[27 - Trade Autopsy]] · [[A small sample cannot tell skill from luck]] · [[A failure pattern counts only if it is rarer among the winners]]\n"
    return t


def index(weeks: List[str], props: Dict[str, dict], gen_at: str) -> str:
    open_ = [p for p in props.values() if p["status"].startswith("OPEN")]
    t = f"""---
categories:
  - "[[Research]]"
type: trade-lessons
generated: {GEN}
updated: {gen_at}
tags:
  - trade-lessons
---

# Trade Lessons

> [!info] How the bots learn from their own paper trades (owner request, 14 Dec 2026)
> Every paper trade is recorded in full (signal, reason, entry, exit, size, slippage, the regime at entry, the outcome, rule checks) by `python -m tools.tradelearn record`. Every Saturday a GitHub job (Actions -> *Trade lessons*) analyses wins and losses and writes one note here. Findings become proposals that go through the experiment memory, the evidence pipeline on forward trades only, the overfitting audit and the version gate. Proposals appear on the research loop dashboard. Nothing here changes what a bot does: only the owner approves a rule change, after Claude 3's and the Auditor's review (PLAYBOOK section 36).

## Weekly notes

""" + "".join(f"- [[{note_name(w)}]]\n" for w in sorted(weeks, reverse=True))
    t += f"\n## Open proposals ({len(open_)})\n\n"
    t += _table(open_, [("id", lambda r: r["id"]), ("proposed rule", lambda r: r["rule_text"]), ("status", lambda r: r["status"])])
    t += "\nSee also: [[00 - Research Loop]] · [[27 - Trade Autopsy]]\n"
    return t


def write(a: dict, props: Dict[str, dict], new: List[dict], rec: dict, gen_at: str) -> Path:
    NOTES.mkdir(parents=True, exist_ok=True)
    p = NOTES / f"{note_name(a['week'])}.md"
    p.write_text(weekly(a, props, new, rec, gen_at))
    weeks = sorted({x.stem.replace(" Trade Lessons", "") for x in NOTES.glob("*-W* Trade Lessons.md")})
    INDEX.write_text(index(weeks, props, gen_at))
    return p
