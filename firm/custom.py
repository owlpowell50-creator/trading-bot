"""The firm's own strategy (family QF-CUSTOM-1), designed on 9 Dec 2026 at the owner's request.

Built only from ideas with long evidence behind them, with textbook settings and nothing tuned:
  * trend following: hold an asset only while its price is above its 10-month average (Faber 2007);
  * risk-based weighting: size each asset by the inverse of its 63-day volatility, so calm assets get more money and
    no single wild one dominates (risk parity, low-volatility evidence);
  * diversification: the 11 SPDR sector ETFs plus Treasuries (IEF, TLT) and gold (GLD), which tend to move differently.
One rule, registered (rules + settings hashed into state/firm/registry.jsonl) before the first backtest, so it counts as
exactly one more trial. Any later change needs a new family id. Research only: it places no orders, and putting it on a
paper account needs the owner's separate written yes.
"""
from __future__ import annotations

import bisect
import math
from datetime import date
from typing import Dict, List

from . import equities, research

FAMILY_ID = "QF-CUSTOM-1"
ASSETS = equities.SECTORS + ["IEF", "TLT", "GLD"]
SMA_MONTHS = 10
VOL_DAYS = 63
FAMILY = {
    "C1-trend-riskparity": (
        "Monthly, at the last close of the month: every asset in the 11 SPDR sector ETFs plus IEF, TLT and GLD with 12 "
        "months of history gets a weight proportional to 1 / its 63-day volatility (weights sum to 100%); an asset whose "
        "close is not above its 10-month average hands its weight to BIL (cash). 10 bps cost per unit of turnover."),
}


def run(px: Dict[str, Dict[str, float]], register: bool = True, pool_srs: List[float] = None) -> dict:
    spy = px.get("SPY") or {}
    days = sorted(spy)
    ends = equities.month_ends(days)
    if ends and days and days[-1][:7] == date.today().isoformat()[:7]:
        ends = ends[:-1]
    reg = (equities._register(fid=FAMILY_ID, fam=FAMILY) if register else {"family": FAMILY_ID, "trials": len(FAMILY)})
    sdays = {s: sorted(v) for s, v in px.items()}

    def close(s, d):
        if s not in px:
            return None
        j = bisect.bisect_right(sdays[s], d) - 1
        return px[s][sdays[s][j]] if j >= 0 else None

    def vol(s, d):
        j = bisect.bisect_right(sdays[s], d)
        if j < VOL_DAYS + 1:
            return None
        c = [px[s][x] for x in sdays[s][j - VOL_DAYS - 1:j]]
        r = [c[i + 1] / c[i] - 1 for i in range(VOL_DAYS)]
        m = sum(r) / VOL_DAYS
        return math.sqrt(sum((x - m) ** 2 for x in r) / (VOL_DAYS - 1))

    k = "C1-trend-riskparity"
    book, rf, spyr, dates, prev, changes, hold = [], [], [], [], {}, 0, []
    for i in range(12, len(ends) - 1):
        d, nxt = ends[i], ends[i + 1]
        live = [s for s in ASSETS if s in px and sdays[s][0] <= ends[i - 12] and vol(s, d)]
        inv = {s: 1 / vol(s, d) for s in live}
        tot = sum(inv.values()) or 1.0
        w: Dict[str, float] = {}
        for s in live:
            sma = [close(s, e) for e in ends[i - SMA_MONTHS + 1:i + 1]]
            on = None not in sma and close(s, d) > sum(sma) / len(sma)
            t = s if on else "BIL"
            w[t] = w.get(t, 0.0) + inv[s] / tot
        if not w:
            w = {"BIL": 1.0}
        fwd = lambda s: ((close(s, nxt) / close(s, d) - 1) if close(s, d) and close(s, nxt) else 0.0)  # noqa: E731
        turn = sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev))
        if set(w) != set(prev):
            changes += 1
        book.append(sum(wt * fwd(s) for s, wt in w.items()) - equities.COST * turn)
        rf.append(fwd("BIL"))
        spyr.append(fwd("SPY"))
        dates.append(nxt)
        prev, hold = w, sorted(w, key=lambda s: -w[s])
    if not dates:
        return {"family": reg["family"], "trials": reg["trials"], "results": {}, "passed": []}
    extra = len(research.FAMILY) + len(equities.FAMILY) + len(equities.SECTOR_FAMILY) + len(FAMILY)
    res = equities._score({k: book, "SPY": spyr}, FAMILY, rf, dates, extra, {k: changes}, {k: hold}, spyr, pool_srs)
    if k in res:
        res[k]["weights_now"] = {s: round(v, 3) for s, v in sorted(prev.items(), key=lambda x: -x[1])}
    return {"family": reg["family"], "trials": reg["trials"], "data_through": dates[-1], "results": res,
            "passed": [x for x in FAMILY if res.get(x, {}).get("gate") == "PASS"]}
