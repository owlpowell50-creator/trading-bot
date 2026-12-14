"""Daily prices for the pairs study (data/pairs/prices.csv, written by the GitHub job in tools/pairs/fetch.py).
Standard library; read-only; no network.

Every series is on SPY's calendar. A missing day carries the last close forward at most MAX_GAP days (a trading halt),
never backward; before a stock's first price it is None. Liquidity inputs are known before the decision: adv is the
median daily dollar volume (unadjusted close x volume) of the PREVIOUS calendar month, sigma the standard deviation of
the last 60 daily returns.
"""
from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from tools.loop import data as LD

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "pairs" / "prices.csv"
SHORTING = ROOT / "data" / "pairs" / "shorting.json"
START = LD.START                  # 2007-07-02, the research loop's first day (BIL has prices)
LAST_USABLE = LD.LAST_USABLE      # 2025-11-28: Dec 2025 onward is replay only (owner, 9 Dec 2026)
MAX_GAP = 5


@lru_cache(maxsize=2)
def _raw(path: str) -> Dict[str, Dict[str, tuple]]:
    out: Dict[str, Dict[str, tuple]] = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            try:
                a, c = float(r["adjclose"]), float(r["close"])
                v = float(r.get("volume") or 0)
            except (TypeError, ValueError):
                continue
            if a > 0 and c > 0:
                out.setdefault(r["symbol"], {})[r["date"]] = (a, c, v)
    return out


def load(symbols: List[str], start: str = START, end: str = LAST_USABLE, path: Path = PRICES) -> dict:
    """{"days", "logp" {sym: [log adj close]}, "ret" {sym: [daily return]}, "adv" {sym: [$]}, "sigma" {sym: [sd]},
    "missing" [symbols with no data in the window]}."""
    raw = _raw(str(path))
    days = sorted(d for d in raw["SPY"] if start <= d <= end)
    out = {"days": days, "logp": {}, "ret": {}, "adv": {}, "sigma": {}, "missing": []}
    for s in symbols:
        ser = raw.get(s, {})
        if not any(start <= d <= end for d in ser):
            out["missing"].append(s)
            continue
        adj: List[Optional[float]] = []
        dv_by_month: Dict[str, List[float]] = {}
        last, gap = None, 0
        for d in days:
            if d in ser:
                last, gap = ser[d], 0
                dv_by_month.setdefault(d[:7], []).append(ser[d][1] * ser[d][2])
            else:
                gap += 1
                if gap > MAX_GAP:
                    last = None
            adj.append(last[0] if last else None)
        out["logp"][s] = [math.log(a) if a else None for a in adj]
        r = [None] + [(b / a - 1.0) if (a and b) else None for a, b in zip(adj, adj[1:])]
        out["ret"][s] = r
        med = {m: _median(v) for m, v in dv_by_month.items() if v}
        out["adv"][s] = [med.get(_prev_month(d)) for d in days]
        out["sigma"][s] = _rolling_sd(r, 60)
    return out


def _median(v: List[float]) -> float:
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def _prev_month(d: str) -> str:
    y, m = int(d[:4]), int(d[5:7])
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def _rolling_sd(r: List[Optional[float]], n: int) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(r)
    q: List[float] = []
    s = ss = 0.0
    for i, x in enumerate(r):
        if x is None:
            q, s, ss = [], 0.0, 0.0
            continue
        q.append(x)
        s += x
        ss += x * x
        if len(q) > n:
            y = q.pop(0)
            s -= y
            ss -= y * y
        if len(q) == n:
            out[i] = math.sqrt(max(ss - s * s / n, 0.0) / (n - 1))
    return out


def shorting() -> dict:
    import json
    if not SHORTING.exists():
        return {}
    return json.loads(SHORTING.read_text()).get("assets", {})
