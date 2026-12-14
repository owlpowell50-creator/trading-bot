"""core.py - paths, the proposed GO-LIVE CHECK thresholds, the trading calendar and the hash-chained logs.

The thresholds below are PROPOSALS (written 14 Dec 2026) until the owner approves each one on his approval list
(tools/golive/approvals.py). They only ever ADD conditions before real money: none of them changes, replaces or
loosens a risk limit; the hard limits are read from bot/risk_lock.py and stay where they are.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / "state"
G = S / "golive"
NOTES = ROOT / "Go-Live"
STATUS = G / "status.json"
THRESHOLDS_FILE = G / "thresholds.json"
PROPOSALS = G / "proposals.json"
DRILLS = G / "drills.jsonl"
EXPLANATIONS = G / "explanations.jsonl"
EXPECTATIONS = G / "expectations.jsonl"
PACKAGES = G / "packages.jsonl"
WEEKLY = G / "weekly"
BOTS = ("long-term", "day-trader")

# NYSE full closures (tools/scoreboard.py keeps 2026-27; 2028 added here)
HOLIDAYS = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
            "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
            "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04",
            "2028-11-23", "2028-12-25"}

# ---------------------------------------------------------------------------------------------------- thresholds
# Each value is the proposal. `value` is what the check uses; changing it changes the item's fingerprint, and a
# changed item needs the owner's approval again (approvals.py compares fingerprints).
THRESHOLDS = [
    {"id": "GL-T-1", "key": "quarter_days", "title": "Full quarter: 63 trading days",
     "value": {"trading_days": 63},
     "unit": "NYSE trading days of paper trading by the same approved strategy version",
     "why": "One calendar quarter is about 63 trading days. The clock starts on the approved version's first paper trade; "
            "days in cash or no-trade do not count, and a new version starts a new clock (the old version's days are not carried over)."},
    {"id": "GL-T-2", "key": "min_trades", "title": "Minimum trades: 50 day trades / 3 monthly rebalances",
     "value": {"day-trader": 50, "long-term": 3, "long-term_with_orders": 2},
     "unit": "closed trades (day trader); month-end rebalance decisions, of which at least 2 placed orders (long-term)",
     "why": "Below about 30-50 trades an average is noise (wiki: A small sample cannot tell skill from luck). A quarter of the "
            "day trader is about 55 trades. A monthly rotation makes 3 decisions a quarter, so the long-term count is the most a quarter can give."},
    {"id": "GL-T-3", "key": "oos_consistency", "title": "Paper not worse than the backtest: z >= -1.96",
     "value": {"z_min": -1.96},
     "unit": "paper mean minus the frozen backtest mean, in standard errors of the backtest's own spread",
     "why": "The backtest expectation is frozen before the quarter starts (expect command). A paper result more than 1.96 standard "
            "errors below it (5% one-sided chance by luck) means the live strategy is not the one that was tested."},
    {"id": "GL-T-4", "key": "drawdown", "title": "Drawdown inside the limits and inside the backtest's worst",
     "value": {"backtest_worst_multiple": 1.0, "never_halted": True},
     "unit": "worst fall from the paper account's peak during the quarter",
     "why": "The hard limits are unchanged (day trader 8%, long-term 25%, both bots together 10%, read from bot/risk_lock.py and "
            "bot/combined.py): touching one fails the check. Stricter for go-live: the paper fall must also stay inside the "
            "frozen backtest's own worst fall, and no kill switch may have tripped."},
    {"id": "GL-T-5", "key": "runs", "title": "No unexplained errors; at most 2 missed runs, each explained",
     "value": {"max_missed_days": 2, "max_unexplained": 0},
     "unit": "trading days in the quarter without the bot's daily record, and runs that reported an error",
     "why": "A bot that misses days or errors silently cannot be trusted with money. Every miss or error needs a written "
            "explanation (explain command); none may be left unexplained."},
    {"id": "GL-T-6", "key": "kill_drill", "title": "Kill switches drilled weekly, every drill passed",
     "value": {"max_age_days": 7, "min_drills_per_week": 1},
     "unit": "kill-switch drills (the real stop code against temporary files)",
     "why": "A stop that has never been tested is a hope. The drill trips the day trader's kill switch at -2% day and -8% "
            "drawdown, refuses an order risking more than 1%, and checks the risk officer's stop and the owner's off switch "
            "block both bots, without touching the real files."},
    {"id": "GL-T-7", "key": "costs", "title": "Paper costs and slippage at most 2x the model",
     "value": {"max_multiple": 2.0, "min_measured": {"day-trader": 20, "long-term": 6}},
     "unit": "measured average round-trip cost (day trader) or slippage against the decision price (long-term), in bp",
     "why": "Twice the modelled cost is the double-cost test every strategy already had to survive in research; paper "
            "costs above it mean the backtest's returns are not reachable."},
    {"id": "GL-T-8", "key": "rule_following", "title": "Every trade followed its strategy exactly",
     "value": {"min_share": 1.0, "max_overrides": 0, "max_skipped": 0, "max_unverifiable": 0},
     "unit": "trades checked against the strategy's own journaled decision",
     "why": "The owner's rule: no skipped steps, no overrides. A trade with no decision behind it, a different strategy's tag, "
            "a missing stop, a late exit, a size above plan or a signal the bot did not act on fails the check."},
]
TH = {t["key"]: t for t in THRESHOLDS}


def fingerprint(t: dict) -> str:
    return hashlib.sha256(json.dumps({k: t[k] for k in ("id", "key", "value")}, sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------------------------------- helpers
def j(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return {} if default is None else default


def jl(p: Path) -> list:
    out = []
    try:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    break
    except OSError:
        pass
    return out


def log(path: Path):
    from bot.learn.core import Log
    return Log(path)


def is_trading_day(d: str) -> bool:
    x = date.fromisoformat(d)
    return x.weekday() < 5 and d not in HOLIDAYS


def trading_days(a: str, b: str) -> list:
    d, e, out = date.fromisoformat(a), date.fromisoformat(b), []
    while d <= e:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def add_trading_days(start: str, n: int) -> str:
    """The n-th trading day counting `start` as day 1 (start must be a trading day or the next one is used)."""
    d, k = date.fromisoformat(start), 0
    while True:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            k += 1
            if k == n:
                return d.isoformat()
        d += timedelta(days=1)


def next_trading_day(d: str) -> str:
    x = date.fromisoformat(d) + timedelta(days=1)
    while not is_trading_day(x.isoformat()):
        x += timedelta(days=1)
    return x.isoformat()


def ny_hm(ts_utc_hm: str, day: str) -> str:
    """'HH:MM' in UTC on `day` -> 'HH:MM' New York."""
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    h, m = (int(x) for x in ts_utc_hm.split(":")[:2])
    y, mo, dd = (int(x) for x in day.split("-"))
    t = datetime(y, mo, dd, h, m, tzinfo=timezone.utc).astimezone(ZoneInfo("America/New_York"))
    return t.strftime("%H:%M")


def load_state(root: Path = ROOT) -> dict:
    """Every input the go-live check reads, loaded once (tests pass their own dict)."""
    s = root / "state"
    strat = jl(s / "learn" / "strategies.jsonl")
    return {
        "config": j(s / "strategy_config.json"),
        "activations": [r for r in strat if r.get("kind") == "activation"],
        "dt": j(s / "daytrade_live.json"),
        "runs": j(s / "runs.json"),
        "journal": jl(s / "learn" / "journal.jsonl"),
        "lt_ledger": jl(s / "reality" / "ledger_long-term.jsonl"),
        "costs": j(s / "costs.json"),
        "benchmarks": j(s / "benchmarks.json"),
        "halt": j(s / "halt.json"),
        "cro_kill": j(s / "fb46" / "kill.json"),
        "drills": jl(s / "golive" / "drills.jsonl"),
        "explanations": jl(s / "golive" / "explanations.jsonl"),
        "expectations": jl(s / "golive" / "expectations.jsonl"),
    }
