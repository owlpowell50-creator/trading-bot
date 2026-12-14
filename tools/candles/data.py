"""Daily OHLC candles of the loop's ETFs, read-only from data/loop/prices.csv (one adjusted basis: the adjusted close is
the close, and open/high/low in the file are already on that basis). No network.

Windows (PREREG.md): selection to 2020-12-31, validation 2021-2022, holdout 2023-01-01 to 2025-11-28 (one look),
replay only after that.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "loop" / "prices.csv"

SEL_END = "2020-12-31"
VAL_END = "2022-12-31"
HOLDOUT = ("2023-01-01", "2025-11-28")
LAST_USABLE = HOLDOUT[1]
REGIME_START = "2010-01-04"          # the first day tools.regime labels
EXCLUDE = ("BIL", "SHY")             # cash-like: their candles are quote noise


def universe() -> List[str]:
    from tools.loop import data as LD
    return [s for s in LD.TRADABLE if s not in EXCLUDE]


def window_of(day: str) -> str:
    if day <= SEL_END:
        return "selection"
    if day <= VAL_END:
        return "validation"
    if day <= HOLDOUT[1]:
        return "holdout"
    return "replay"


@dataclass
class Series:
    symbol: str
    dates: List[str]
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    ok: np.ndarray                     # False: the row's prices count for returns but its candle is not usable
    meta: Dict[str, int] = field(default_factory=dict)


def load(path: Path = PRICES, symbols: Optional[List[str]] = None, start: Optional[str] = None,
         end: Optional[str] = None) -> Dict[str, Series]:
    """{symbol: Series}. Rows with a missing or non-positive price are dropped. A day whose high equals its low (stale
    quote) or whose open or close lies well outside its range keeps its prices for returns but is marked ok=False, so
    no pattern is read from it. Counts in Series.meta. A missing symbol raises."""
    want = set(symbols) if symbols is not None else None
    raw: Dict[str, list] = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            s = r["symbol"]
            if want is not None and s not in want:
                continue
            d = r["date"]
            if (start and d < start) or (end and d > end):
                continue
            raw.setdefault(s, []).append(r)
    if want is not None:
        missing = sorted(want - set(raw))
        if missing:
            raise KeyError(f"not in {path}: {', '.join(missing)}")
    out = {}
    for s, rows in raw.items():
        rows.sort(key=lambda r: r["date"])
        dates, O, H, L, C, OK = [], [], [], [], [], []
        dropped = {"missing": 0, "flat": 0, "bad": 0}
        for r in rows:
            try:
                o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
                c = float(r.get("adjclose") or r["close"])
            except (TypeError, ValueError):
                dropped["missing"] += 1
                continue
            if min(o, h, l, c) <= 0:
                dropped["missing"] += 1
                continue
            ok = True
            if h <= l:                      # stale quote: the day still counts for returns, its candle does not
                dropped["flat"] += 1
                ok = False
            elif c > h * 1.001 or c < l * 0.999 or o > h * 1.001 or o < l * 0.999:
                dropped["bad"] += 1         # open or close well outside the day's range: not a usable candle
                ok = False
            else:                           # adjusted-basis rounding can leave the close a hair outside the range
                h, l = max(h, o, c), min(l, o, c)
            dates.append(r["date"]); O.append(o); H.append(h); L.append(l); C.append(c); OK.append(ok)
        out[s] = Series(s, dates, np.array(O), np.array(H), np.array(L), np.array(C), np.array(OK, dtype=bool),
                        {"rows": len(rows), "kept": len(dates), "candles": int(sum(OK)), **dropped})
    return out
