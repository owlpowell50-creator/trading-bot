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
LOOP_PRICES = ROOT / "data" / "loop" / "prices.csv"   # OHLC of the hunt's ETFs (tools/loop/fetch.py, GitHub job)

# The window rules (owner's decisions and the evidence bar), in one place.
START = "2007-07-02"          # first day every ETF of the multi-asset universe (and the cash ETF BIL) has prices
LAST_USABLE = "2025-11-28"    # Oliver, 9 Dec 2026: Dec 2025 - Dec 2026 is replay-and-learn only; no rule is selected on it
CASH = "BIL"
BENCHMARK = "SPY"
RISKY = ("SPY", "QQQ", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")
MULTI_ASSET = ("SPY", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")    # QQQ is left out: its file stops on 2026-11-11
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")          # the nine original SPDRs (Dec 1998)
COUNTRIES = ("EWJ", "EWG", "EWU", "EWC", "EWA", "EWH", "EWS", "EWW", "EWQ", "EWL", "EWP", "EWI", "EWN", "EWD",
             "EWZ", "EWT", "EWY", "EEM")                                           # single-country iShares (1996-2003)
# Every US-listed ETF the library strategies may hold (all in the paper accounts' reach). Index levels (^VIX, ^VIX3M)
# and the open/high/low pseudo-series are signals only and are never held.
TRADABLE = tuple(dict.fromkeys(RISKY + SECTORS + COUNTRIES + (
    "DIA", "IWM", "MDY", "RSP", "IWD", "IWF", "IWN", "IWO", "SHY", "AGG", "LQD", "HYG", "TIP", "SLV", "USO", "DBA",
    "UUP", "FXE", "FXY", "MTUM", "USMV", "QUAL", "VLUE", "SPLV")))


STOCK_PRICES = ROOT / "data" / "statarb" / "closes.csv.gz"     # S&P 500 stocks, daily adjusted closes since 2006
MEMBERSHIP = ROOT / "data" / "statarb" / "membership.csv"      # S&P 500 membership spells (ticker, start, end)


@lru_cache(maxsize=1)
def stocks() -> tuple:
    """Tickers in the stock price file (S&P 500 members past and present that still have a price history)."""
    import gzip
    if not STOCK_PRICES.exists():
        return ()
    with gzip.open(STOCK_PRICES, "rt") as f:
        head = next(csv.reader(f))
    return tuple(t for t in head[1:] if t not in TRADABLE and t != CASH)


@lru_cache(maxsize=1)
def membership() -> Dict[str, List[tuple]]:
    """ticker -> [(start, end or '9999-12-31')]: who was in the S&P 500 on a date (point in time)."""
    out: Dict[str, List[tuple]] = {}
    if MEMBERSHIP.exists():
        with open(MEMBERSHIP) as f:
            for r in csv.DictReader(f):
                out.setdefault(r["ticker"], []).append((r["start"], r["end"] or "9999-12-31"))
    return out


def member(ticker: str, day: str) -> bool:
    return any(a <= day <= b for a, b in membership().get(ticker, ()))


@lru_cache(maxsize=4)
def _load(path: str) -> Dict[str, Dict[str, float]]:
    """{symbol: {date: adjusted close}}. For data/history.csv the hunt's OHLC file is merged in: symbols that
    history.csv lacks come from data/loop/prices.csv, and every symbol there also gets pseudo-series SYMBOL.open,
    SYMBOL.high, SYMBOL.low and SYMBOL.close on the file's own adjusted basis (signals only; never held). history.csv wins where both have a
    symbol, so earlier results are reproduced exactly."""
    out: Dict[str, Dict[str, float]] = {}
    _read(path, out, ohlc=False)
    if Path(path) == HISTORY and LOOP_PRICES.exists():
        extra: Dict[str, Dict[str, float]] = {}
        _read(str(LOOP_PRICES), extra, ohlc=True)
        for s, ser in extra.items():
            if s not in out:
                out[s] = ser
    if Path(path) == HISTORY and STOCK_PRICES.exists():
        import gzip
        with gzip.open(STOCK_PRICES, "rt") as f:            # wide file: date, then one column per ticker
            rd = csv.reader(f)
            head = next(rd)
            cols = [(k, t) for k, t in enumerate(head) if k and t not in out]
            for row in rd:
                d = row[0]
                for k, t in cols:
                    v = row[k] if k < len(row) else ""
                    if v:
                        try:
                            x = float(v)
                        except ValueError:
                            continue
                        if x > 0:
                            out.setdefault(t, {})[d] = x
    if Path(path) == HISTORY and UNIVERSE.exists():
        uni: Dict[str, Dict[str, float]] = {}
        _read(str(UNIVERSE), uni, ohlc=False)                # signals such as ^TNX, CL=F (never held: not TRADABLE)
        for s, ser in uni.items():
            if s not in out:
                out[s] = ser
    return out


def _read(path: str, out: Dict[str, Dict[str, float]], ohlc: bool) -> None:
    with open(path) as f:
        for r in csv.DictReader(f):
            v = r.get("adjclose") or r.get("close")
            try:
                x = float(v)
            except (TypeError, ValueError):
                continue
            if x <= 0:
                continue
            out.setdefault(r["symbol"], {})[r["date"]] = x
            if ohlc:
                out.setdefault(f"{r['symbol']}.close", {})[r["date"]] = x
                for k in ("open", "high", "low"):
                    try:
                        y = float(r.get(k) or "")
                    except ValueError:
                        continue
                    if y > 0:
                        out.setdefault(f"{r['symbol']}.{k}", {})[r["date"]] = y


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
    out = [{"path": "data/history.csv", "what": "daily adjusted closes of the ETFs and the cash ETF BIL"}]
    if LOOP_PRICES.exists():
        out.append({"path": "data/loop/prices.csv", "what": "daily adjusted OHLC of the hunt's ETFs and VIX indexes"})
    if STOCK_PRICES.exists():
        out.append({"path": "data/statarb/closes.csv.gz", "what": "daily adjusted closes of S&P 500 stocks (stock ideas)"})
        out.append({"path": "data/statarb/membership.csv", "what": "S&P 500 membership spells (point in time)"})
    if (ROOT / "data" / "loop" / "sec_facts.csv.gz").exists():
        out.append({"path": "data/loop/sec_facts.csv.gz", "what": "first-filed SEC company facts (stock ideas)"})
    out.append({"path": "data/universe.csv", "what": "signal-only series (yields, oil, FX) for the hunt's rules"})
    return out
