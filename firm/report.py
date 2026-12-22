"""Weekly report and quarter scorecard (benchmark: the S&P 500 through SPY's adjusted close in data/history.csv).

The "quarter" in this file is the firm's own 13-week review: 13 weeks from its first run, recorded once in
state/firm/quarter.json and never moved. It is NOT the real-money quarter, which starts only with an approved strategy's
first paper trade (owner's rule, 14 Dec 2026; tools/golive). Pages call it "the firm's 13-week review" so the two cannot be mixed up.

What a quarter can and cannot show: about 60 trading days cannot prove an edge (a yearly Sharpe would need to be
above about 3.4 to be significant at one trial; Claude Code log, 8 Dec 2026). It CAN show the firm operates safely:
paper guard never tripped, kill switch respected, runs on schedule, fills reconciled, mistakes reviewed.
So the scorecard has two parts: OPERATIONS (pass/fail) and PERFORMANCE (reported against the benchmark, not a gate).
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from .paths import FIRM_STATE, NOTES, STATE

QUARTER = FIRM_STATE / "quarter.json"
RUNS = FIRM_STATE / "runs.jsonl"


def review_line(q: dict) -> str:
    """The firm's review period, said so that nobody reads it as the real-money quarter."""
    return f"The firm's own 13-week review runs {q['start']} to {q['end']}. It isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands."


def quarter(today: Optional[str] = None) -> dict:
    if QUARTER.exists():
        return json.loads(QUARTER.read_text())
    start = today or date.today().isoformat()
    end = (date.fromisoformat(start) + timedelta(weeks=13)).isoformat()
    q = {"start": start, "end": end, "set": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "benchmark": "S&P 500 (SPY adjusted close)", "why": "Owner's instruction: one quarter of paper trading with "
         "weekly reports and a quarter-end scorecard before real money is considered."}
    QUARTER.parent.mkdir(parents=True, exist_ok=True)
    QUARTER.write_text(json.dumps(q, indent=1))
    return q


def _ret(path: List[tuple], a: str, b: str) -> Optional[float]:
    xs = [(d, v) for d, v in path if a <= d <= b]
    return xs[-1][1] / xs[0][1] - 1 if len(xs) >= 2 else None


def _dd(path: List[tuple]) -> float:
    pk, dd = 0.0, 0.0
    for _, v in path:
        pk = max(pk, v)
        dd = min(dd, v / pk - 1)
    return dd


def books(hist, start: str) -> Dict[str, List[tuple]]:
    """Every book the firm tracks, as [(date, value)] from `start`."""
    from . import research, review
    out = {"Long-term account (Alpaca paper)": [(d, e) for d, e in review.load_equity() if d >= start]}
    try:
        dt = json.loads((STATE / "daytrade_live.json").read_text())
        out["Day-trader account (Alpaca paper)"] = [(x["date"], float(x["equity"])) for x in dt.get("days", [])
                                                     if x.get("equity") and x["date"] >= start]
    except Exception:  # noqa: BLE001
        pass
    for k in research.FAMILY:
        out[f"Shadow book {k}"] = research.daily_book(k, hist, start)
    spy = hist["SPY"]
    out["Benchmark S&P 500 (SPY)"] = [(d, spy[d][2]) for d in sorted(spy) if d >= start]
    return out


def table(bk: Dict[str, List[tuple]], a: str, b: str) -> List[str]:
    bench = _ret(bk["Benchmark S&P 500 (SPY)"], a, b)
    rows = ["| Book | Return | vs S&P 500 | Worst drawdown | Days |", "|---|---|---|---|---|"]
    for k, p in bk.items():
        r = _ret(p, a, b)
        seg = [(d, v) for d, v in p if a <= d <= b]
        rel = "" if r is None or bench is None or k.startswith("Benchmark") else f"{(r - bench) * 100:+.2f} pts"
        rows.append(f"| {k} | {'' if r is None else f'{r:+.2%}'} | {rel} | {(_dd(seg) if seg else 0):.2%} | {len(seg)} |")
    return rows


