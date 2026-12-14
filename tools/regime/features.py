"""The six regime features, one row per SPY trading day, each computed from closes up to and including that day.

    ret      SPY 21-day log return                                              returns
    vol      log of SPY's 21-day realised volatility (annualised)               volatility
    trend    log of SPY's close over its 200-day average                       trend
    breadth  share of the nine sector SPDRs above their own 200-day average      breadth
    credit   HYG minus IEF 63-day log return: high-yield bonds against          credit spreads (ETF proxy: when the
             Treasuries of similar duration                                     spread widens, HYG lags IEF)
    vix_ts   log of VIX over VIX3M: above 0 = the curve is inverted (stress)     VIX term structure

Sources: data/history.csv merged with data/loop/prices.csv (tools.loop.data), plus data/regime/recent.csv, the last
months of the same symbols refreshed by the regime workflow (newer files win only for days the older ones lack).
A missing close is carried forward from the last known one, never backward. A day without all six features has no
row. Standard library plus numpy.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RECENT = ROOT / "data" / "regime" / "recent.csv"

NAMES = ("ret", "vol", "trend", "breadth", "credit", "vix_ts")
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
SYMBOLS = ("SPY", "HYG", "IEF", "^VIX", "^VIX3M") + SECTORS
PLAIN = {"ret": "S&P 500 one-month return", "vol": "S&P 500 one-month volatility", "trend": "S&P 500 vs its 200-day average",
         "breadth": "sectors above their 200-day average", "credit": "high-yield bonds vs Treasuries, 3 months",
         "vix_ts": "VIX vs 3-month VIX"}


def load_closes(recent: Optional[Path] = RECENT) -> Dict[str, Dict[str, float]]:
    """{symbol: {date: adjusted close}} for SYMBOLS from the repository's files."""
    from tools.loop import data as D
    allp = D._load(str(D.HISTORY))
    out = {s: dict(allp.get(s, {})) for s in SYMBOLS}
    if recent and Path(recent).exists():
        fresh: Dict[str, Dict[str, float]] = {}
        with open(recent) as f:
            for r in csv.DictReader(f):
                try:
                    x = float(r.get("adjclose") or r.get("close"))
                except (TypeError, ValueError):
                    continue
                if r.get("symbol") in out and x > 0:
                    fresh.setdefault(r["symbol"], {})[r["date"]] = x
        for s, ser in fresh.items():
            out[s] = splice(out[s], ser)
    return out


def splice(old: Dict[str, float], new: Dict[str, float]) -> Dict[str, float]:
    """The fresh download wins on its own days; older days come from the files, rescaled at the first shared day so a
    dividend adjusted after the files were written does not show up as a jump at the seam."""
    if not new:
        return dict(old)
    shared = sorted(set(old) & set(new))
    k = new[shared[0]] / old[shared[0]] if shared else 1.0
    first = min(new)
    out = {d: v * k for d, v in old.items() if d < first}
    out.update(new)
    return out


def _carry(ser: Dict[str, float], days: List[str]) -> np.ndarray:
    last, col = np.nan, []
    for d in days:
        v = ser.get(d)
        if v is not None:
            last = v
        col.append(last)
    return np.array(col, dtype=float)


def _sma(x: np.ndarray, n: int) -> np.ndarray:
    """Simple moving average; days before the series starts stay NaN (carried closes have no gaps after the start)."""
    out = np.full(len(x), np.nan)
    ok = np.flatnonzero(np.isfinite(x))
    if not len(ok):
        return out
    f = ok[0]
    y = x[f:]
    if len(y) < n:
        return out
    c = np.cumsum(np.insert(y, 0, 0.0))
    out[f + n - 1:] = (c[n:] - c[:-n]) / n
    return out


def build(closes: Dict[str, Dict[str, float]], end: Optional[str] = None) -> dict:
    """{"dates": [...], "X": array (days x 6), "names": NAMES}: only days where all six features exist."""
    days = sorted(d for d in closes["SPY"] if end is None or d <= end)
    spy = _carry(closes["SPY"], days)
    lr = np.diff(np.log(spy), prepend=np.nan)
    n = len(days)
    ret = np.full(n, np.nan)
    ret[21:] = np.log(spy[21:] / spy[:-21])
    vol = np.full(n, np.nan)
    for i in range(21, n):
        w = lr[i - 20:i + 1]
        vol[i] = np.std(w, ddof=1) * math.sqrt(252)
    with np.errstate(divide="ignore", invalid="ignore"):
        vol = np.log(vol)
        trend = np.log(spy / _sma(spy, 200))
    above = []
    for s in SECTORS:
        c = _carry(closes[s], days)
        m = _sma(c, 200)
        above.append(np.where(np.isnan(m) | np.isnan(c), np.nan, (c > m).astype(float)))
    breadth = np.mean(np.vstack(above), axis=0)
    hyg, ief = _carry(closes["HYG"], days), _carry(closes["IEF"], days)
    credit = np.full(n, np.nan)
    credit[63:] = np.log(hyg[63:] / hyg[:-63]) - np.log(ief[63:] / ief[:-63])
    with np.errstate(divide="ignore", invalid="ignore"):
        vix_ts = np.log(_carry(closes["^VIX"], days) / _carry(closes["^VIX3M"], days))
    X = np.column_stack([ret, vol, trend, breadth, credit, vix_ts])
    ok = np.all(np.isfinite(X), axis=1)
    return {"dates": [d for d, k in zip(days, ok) if k], "X": X[ok], "names": NAMES}


def describe(row) -> Dict[str, float]:
    """A feature row in readable units (percentages, VIX ratio)."""
    r = dict(zip(NAMES, [float(x) for x in row]))
    return {"spy_1m_return_pct": round(100 * (math.exp(r["ret"]) - 1), 2),
            "spy_1m_volatility_pct": round(100 * math.exp(r["vol"]), 1),
            "spy_vs_200d_pct": round(100 * (math.exp(r["trend"]) - 1), 2),
            "sectors_above_200d_pct": round(100 * r["breadth"], 0),
            "hyg_minus_ief_3m_pct": round(100 * r["credit"], 2),
            "vix_over_vix3m": round(math.exp(r["vix_ts"]), 3)}
