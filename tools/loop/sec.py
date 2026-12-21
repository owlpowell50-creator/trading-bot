"""Point-in-time SEC facts for the stock strategies (data/loop/sec_facts.csv.gz, written by secfetch.py in GitHub).

Every value carries the date it was first filed; the helpers below only ever return values filed STRICTLY BEFORE the
day asked about (a filing during day d is used from day d+1), so a back-test cannot see a number before the public could.
"""
from __future__ import annotations

import csv
import gzip
from bisect import bisect_left
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]
FACTS = ROOT / "data" / "loop" / "sec_facts.csv.gz"
REV = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")
COST = ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold")


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


@lru_cache(maxsize=1)
def facts() -> Dict[str, Dict[str, List[tuple]]]:
    """ticker -> concept -> [(filed, start, end, val, form)] sorted by filed."""
    out: Dict[str, Dict[str, List[tuple]]] = {}
    if not FACTS.exists():
        return out
    with gzip.open(FACTS, "rt") as f:
        for r in csv.DictReader(f):
            try:
                v = float(r["val"])
            except ValueError:
                continue
            out.setdefault(r["ticker"], {}).setdefault(r["concept"], []).append((r["filed"], r["start"], r["end"], v, r["form"]))
    for t in out.values():
        for c in t.values():
            c.sort()
    return out


def _known(rows: List[tuple], day: str) -> List[tuple]:
    k = bisect_left(rows, (day,))                      # filed < day
    return rows[:k]


def annual(ticker: str, concepts: Tuple[str, ...], day: str, flow: bool) -> List[Tuple[str, float]]:
    """[(fiscal year end, value)] from 10-K filings filed before `day`, newest last; flows need a 330-400 day period."""
    best: Dict[str, float] = {}
    tf = facts().get(ticker) or {}
    for c in concepts:
        for filed, s, e, v, form in _known(tf.get(c, []), day):
            if not form.startswith("10-K"):
                continue
            if flow and (not s or not 330 <= _days(s, e) <= 400):
                continue
            if not flow and s:
                continue
            best.setdefault(e, v)                        # the first concept in `concepts` order wins for a year
    return sorted(best.items())


def asset_growth(ticker: str, day: str) -> Optional[float]:
    a = annual(ticker, ("Assets",), day, flow=False)
    if len(a) < 2 or a[-2][1] <= 0 or _days(a[-2][0], a[-1][0]) > 400 or _days(a[-1][0], day) > 550:
        return None
    return a[-1][1] / a[-2][1] - 1.0


def gross_profitability(ticker: str, day: str) -> Optional[float]:
    a = annual(ticker, ("Assets",), day, flow=False)
    if not a or a[-1][1] <= 0 or _days(a[-1][0], day) > 550:
        return None
    end = a[-1][0]
    gp = dict(annual(ticker, ("GrossProfit",), day, flow=True))
    if end in gp:
        return gp[end] / a[-1][1]
    rev, cost = dict(annual(ticker, REV, day, flow=True)), dict(annual(ticker, COST, day, flow=True))
    if end in rev and end in cost:
        return (rev[end] - cost[end]) / a[-1][1]
    return None


@lru_cache(maxsize=1)
def quarterly_eps() -> Dict[str, List[Tuple[str, str, float]]]:
    """ticker -> [(filed, period end, diluted EPS of that quarter)] for 3-month periods, first filing only."""
    out: Dict[str, List[Tuple[str, str, float]]] = {}
    for t, tf in facts().items():
        rows = {}
        for c in ("EarningsPerShareDiluted", "EarningsPerShareBasic"):
            for filed, s, e, v, form in tf.get(c, []):
                if s and 80 <= _days(s, e) <= 100 and e not in rows:
                    rows[e] = (filed, e, v)
        out[t] = sorted(rows.values())
    return out


def surprises(ticker: str) -> List[Tuple[str, float]]:
    """[(filed, SUE)]: seasonal random-walk surprise (EPS minus EPS four quarters earlier) over the standard deviation
    of the previous 8 such changes; only quarters whose own and comparison values are known when filed."""
    q = sorted(quarterly_eps().get(ticker, []), key=lambda x: x[1])
    by_end = {e: (f, v) for f, e, v in q}
    ends = [e for _, e, _ in q]
    chg: List[Tuple[str, str, float]] = []
    for e in ends:
        f, v = by_end[e]
        prev = [x for x in ends if 340 <= _days(x, e) <= 390]
        if prev and by_end[prev[0]][0] < f:
            chg.append((f, e, v - by_end[prev[0]][1]))
    out = []
    for k, (f, e, d) in enumerate(chg):
        hist = [x[2] for x in chg[max(0, k - 8):k] if x[0] < f]
        if len(hist) < 4:
            continue
        m = sum(hist) / len(hist)
        sd = (sum((x - m) ** 2 for x in hist) / (len(hist) - 1)) ** 0.5
        if sd > 0:
            out.append((f, d / sd))
    return sorted(out)
