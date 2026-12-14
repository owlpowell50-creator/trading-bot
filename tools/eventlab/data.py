"""Market data for the event-driven backtester, and the guarded view a strategy gets. Standard library only.

A daily bar is known in two steps: its OPEN at 09:30 (the opening auction print), its HIGH, LOW, CLOSE and VOLUME at
16:00 (the closing auction print ends the day). The strategy never receives the data itself, only a View, and every
View call checks the clock: asking for a field that is not known yet raises LookAheadError. Side data (an events
table, deal announcements, index changes) carries its own "known_at" timestamp and is visible only from then.

A strategy can still cheat by keeping its own reference to the raw data (a closure, a global). That cannot be blocked
in Python, so it is caught afterwards: audit.lookahead() re-runs the strategy on data cut at sample dates and demands
the same decisions (tests/test_eventlab.py has the cheaters that must be caught).

Prices: every series on ONE basis. load_ohlcv() puts open, high and low on the adjusted-close basis (scaled by
adjclose / close), the same basis as data/loop/prices.csv, so returns include dividends. Shares and per-share fees are
then on the adjusted basis too (a small error on old dates, stated in the result's assumptions).
"""
from __future__ import annotations

import csv
from bisect import bisect_right
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .events import CLOSE_TIME, OPEN_TIME, LookAheadError, ts

ROOT = Path(__file__).resolve().parents[2]
OPEN_FIELDS = ("open",)
CLOSE_FIELDS = ("high", "low", "close", "volume")
FIELDS = OPEN_FIELDS + CLOSE_FIELDS


def field_time(day: str, fld: str) -> str:
    if fld in OPEN_FIELDS:
        return ts(day, OPEN_TIME)
    if fld in CLOSE_FIELDS:
        return ts(day, CLOSE_TIME)
    raise KeyError(f"unknown bar field {fld!r} (known: {FIELDS})")


class Bars:
    """{symbol: {date: {"open", "high", "low", "close", "volume" (optional)}}} plus the trading calendar."""

    def __init__(self, bars: Dict[str, Dict[str, dict]], calendar: Optional[List[str]] = None):
        self.bars = {s: dict(sorted(ser.items())) for s, ser in bars.items()}
        for s, ser in self.bars.items():
            for d, b in ser.items():
                if b.get("close") is None or b.get("open") is None:
                    raise ValueError(f"{s} {d}: a bar needs at least open and close")
        self.calendar = sorted(calendar) if calendar else sorted({d for ser in self.bars.values() for d in ser})
        self._dates = {s: list(ser) for s, ser in self.bars.items()}

    def symbols(self) -> List[str]:
        return sorted(self.bars)

    def get(self, sym: str, day: str) -> Optional[dict]:
        return self.bars.get(sym, {}).get(day)

    def cut(self, day: str) -> "Bars":
        """What was known at the close of `day` (whole bars up to and including it)."""
        return Bars({s: {d: b for d, b in ser.items() if d <= day} for s, ser in self.bars.items()},
                    [d for d in self.calendar if d <= day])

    def dates_until(self, sym: str, day: str) -> List[str]:
        ds = self._dates.get(sym, [])
        return ds[:bisect_right(ds, day)]


