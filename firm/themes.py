"""Theme baskets (family QF-THEME-1), Oliver's ideas of 9 Dec 2026, registered before any test.

Each basket is picked TODAY from what is known today, so any backtest is flattered by hindsight: the list leans to
companies that became famous because their shares rose. The backtest is therefore only a sanity check; the honest test
is the shadow record from 9 Dec 2026 on, which the weekly research run keeps adding to (state/firm/equities.json).
Private companies cannot be bought: The Boring Company, Neuralink, Blue Origin and OpenAI are private; Anthropic has filed
to list but had not been confirmed trading when this was written. SpaceX (with xAI) trades as SPCX since 12 Jun 2026 and
Firefly as FLY since Aug 2025; a name only enters a basket once it has a month of prices (no look-ahead on listings).
Rule for every basket: equal weight, rebalanced at the last close of each month, 10 bps cost per unit of turnover.
"""
from __future__ import annotations

import bisect
from datetime import date
from typing import Dict

from . import equities, research

FAMILY_ID = "QF-THEME-1"
BASKETS = {
    # Tesla and SpaceX/xAI, plus listed suppliers and partners with a documented link
    "T1-musk-ecosystem": ["TSLA", "SPCX", "ALB", "SQM", "ON", "NXPI", "STM", "HWM", "ATI", "SATS", "TMUS", "DELL", "SMCI", "NVDA"],
    # AI chips and compute, the listed partners of OpenAI and Anthropic, and the power producers selling to data centers
    "T2-ai-compute-power": ["NVDA", "TSM", "ASML", "AMZN", "ORCL", "GOOGL", "MSFT", "AVGO", "AMD", "MU", "CRWV",
                           "CEG", "VST", "TLN", "NRG", "D"],
    # US grid upgrade: equipment makers, the contractors who build it, and the largest transmission owners
    "T4-us-grid": ["ETN", "GEV", "HUBB", "PWR", "MYRG", "MTZ", "PRIM", "VRT", "NVT", "AEP", "NEE"],
    # Space: launch, satellites and companies directly tied to SpaceX
    "T5-space": ["SPCX", "FLY", "RKLB", "ASTS", "PL", "LUNR", "RDW", "SATS", "IRDM", "VSAT", "BKSY"],
}
BASKETS["T3-musk-plus-ai"] = sorted(set(BASKETS["T1-musk-ecosystem"]) | set(BASKETS["T2-ai-compute-power"]))
FAMILY = {k: f"Equal weight, monthly, names listed at the time: {', '.join(v)}." for k, v in sorted(BASKETS.items())}
# Tickers whose earlier history belongs to a different company (data fix, not a rule change): FLY was Fly Leasing until 2021.
LISTED_FROM = {"FLY": "2025-08-07"}
ALL = sorted({s for v in BASKETS.values() for s in v} | {"QQQ"})


def run(px: Dict[str, Dict[str, float]], register: bool = True, pool_srs=None) -> dict:
    days = sorted(px["SPY"])
    ends = equities.month_ends(days)
    if ends and days[-1][:7] == date.today().isoformat()[:7]:
        ends = ends[:-1]
    reg = equities._register(fid=FAMILY_ID, fam=FAMILY) if register else {"family": FAMILY_ID, "trials": len(FAMILY)}
    px = {s: ({d: v for d, v in ser.items() if d >= LISTED_FROM[s]} if s in LISTED_FROM else ser) for s, ser in px.items()}
    px = {s: ser for s, ser in px.items() if ser}
    sd = {s: sorted(v) for s, v in px.items()}

    def close(s, d):
        if s not in px:
            return None
        j = bisect.bisect_right(sd[s], d) - 1
        return px[s][sd[s][j]] if j >= 0 else None

    books = {k: [] for k in FAMILY}
    prev = {k: {} for k in FAMILY}
    changes = {k: 0 for k in FAMILY}
    hold = {k: [] for k in FAMILY}
    rf, spyr, qqq, dates = [], [], [], []
    for i in range(1, len(ends) - 1):
        d, nxt, last = ends[i], ends[i + 1], ends[i - 1]
        fwd = lambda s: ((close(s, nxt) / close(s, d) - 1) if close(s, d) and close(s, nxt) else 0.0)  # noqa: E731
        for k in FAMILY:
            live = [s for s in BASKETS[k] if s in px and sd[s][0] <= last]
            w = {s: 1 / len(live) for s in live} if live else {"BIL": 1.0}
            turn = sum(abs(w.get(s, 0) - prev[k].get(s, 0)) for s in set(w) | set(prev[k]))
            if set(w) != set(prev[k]):
                changes[k] += 1
            books[k].append(sum(x * fwd(s) for s, x in w.items()) - equities.COST * turn)
            prev[k], hold[k] = w, sorted(w)
        rf.append(fwd("BIL"))
        spyr.append(fwd("SPY"))
        qqq.append(fwd("QQQ"))
        dates.append(nxt)
    extra = len(research.FAMILY) + len(equities.FAMILY) + len(equities.SECTOR_FAMILY) + 1 + 1 + 13 + len(FAMILY)
    allb = dict(books)
    allb["SPY"], allb["QQQ"] = spyr, qqq
    res = equities._score(allb, FAMILY, rf, dates, extra, changes, hold, spyr, pool_srs)
    return {"family": reg["family"], "trials": reg["trials"], "data_through": dates[-1] if dates else None, "results": res,
            "passed": [k for k in FAMILY if res.get(k, {}).get("gate") == "PASS"]}