def runs() -> List[dict]:
    return [json.loads(x) for x in RUNS.read_text().splitlines()] if RUNS.exists() else []


def scorecard(hist, today: str, mistakes: List[dict], guard_stops: int) -> dict:
    from . import review
    q = quarter(today)
    rs = [r for r in runs() if q["start"] <= r["date"] <= min(today, q["end"])]
    days = [d for d in sorted(hist["SPY"]) if q["start"] <= d <= min(today, q["end"])]
    eq = [(d, e) for d, e in review.load_equity() if d >= q["start"]]
    ops = {
        "Paper guard never stopped the firm": guard_stops == 0,
        "Long-term account stayed inside the 8% drawdown limit (since the review began)": (_dd(eq) > -0.08) if eq else True,
        "Firm ran on at least 95% of trading days": (len({r['date'] for r in rs}) >= 0.95 * len(days)) if days else True,
        "No new playbook breaks in this review": not [m for m in mistakes if m["kind"] == "MISTAKE" and m["date"] >= q["start"]],
        "Every mistake has a written lesson": all(m.get("lesson") for m in mistakes),
    }
    return {"quarter": q, "operations": ops, "ops_pass": all(ops.values()), "trading_days": len(days),
            "firm_runs": len({r['date'] for r in rs}), "finished": today >= q["end"]}


def weekly_note(hist, today: str, sc: dict, state: dict) -> str:
    q = sc["quarter"]
    d0 = date.fromisoformat(today)
    wk_start = (d0 - timedelta(days=d0.weekday())).isoformat()
    bk = books(hist, min(q["start"], wk_start))
    iso = d0.isocalendar()
    lines = ["---", "categories:", '  - "[[Bot docs]]"', f"date: {today}", "tags: [firm, weekly-report]", "---",
             f"# Firm weekly report {iso[0]}-W{iso[1]:02d}", "",
             review_line(q), f"Trading day {sc['trading_days']} of the review; the firm ran on {sc['firm_runs']} of them.", "",
             "## This week", ""] + table(bk, wk_start, today) + ["", "## Since the review began", ""] + table(bk, q["start"], today)
    lines += ["", "## Operations", ""] + [f"- {'✅' if v else '❌'} {k}" for k, v in sc["operations"].items()]
    lines += ["", "## Needs Oliver", ""] + ([f"- {x}" for x in state.get("needs_owner", [])] or ["- Nothing this week."])
    lines += ["", "## What the agents said", ""] + [f"- **{m['from']} → {m['to']} ({m['type']})**: {m['subject']}"
                                                    for m in state.get("messages", [])]
    lines += ["", "Shadow books are simulated from closing prices (no orders). Accounts are Alpaca **paper** accounts.", ""]
    return "\n".join(lines)


def scorecard_note(hist, today: str, sc: dict) -> str:
    q = sc["quarter"]
    bk = books(hist, q["start"])
    lines = ["---", "categories:", '  - "[[Bot docs]]"', f"date: {today}", "tags: [firm, scorecard]", "---",
             "# Quant Firm 13-week review", "",
             f"{review_line(q)} ({'Finished' if sc['finished'] else 'In progress'}.) Benchmark: {q['benchmark']}.", "",
             "## Part 1: Operations (pass / fail)", ""] + [f"- {'✅' if v else '❌'} {k}" for k, v in sc["operations"].items()]
    lines += ["", f"**Operations: {'PASS' if sc['ops_pass'] else 'NOT YET'}**", "",
              "## Part 2: Performance against the benchmark (reported, not a gate)", ""] + table(bk, q["start"], today)
    lines += ["", "> [!warning] What this cannot show",
              "> Thirteen weeks is too short to prove an edge. Passing Part 1 means the firm runs safely on paper.",
              "> Real money also needs: a strategy that passes the research gate at the trial count of record, the owner's",
              "> written decision, and review by a US securities lawyer and an Italian tax adviser (see the roadmap).", ""]
    return "\n".join(lines)


def write(name: str, text: str) -> str:
    p = NOTES / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return str(p.relative_to(NOTES.parent))