class View:
    """What a strategy may see at the engine's current time."""

    def __init__(self, bars: Bars, side: Dict[str, List[dict]], clock):
        self.__bars = bars
        self.__side = side
        self.__clock = clock

    @property
    def now(self) -> str:
        return self.__clock()

    @property
    def today(self) -> str:
        return self.__clock()[:10]

    @property
    def phase(self) -> str:
        """"open" right after the opening auction, "close" after the closing auction."""
        return "open" if self.__clock()[11:] < CLOSE_TIME else "close"

    def symbols(self) -> List[str]:
        return self.__bars.symbols()

    def get(self, sym: str, day: str, fld: str = "close"):
        """One field of one bar; LookAheadError if it was not known yet."""
        t = field_time(day, fld)
        if t > self.now:
            raise LookAheadError(f"{sym} {fld} of {day} is known at {t}; the time is {self.now}")
        b = self.__bars.get(sym, day)
        return None if b is None else b.get(fld)

    def bar(self, sym: str, day: str) -> Optional[dict]:
        """The fields of a bar known now (today's bar at the open has only its open). A future day raises."""
        if day > self.today:
            raise LookAheadError(f"{sym} bar of {day} asked for on {self.now}")
        b = self.__bars.get(sym, day)
        if b is None:
            return None
        return {k: v for k, v in b.items() if k in FIELDS and field_time(day, k) <= self.now}

    def history(self, sym: str, fld: str = "close", n: Optional[int] = None) -> List[float]:
        """The values of `fld` known now, oldest first (today's close is not there at the open)."""
        ds = self.__bars.dates_until(sym, self.today)
        if ds and ds[-1] == self.today and field_time(self.today, fld) > self.now:
            ds = ds[:-1]
        if n is not None:
            ds = ds[-n:]
        ser = self.__bars.bars.get(sym, {})
        return [ser[d].get(fld) for d in ds]

    def dates(self, sym: str, n: Optional[int] = None) -> List[str]:
        ds = self.__bars.dates_until(sym, self.today)
        return ds[-n:] if n is not None else ds

    def price(self, sym: str) -> Optional[float]:
        """The latest price known now: today's open at the open, today's close at the close, else the last close."""
        b = self.__bars.get(sym, self.today)
        if b is not None:
            return b["open"] if self.phase == "open" else b["close"]
        h = self.history(sym, "close", 1)
        return h[-1] if h else None

    def known(self, name: str) -> List[dict]:
        """Side-data records whose known_at is at or before now."""
        return [r for r in self.__side.get(name, []) if r["known_at"] <= self.now]


def side_cut(side: Dict[str, List[dict]], day: str) -> Dict[str, List[dict]]:
    end = ts(day, "23:59")
    return {k: [r for r in v if r["known_at"] <= end] for k, v in side.items()}


def check_side(side: Dict[str, Iterable[dict]]) -> Dict[str, List[dict]]:
    out = {}
    for k, rows in (side or {}).items():
        rows = list(rows)
        for r in rows:
            t = r.get("known_at")
            if not isinstance(t, str) or len(t) < 16 or t[4] != "-" or t[10] != " ":
                raise ValueError(f"side data {k!r}: every record needs known_at 'YYYY-MM-DD HH:MM' (New York), got {t!r}")
        out[k] = sorted(rows, key=lambda r: r["known_at"])
    return out


def load_ohlcv(path, symbols: Optional[Iterable[str]] = None, start: str = "0000", end: str = "9999") -> Dict[str, Dict[str, dict]]:
    """Read a CSV with symbol,date,open,high,low,close[,adjclose][,volume]. Open, high, low and close are put on the
    adjclose basis when adjclose is present. Rows with a missing or non-positive price are skipped, never filled."""
    want = set(symbols) if symbols else None
    ohl_adjusted = path_is_loop(path)
    out: Dict[str, Dict[str, dict]] = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            s, d = r["symbol"], r["date"]
            if (want and s not in want) or not (start <= d <= end):
                continue
            try:
                o, h, lo, c = (float(r[k]) for k in ("open", "high", "low", "close"))
            except (TypeError, ValueError, KeyError):
                continue
            if min(o, h, lo, c) <= 0:
                continue
            if r.get("adjclose"):
                try:
                    a = float(r["adjclose"])
                except (TypeError, ValueError):
                    a = None
                if a and a > 0:
                    # data/loop/prices.csv already has open/high/low on the adjusted basis (only close is raw)
                    k = 1.0 if ohl_adjusted else a / c
                    o, h, lo, c = o * k, h * k, lo * k, a
            b = {"open": o, "high": max(h, o, c), "low": min(lo, o, c), "close": c}
            if r.get("volume"):
                try:
                    b["volume"] = float(r["volume"])
                except ValueError:
                    pass
            out.setdefault(s, {})[d] = b
    return out


def path_is_loop(path) -> bool:
    return Path(path).resolve() == (ROOT / "data" / "loop" / "prices.csv").resolve()
