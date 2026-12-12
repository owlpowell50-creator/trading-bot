"""Daily prices for the loop: the repository's own files, read-only. No network here (the GitHub workflow refreshes
data/history.csv through the bots' existing data jobs).

Total-return series use the adjusted close. Only US ETFs are traded by the library strategies, because those are what
the paper accounts can hold; mutual funds in data/universe.csv are not used as stand-ins.
"""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "data" / "history.csv"
UNIVERSE = ROOT / "data" / "universe.csv"

# The window rules (owner's decisions and the evidence bar), in one place.
START = "2007-07-02"          # first day every ETF of the multi-asset universe (and the cash ETF BIL) has prices
LAST_USABLE = "2025-11-28"    # Oliver, 9 Dec 2026: Dec 2025 - Dec 2026 is replay-and-learn only; no rule is selected on it
CASH = "BIL"
BENCHMARK = "SPY"
RISKY = ("SPY", "QQQ", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")
MULTI_ASSET = ("SPY", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")    # QQQ is left out: its file stops on 2026-11-11


@lru_cache(maxsize=4)
def _load(path: str) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            v = r.get("adjclose") or r.get("close")
            try:
                x = float(v)
            except (TypeError, ValueError):
                continue
            if x > 0:
                out.setdefault(r["symbol"], {})[r["date"]] = x
    return out


def prices(symbols, start: str = START, end: str = LAST_USABLE, path: Optional[Path] = None) -> Dict[str, Dict[str, float]]:
    """{symbol: {date: adjusted close}} for start <= date <= end. A missing symbol raises (never filled in)."""
    allp = _load(str(path or HISTORY))
    out = {}
    for s in symbols:
        if s not in allp:
            raise KeyError(f"{s} is not in {path or HISTORY}")
        out[s] = {d: v for d, v in allp[s].items() if start <= d <= end}
    return out


def calendar(px: Dict[str, Dict[str, float]], anchor: str = BENCHMARK) -> List[str]:
    """Trading days: the anchor's dates (SPY trades every US session)."""
    return sorted(px[anchor])


def aligned(px: Dict[str, Dict[str, float]], days: List[str]) -> Dict[str, List[Optional[float]]]:
    """Each symbol on the calendar, carrying the last known close forward over a missing day (never backward)."""
    out = {}
    for s, ser in px.items():
        last, col = None, []
        for d in days:
            last = ser.get(d, last)
            col.append(last)
        out[s] = col
    return out


def returns(col: List[Optional[float]]) -> List[Optional[float]]:
    out = [None]
    for a, b in zip(col, col[1:]):
        out.append(None if a is None or b is None else b / a - 1.0)
    return out


def file_hash_inputs() -> List[dict]:
    """The data entries a protocol registers (tools.evidence hashes them)."""
    return [{"path": "data/history.csv", "what": "daily adjusted closes of the ETFs and the cash ETF BIL"}]
