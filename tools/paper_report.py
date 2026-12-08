"""Paper performance report: each paper account against its benchmark.

    python tools/paper_report.py            # writes state/paper_report.json and "23 - Paper Performance.md"
    python tools/paper_report.py --print    # prints the note and writes nothing

  Long-term account  vs  S&P 500 buy-and-hold: the SPY fund with dividends reinvested (data/history.csv).
  Day-trading account vs  half S&P 500, half Nasdaq, bought the evening before its first day and held
                          (state/benchmarks.json: index levels, no dividends), with cash as the floor.

For each: return, excess return, worst fall, Sharpe ratio with its error band, the share of days it beat the
benchmark, trades, and how far into the paper quarter we are. Everything is given since the account started and for
the quarter so far.

It reads only files the bots already write. It never trades, never calls the broker and never touches a limit.
What it cannot work out it reports as a problem; it does not fill a gap with a zero. Under 60 days of results the
Sharpe ratio is noise, and the report says so.
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import scoreboard as SB  # noqa: E402 - one place for the paper quarter, its holidays and the rule dates

OUT = "state/paper_report.json"
NOTE = "23 - Paper Performance.md"
MIN_DAYS = 60                # fewer daily results than this: no verdict, whatever the numbers say
YEAR = 252


# ---------------------------------------------------------------- arithmetic
def max_drawdown(values: List[float]) -> float:
    """The worst fall from an earlier high, as a negative fraction (0.0 if it never fell)."""
    peak, worst = None, 0.0
    for v in values:
        peak = v if peak is None else max(peak, v)
        if peak:
            worst = min(worst, v / peak - 1)
    return worst


def sharpe(rets: List[float], cash_daily: float = 0.0) -> Tuple[Optional[float], Optional[float]]:
    """(yearly Sharpe ratio, its standard error) from daily returns, or (None, None) when it cannot be worked out.
    The error is the usual one for independent days, sqrt((1 + S^2 / 2) / n) for the daily ratio S."""
    n = len(rets)
    if n < 2:
        return None, None
    ex = [r - cash_daily for r in rets]
    mean = sum(ex) / n
    sd = math.sqrt(sum((r - mean) ** 2 for r in ex) / (n - 1))
    if sd < 1e-12:
        return None, None
    s = mean / sd
    return s * math.sqrt(YEAR), math.sqrt((1 + 0.5 * s * s) / n) * math.sqrt(YEAR)


def align(account: Dict[str, float], bench: Dict[str, float]) -> List[Tuple[str, float, float]]:
    """(date, account value, benchmark level) on each of the account's days. A day the benchmark has no price for
    (a holiday the account still has a record for) uses its last one; days before the benchmark starts are left out."""
    out, bdays, j, last = [], sorted(bench), 0, None
    for d in sorted(account):
        while j < len(bdays) and bdays[j] <= d:
            last = bench[bdays[j]]
            j += 1
        if last is not None:
            out.append((d, account[d], last))
    return out


def compare(points: List[Tuple[str, float, Optional[float]]], cash_daily: float = 0.0) -> dict:
    """One account against its benchmark over `points` = [(date, account value, benchmark level or None)]."""
    out = {"from": None, "to": None, "days": 0, "return": None, "benchmark_return": None, "excess_return": None,
           "max_drawdown": None, "benchmark_max_drawdown": None, "sharpe": None, "sharpe_error": None,
           "benchmark_sharpe": None, "days_ahead": None, "hit_rate": None, "too_early": True}
    if len(points) < 2:
        return out
    a = [p[1] for p in points]
    ra = [y / x - 1 for x, y in zip(a, a[1:])]
    s, se = sharpe(ra, cash_daily)
    out.update({"from": points[0][0], "to": points[-1][0], "days": len(ra), "return": a[-1] / a[0] - 1,
                "max_drawdown": max_drawdown(a), "sharpe": s, "sharpe_error": se, "too_early": len(ra) < MIN_DAYS})
    if all(p[2] is not None for p in points):
        b = [p[2] for p in points]
        rb = [y / x - 1 for x, y in zip(b, b[1:])]
        ahead = sum(1 for x, y in zip(ra, rb) if x - y > 1e-12)
        out.update({"benchmark_return": b[-1] / b[0] - 1, "excess_return": a[-1] / a[0] - b[-1] / b[0],
                    "benchmark_max_drawdown": max_drawdown(b), "benchmark_sharpe": sharpe(rb, cash_daily)[0],
                    "days_ahead": ahead, "hit_rate": ahead / len(ra)})
    return out


def trades_summary(trades: List[dict], since: Optional[str] = None) -> dict:
    ts = [t for t in trades if since is None or t.get("date", "") >= since]

    def one(rows):
        n, wins = len(rows), sum(1 for t in rows if (t.get("pnl") or 0) > 0)
        rs = [t["r"] for t in rows if t.get("r") is not None]
        return {"trades": n, "wins": wins, "win_rate": wins / n if n else None, "pnl": sum(t.get("pnl") or 0 for t in rows),
                "avg_r": sum(rs) / len(rs) if rs else None, "total_r": sum(rs) if rs else None}
    out = one(ts)
    out["since"] = since
    out["by_strategy"] = {k: one([t for t in ts if (t.get("strategy") or "?") == k]) for k in sorted({t.get("strategy") or "?" for t in ts})}
    return out


def quarter_progress(as_of: str) -> dict:
    start, end = SB.QUARTER
    days = SB.trading_days(start, end)
    return {"start": start, "end": end, "review_on": SB.REVIEW_ON, "day": sum(1 for d in days if d <= as_of), "of": len(days)}


# ---------------------------------------------------------------- reading the files
def _read(root: Path, rel: str, problems: List[str]):
    try:
        v = json.loads((root / rel).read_text())
        if isinstance(v, dict):
            return v
        problems.append(f"{rel} is not a record: nothing was taken from it")
    except FileNotFoundError:
        problems.append(f"{rel} does not exist")
    except Exception as e:  # noqa: BLE001
        problems.append(f"{rel} could not be read ({type(e).__name__})")
    return None


def _missing(dates: List[str]) -> List[str]:
    """Trading days between the first and last record that have no record."""
    return [d for d in SB.trading_days(dates[0], dates[-1]) if d not in set(dates)] if dates else []


def _periods(account: Dict[str, float], bench: Optional[Dict[str, float]], cash_daily: float, qstart: str) -> Tuple[dict, dict]:
    """(since the first record, this quarter). The quarter starts from the last record before it, when there is one."""
    pts = align(account, bench) if bench else [(d, account[d], None) for d in sorted(account)]
    before = [p for p in pts if p[0] < qstart]
    return compare(pts, cash_daily), compare(before[-1:] + [p for p in pts if p[0] >= qstart], cash_daily)


def build(root: Path = ROOT, today: Optional[str] = None) -> dict:
    root = Path(root)
    today = today or date.today().isoformat()
    problems: List[str] = []
    q = quarter_progress(today)

    hist = {}
    try:
        from bot import data as D
        hist = D.load_history(root / "data" / "history.csv")
    except Exception as e:  # noqa: BLE001
        problems.append(f"data/history.csv could not be read ({type(e).__name__}): no S&P 500 fund benchmark and no cash rate")
    spy = {d: v[2] for d, v in (hist.get("SPY") or {}).items() if d <= today}
    irx = [v[2] for d, v in sorted((hist.get("^IRX") or {}).items()) if d <= today][-60:]
    cash_yearly = sum(irx) / len(irx) / 100 if irx else None
    cash_daily = cash_yearly / YEAR if cash_yearly is not None else 0.0
    if cash_yearly is None:
        problems.append("no cash rate (^IRX) in data/history.csv: Sharpe ratios are measured against zero, not against cash")

    # ---- long-term account vs the S&P 500 fund
    lt = {"benchmark": {"name": "S&P 500 buy-and-hold", "series": "SPY", "detail": "the SPY fund with dividends reinvested (data/history.csv, adjusted close)"},
          "since_start": compare([]), "this_quarter": compare([]), "since_start_with_payouts": None, "this_quarter_with_payouts": None,
          "payouts_owed": 0.0, "missing_days": [], "records": 0}
    runs = _read(root, "state/runs.json", problems)
    if runs is not None:
        eq = {r["date"]: float(r["equity"]) for r in runs.get("runs", []) if r.get("date") and r.get("equity") and r["date"] <= today}
        if not eq:
            problems.append("state/runs.json holds no run with an equity figure")
        else:
            if not spy:
                problems.append("no SPY prices: the long-term account has no benchmark figure")
            lt["records"], lt["missing_days"] = len(eq), _missing(sorted(eq))
            lt["since_start"], lt["this_quarter"] = _periods(eq, spy or None, cash_daily, q["start"])
            try:
                from bot import distributions as DIST
                led = DIST.load(root / "state" / "distributions.json")
                owed = DIST.owed(max(eq), led=led)
                if owed:
                    with_p = {d: v + DIST.owed(d, led=led) for d, v in eq.items()}
                    lt["payouts_owed"] = owed
                    lt["since_start_with_payouts"], lt["this_quarter_with_payouts"] = _periods(with_p, spy or None, cash_daily, q["start"])
            except Exception as e:  # noqa: BLE001
                problems.append(f"fund payouts owed could not be worked out ({type(e).__name__}): only the raw figure is shown")

    # ---- day-trading account vs half S&P 500, half Nasdaq
    dt = {"benchmark": {"name": "Half S&P 500, half Nasdaq, bought and held", "series": "50% ^GSPC + 50% ^IXIC",
                        "detail": "index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day"},
          "since_start": compare([]), "this_quarter": compare([]), "cash_return": None, "missing_days": [], "records": 0,
          "trades": trades_summary([]), "trades_current_rules": trades_summary([], SB.RULES_SINCE)}
    live = _read(root, "state/daytrade_live.json", problems)
    if live is not None:
        days = {d["date"]: float(d["equity"]) for d in live.get("days", []) if d.get("date") and d.get("equity") and d["date"] <= today}
        trades = [t for t in live.get("trades", []) if t.get("date", "") <= today]
        dt["trades"], dt["trades_current_rules"] = trades_summary(trades), trades_summary(trades, SB.RULES_SINCE)
        if not days:
            problems.append("state/daytrade_live.json holds no day with an equity figure")
        else:
            bench = None
            bm = _read(root, "state/benchmarks.json", problems)
            ser = (bm or {}).get("series") or {}
            sp, nq = dict(map(tuple, ser.get("^GSPC") or [])), dict(map(tuple, ser.get("^IXIC") or []))
            first = min(days)
            base = max((d for d in sp if d in nq and d < first), default=None)       # the evening before its first day
            if base is None:
                problems.append("no S&P 500 and Nasdaq levels before the day trader's first day: the day-trading account has no benchmark figure")
            else:
                bench = {d: 0.5 * sp[d] / sp[base] + 0.5 * nq[d] / nq[base] for d in sp if d in nq and base <= d <= today}
            acct = dict(days)
            if live.get("start_equity") and base:
                acct[base] = float(live["start_equity"])                             # its starting money, the evening before
            dt["records"], dt["missing_days"] = len(days), _missing(sorted(days))
            dt["since_start"], dt["this_quarter"] = _periods(acct, bench, cash_daily, q["start"])
            if cash_yearly is not None and dt["since_start"]["days"]:
                dt["cash_return"] = cash_yearly * dt["since_start"]["days"] / YEAR

    as_of = max([x for x in (lt["since_start"]["to"], dt["since_start"]["to"]) if x], default=None)
    return {"generated": today, "as_of": as_of, "quarter": q, "min_days_for_a_verdict": MIN_DAYS, "cash_rate_yearly": cash_yearly,
            "long_term": lt, "day_trader": dt, "problems": problems,
            "notes": ["Paper money only. Nothing here is a forecast or advice.",
                      "The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, "
                      "so on any single day the two can differ by a few tenths of a point from timing alone.",
                      "The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.",
                      f"Sharpe ratios under {MIN_DAYS} days are noise; the figure after the plus-or-minus sign is one standard error."]}


# ---------------------------------------------------------------- the note
def _pct(x, signed=True) -> str:
    return "n/a" if x is None else (f"{x:+.1%}" if signed else f"{x:.1%}")


def _pts(x) -> str:
    return "n/a" if x is None else f"{x * 100:+.1f} pts"


def _sh(s, se=None) -> str:
    return "n/a" if s is None else (f"{s:+.2f} ± {se:.2f}" if se is not None else f"{s:+.2f}")


def _usd(x) -> str:
    return "n/a" if x is None else f"{'-' if x < 0 else ''}${abs(x):,.0f}"


def _r(x) -> str:
    return "0.00R" if abs(x) < 0.005 else f"{x:+.2f}R"


def _span(c: dict) -> str:
    return f"{_nice(c['from'])} to {_nice(c['to'])} ({c['days']} days)"


def _nice(d: Optional[str]) -> str:
    return "?" if not d else f"{int(d[8:10])} {date.fromisoformat(d):%b %Y}"


def _reading(c: dict, what: str) -> str:
    if c["return"] is None:
        return f"No figure for {what}: see the problems below."
    if c["excess_return"] is None:
        return f"{what.capitalize()}: {_pct(c['return'])} over {c['days']} days. No benchmark figure: see the problems below."
    side = "ahead of" if c["excess_return"] > 0 else "behind"
    early = f" **Too early to call**: {c['days']} days of results, and a verdict needs about {MIN_DAYS}." if c["too_early"] else ""
    return f"{what.capitalize()}: {_pct(c['return'])} against {_pct(c['benchmark_return'])}, **{_pts(abs(c['excess_return'])).lstrip('+')} {side} the benchmark** over {c['days']} days.{early}"


def _table(cols: List[Tuple[str, Optional[dict]]], bench_name: str) -> List[str]:
    cols = [(n, c) for n, c in cols if c is not None]
    first = cols[0][1]
    head = "| | " + " | ".join(n for n, _ in cols) + f" | {bench_name} |"
    rows = [head, "|---|" + "---|" * (len(cols) + 1),
            "| Return | " + " | ".join(_pct(c["return"]) for _, c in cols) + f" | {_pct(first['benchmark_return'])} |",
            "| Excess return | " + " | ".join(_pts(c["excess_return"]) for _, c in cols) + " | |",
            "| Worst fall | " + " | ".join(_pct(c["max_drawdown"]) for _, c in cols) + f" | {_pct(first['benchmark_max_drawdown'])} |",
            "| Sharpe ratio (yearly) | " + " | ".join(_sh(c["sharpe"], c["sharpe_error"]) for _, c in cols) + f" | {_sh(first['benchmark_sharpe'])} |",
            "| Days it beat the benchmark | " + " | ".join("n/a" if c["days_ahead"] is None else f"{c['days_ahead']} of {c['days']}" for _, c in cols) + " | |"]
    return rows


def note(r: dict) -> str:
    q, lt, dt = r["quarter"], r["long_term"], r["day_trader"]
    L = ["---", "type: paper-performance", "categories:", '  - "[[Bot docs]]"', f"updated: {r['generated']}", "generated: tools/paper_report.py",
         "tags:", "  - trading-bot", "  - scoreboard", "---", "", "# 23 - Paper Performance", "",
         "Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.", "",
         f"> [!info] Day {q['day']} of {q['of']} in the paper quarter ({_nice(q['start'])} to {_nice(q['end'])}; review on {_nice(q['review_on'])})",
         f"> Latest record: {_nice(r['as_of'])}. Fewer than {MIN_DAYS} days of results is too early to call, whatever the numbers say.", ""]

    L += ["## Long-term account against S&P 500 buy-and-hold", "", _reading(lt["since_start"], "since it started")]
    wp = lt["since_start_with_payouts"]
    if wp and wp["excess_return"] is not None:
        L += [f"Counting the {_usd(lt['payouts_owed'])} of fund payouts the paper broker has not credited: {_pct(wp['return'])}, "
              f"**{_pts(abs(wp['excess_return'])).lstrip('+')} {'ahead of' if wp['excess_return'] > 0 else 'behind'} the benchmark**. "
              "Both readings are in the table; the second is the like-for-like one."]
    L += [""]
    if lt["since_start"]["return"] is not None:
        L += [f"Since it started, {_span(lt['since_start'])}:", ""]
        L += _table([("Account", lt["since_start"]), ("With payouts owed", lt["since_start_with_payouts"])], "S&P 500 fund") + [""]
        if lt["this_quarter"]["return"] is not None:
            L += [f"This quarter, {_span(lt['this_quarter'])}:", ""]
            L += _table([("Account", lt["this_quarter"]), ("With payouts owed", lt["this_quarter_with_payouts"])], "S&P 500 fund") + [""]
        if lt["payouts_owed"]:
            L += [f"- **Payouts owed: {_usd(lt['payouts_owed'])}.** The paper broker does not credit fund payouts; a real account would. "
                  "\"With payouts owed\" adds them from the day the fund's price dropped by the payout, which is the like-for-like "
                  "comparison with a benchmark that reinvests dividends. The risk rules use the raw figure."]
        L += [f"- Benchmark: {lt['benchmark']['detail']}."]
        if lt["missing_days"]:
            L += [f"- Trading days with no record: {', '.join(lt['missing_days'])}."]
        L += [""]

    L += ["## Day-trading account against half S&P 500, half Nasdaq", "", _reading(dt["since_start"], "since it started"), ""]
    if dt["since_start"]["return"] is not None:
        L += [f"Since it started, {_span(dt['since_start'])}:", ""]
        L += _table([("Account", dt["since_start"])], "Benchmark") + [""]
        if dt["this_quarter"]["return"] is not None:
            L += [f"This quarter, {_span(dt['this_quarter'])}:", ""]
            L += _table([("Account", dt["this_quarter"])], "Benchmark") + [""]
        for label, t in (("All closed trades", dt["trades"]), (f"Under the current rules (since {_nice(dt['trades_current_rules']['since'])})", dt["trades_current_rules"])):
            if t["trades"]:
                L += [f"- {label}: {t['trades']}, {t['wins']} winners ({t['win_rate']:.0%}), {_usd(t['pnl'])}"
                      + (f", average {_r(t['avg_r'])}" if t["avg_r"] is not None else "")
                      + ("; by strategy: " + "; ".join(f"{k} {v['trades']} trades, {_usd(v['pnl'])}" for k, v in t["by_strategy"].items()) if len(t["by_strategy"]) > 1 else "") + "."]
            else:
                L += [f"- {label}: none yet."]
        if dt["cash_return"] is not None:
            L += [f"- Cash over the same days would have made about {_pct(dt['cash_return'])}. A strategy that is mostly in cash has to beat that first."]
        L += [f"- Benchmark: {dt['benchmark']['detail']}. It holds what the day trader trades, so beating it on return alone "
              "is not the test: the comparison that counts is the Sharpe ratio and the worst fall."]
        if dt["missing_days"]:
            L += [f"- Trading days with no record: {', '.join(dt['missing_days'])}."]
        L += [""]

    L += ["## What this report cannot tell you", ""]
    L += [f"- **Problem:** {p}." for p in r["problems"]]
    L += [f"- {n}" for n in r["notes"]] + [""]
    return "\n".join(L)


def write(r: dict, root: Path = ROOT) -> None:
    root = Path(root)
    (root / OUT).write_text(json.dumps(r, indent=1) + "\n")
    (root / NOTE).write_text(note(r))


def main(argv: List[str]) -> int:
    r = build()
    if "--print" in argv:
        print(note(r))
    else:
        write(r)
        print(f"paper report to {r['as_of']}: wrote {OUT} and {NOTE}" + (f"; {len(r['problems'])} problem(s)" if r["problems"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
