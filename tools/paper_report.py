"""Paper performance report: each paper account against its benchmark.

    python tools/paper_report.py            # writes state/paper_report.json and "23 - Paper Performance.md"
    python tools/paper_report.py --print    # prints the note and writes nothing

  Long-term account  vs  S&P 500 buy-and-hold: the SPY fund with dividends reinvested (data/history.csv).
  Day-trading account vs  half S&P 500, half Nasdaq, bought the evening before its first day and held
                          (state/benchmarks.json: index levels, no dividends), with cash as the floor.

For each: return, excess return, worst fall, Sharpe ratio with its error band, the share of days it beat the
benchmark, trades, what the account is set to do (a validated strategy, an experiment, or cash by policy) and whether
its real-money quarter is running (as the go-live check has it: state/golive/status.json). Everything is given since the account started and since its current policy began.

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

from tools import scoreboard as SB  # noqa: E402 - one place for the market holidays and the rule dates
from tools.golive import core as GC, dashboard as GD  # noqa: E402 - the one place that says where the real-money quarter stands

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


QUARTER_DAYS = GC.TH["quarter_days"]["value"]["trading_days"]
GOLIVE = "state/golive/status.json"
CLOCK_RULE = ("The real-money quarter starts with the first paper trade of a strategy that passed its tests and that the owner approved "
              f"(his rule of 14 Dec 2026), and runs {QUARTER_DAYS} trading days.")
BOTS = {"long_term": "long-term", "day_trader": "day-trader"}          # this report's name -> the name in the settings


def policy(cfg: Optional[dict], bot: str) -> dict:
    """What the account is doing by the owner's decision (state/strategy_config.json): trading a validated strategy,
    trading an experiment, or sitting in cash. Settings that cannot be used are "unknown", never assumed."""
    bots = cfg.get("bots") if isinstance(cfg, dict) else None
    c = bots.get(bot) if isinstance(bots, dict) else None
    if not isinstance(c, dict) or not c.get("mode"):
        return {"state": "unknown", "in_cash": None, "mode": None, "since": None, "active": [], "shadow": []}
    active = list(c.get("active") or [])
    if c["mode"] == "paper" and active:
        state = "validated" if c.get("validated") is True else "experimental"
    else:
        state = "cash"
    return {"state": state, "in_cash": state == "cash", "mode": c["mode"], "since": str(c.get("since") or "")[:10] or None,
            "active": active, "shadow": list(c.get("shadow") or [])}


def clock(pol: dict, tracks: List[dict], bot: str) -> dict:
    """The account's real-money quarter, copied from the go-live check's own clock for this bot, so the two cannot disagree.
    It is never shown as running for cash, for an experiment or for settings that could not be read."""
    off = {"running": False, "start": None, "day": 0, "of": QUARTER_DAYS, "last_day": None}
    if pol["state"] != "validated":
        why = {"cash": "the account is in cash by policy", "experimental": "the strategy on paper has not passed the evidence bar"}
        return {**off, "why": why.get(pol["state"], "the strategy settings could not be read")}
    t = next((t for t in tracks if t.get("bot") == bot and t.get("started") and t.get("version") in pol["active"]), None)
    if not t:
        return {**off, "why": "its first approved paper trade has not been counted by the go-live check"}
    return {"running": True, "why": None, "start": t["start"], "day": min(t["days_done"], t["days_needed"]), "of": t["days_needed"],
            "last_day": t["quarter_end"]}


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


def _periods(account: Dict[str, float], bench: Optional[Dict[str, float]], cash_daily: float, since: Optional[str]) -> Tuple[dict, dict]:
    """(since the first record, under the current policy). The second starts from the last record on or before the day
    the policy began; with no known policy day it is left empty."""
    pts = align(account, bench) if bench else [(d, account[d], None) for d in sorted(account)]
    if not since:
        return compare(pts, cash_daily), compare([], cash_daily)
    before = [p for p in pts if p[0] <= since]
    return compare(pts, cash_daily), compare(before[-1:] + [p for p in pts if p[0] > since], cash_daily)


def build(root: Path = ROOT, today: Optional[str] = None) -> dict:
    root = Path(root)
    today = today or date.today().isoformat()
    problems: List[str] = []
    cfg = _read(root, "state/strategy_config.json", problems)
    pol = {key: policy(cfg, bot) for key, bot in BOTS.items()}
    if cfg is not None:
        problems += [f"state/strategy_config.json has no usable entry for {BOTS[key]}: what that account is set to do is unknown"
                     for key in BOTS if pol[key]["state"] == "unknown"]

    golive = _read(root, GOLIVE, problems) or {}
    tracks = golive.get("tracks") or []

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
          "since_start": compare([]), "under_current_policy": compare([]), "since_start_with_payouts": None,
          "under_current_policy_with_payouts": None, "payouts_owed": 0.0, "missing_days": [], "records": 0,
          "policy": pol["long_term"], "clock": clock(pol["long_term"], tracks, BOTS["long_term"])}
    runs = _read(root, "state/runs.json", problems)
    if runs is not None:
        eq = {r["date"]: float(r["equity"]) for r in runs.get("runs", []) if r.get("date") and r.get("equity") and r["date"] <= today}
        if not eq:
            problems.append("state/runs.json holds no run with an equity figure")
        else:
            if not spy:
                problems.append("no SPY prices: the long-term account has no benchmark figure")
            lt["records"], lt["missing_days"] = len(eq), _missing(sorted(eq))
            lt["since_start"], lt["under_current_policy"] = _periods(eq, spy or None, cash_daily, pol["long_term"]["since"])
            try:
                from bot import distributions as DIST
                led = DIST.load(root / "state" / "distributions.json")
                owed = DIST.owed(max(eq), led=led)
                if owed:
                    with_p = {d: v + DIST.owed(d, led=led) for d, v in eq.items()}
                    lt["payouts_owed"] = owed
                    lt["since_start_with_payouts"], lt["under_current_policy_with_payouts"] = _periods(with_p, spy or None, cash_daily, pol["long_term"]["since"])
            except Exception as e:  # noqa: BLE001
                problems.append(f"fund payouts owed could not be worked out ({type(e).__name__}): only the raw figure is shown")

    # ---- day-trading account vs half S&P 500, half Nasdaq
    dt = {"benchmark": {"name": "Half S&P 500, half Nasdaq, bought and held", "series": "50% ^GSPC + 50% ^IXIC",
                        "detail": "index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day"},
          "since_start": compare([]), "under_current_policy": compare([]), "cash_return": None, "missing_days": [], "records": 0,
          "trades": trades_summary([]), "trades_current_rules": trades_summary([], SB.RULES_SINCE),
          "policy": pol["day_trader"], "clock": clock(pol["day_trader"], tracks, BOTS["day_trader"])}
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
            dt["since_start"], dt["under_current_policy"] = _periods(acct, bench, cash_daily, pol["day_trader"]["since"])
            if cash_yearly is not None and dt["since_start"]["days"]:
                dt["cash_return"] = cash_yearly * dt["since_start"]["days"] / YEAR

    as_of = max([x for x in (lt["since_start"]["to"], dt["since_start"]["to"]) if x], default=None)
    quarter = {"running": lt["clock"]["running"] or dt["clock"]["running"], "days_needed": QUARTER_DAYS, "rule": CLOCK_RULE, "line": GD.quarter_line(golive)}
    return {"generated": today, "as_of": as_of, "quarter": quarter, "min_days_for_a_verdict": MIN_DAYS, "cash_rate_yearly": cash_yearly,
            "long_term": lt, "day_trader": dt, "problems": problems,
            "notes": ["Paper money only. Nothing here is a forecast or advice.",
                      CLOCK_RULE,
                      "The policy day is the day of the owner's instruction; an account's own trades into cash can come a trading day later.",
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


def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def _span(c: dict) -> str:
    return f"{_nice(c['from'])} to {_nice(c['to'])} ({_days(c['days'])})"


def _nice(d: Optional[str]) -> str:
    return "?" if not d else f"{int(d[8:10])} {date.fromisoformat(d):%b %Y}"


def _reading(c: dict, what: str) -> str:
    if c["return"] is None:
        return f"No figure for {what}: see the problems below."
    if c["excess_return"] is None:
        return f"{what.capitalize()}: {_pct(c['return'])} over {_days(c['days'])}. No benchmark figure: see the problems below."
    side = "ahead of" if c["excess_return"] > 0 else "behind"
    early = f" **Too early to call**: {_days(c['days'])} of results, and a verdict needs about {MIN_DAYS}." if c["too_early"] else ""
    return f"{what.capitalize()}: {_pct(c['return'])} against {_pct(c['benchmark_return'])}, **{_pts(abs(c['excess_return'])).lstrip('+')} {side} the benchmark** over {_days(c['days'])}.{early}"


def _policy_line(pol: dict, clk: dict) -> str:
    since = _nice(pol["since"]) if pol["since"] else "an unrecorded day"
    shadow = f" Shadow trials without orders: {', '.join(pol['shadow'])}." if pol["shadow"] else ""
    if pol["state"] == "cash":
        return (f"**This account is in cash by policy since {since}.** From that day the figures compare cash with the "
                f"benchmark; they say nothing about a strategy.{shadow}")
    if pol["state"] == "experimental":
        return (f"**Trading {', '.join(pol['active'])} on paper as an experiment since {since}.** It has not passed the "
                f"evidence bar, so these days do not count towards the real-money quarter.{shadow}")
    if pol["state"] == "validated":
        return (f"**Trading {', '.join(pol['active'])} on paper since {since}: day {clk['day']} of {clk['of']} of the real-money "
                f"quarter** (first day {_nice(clk['start'])}, last day {_nice(clk['last_day'])}).{shadow}" if clk["running"] else
                f"**Trading {', '.join(pol['active'])} on paper since {since}.** The real-money quarter has not started: {clk['why']}.{shadow}")
    return "**What this account is set to trade could not be read** (`state/strategy_config.json`), so no real-money quarter is counted."


def _period_label(pol: dict) -> str:
    return "Since the cash policy began" if pol["state"] == "cash" else "Under the current strategy"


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
    lt, dt = r["long_term"], r["day_trader"]
    names = {"long_term": "the long-term account", "day_trader": "the day-trading account"}
    running = [k for k in names if r[k]["clock"]["running"]]
    both_cash = lt["policy"]["state"] == "cash" and dt["policy"]["state"] == "cash"
    head = f"> [!{'info' if running else 'warning'}] " + ("Both accounts are in cash by policy. " if both_cash else "") + r["quarter"]["line"]
    # `updated` is the older account's last record, not today: a report made today from old records is an old page
    ends = [r[k]["since_start"]["to"] for k in names]
    L = ["---", "type: paper-performance", "categories:", '  - "[[Bot docs]]"', f"updated: {min(ends) if all(ends) else r['generated']}", "generated: tools/paper_report.py",
         "tags:", "  - trading-bot", "  - scoreboard", "---", "", "# 23 - Paper Performance", "",
         "Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.", "",
         head,
         f"> Latest records: long-term account {_nice(ends[0])}, day-trading account {_nice(ends[1])}. Fewer than {MIN_DAYS} days of results is too early to call, whatever the numbers say.", ""]

    L += ["## Long-term account against S&P 500 buy-and-hold", "", _policy_line(lt["policy"], lt["clock"]), ""]
    wp, raw = lt["since_start_with_payouts"], lt["since_start"]
    if wp and wp["excess_return"] is not None:                  # the fair reading first (owner, 22 Dec 2026)
        L += [_reading(wp, "since it started, with fund payouts counted"),
              f"The broker's own figure is {_pct(raw['return'])}, {_pts(abs(raw['excess_return'])).lstrip('+')} "
              f"{'ahead of' if raw['excess_return'] > 0 else 'behind'} the benchmark. It leaves out {_usd(lt['payouts_owed'])} of fund payouts "
              "that the paper broker has not credited; a real account would have them."]
    else:
        L += [_reading(raw, "since it started")]
    L += [""]
    if lt["since_start"]["return"] is not None:
        L += [f"Since it started, {_span(lt['since_start'])}:", ""]
        L += _table([("With payouts counted", lt["since_start_with_payouts"]), ("Broker's figure", lt["since_start"])], "S&P 500 fund") + [""]
        if lt["under_current_policy"]["return"] is not None:
            L += [f"{_period_label(lt['policy'])}, {_span(lt['under_current_policy'])}:", ""]
            L += _table([("With payouts counted", lt["under_current_policy_with_payouts"]), ("Broker's figure", lt["under_current_policy"])], "S&P 500 fund") + [""]
        if lt["payouts_owed"]:
            L += [f"- **Payouts owed: {_usd(lt['payouts_owed'])}.** The paper broker does not credit fund payouts; a real account would. "
                  "\"With payouts counted\" adds them from the day the fund's price dropped by the payout, which is the like-for-like "
                  "comparison with a benchmark that reinvests dividends. The risk rules use the raw figure."]
        L += [f"- Benchmark: {lt['benchmark']['detail']}."]
        if lt["missing_days"]:
            L += [f"- Trading days with no record: {', '.join(lt['missing_days'])}."]
        L += [""]

    L += ["## Day-trading account against half S&P 500, half Nasdaq", "", _policy_line(dt["policy"], dt["clock"]), "",
          _reading(dt["since_start"], "since it started"), ""]
    if dt["since_start"]["return"] is not None:
        L += [f"Since it started, {_span(dt['since_start'])}:", ""]
        L += _table([("Account", dt["since_start"])], "Benchmark") + [""]
        if dt["under_current_policy"]["return"] is not None:
            L += [f"{_period_label(dt['policy'])}, {_span(dt['under_current_policy'])}:", ""]
            L += _table([("Account", dt["under_current_policy"])], "Benchmark") + [""]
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
