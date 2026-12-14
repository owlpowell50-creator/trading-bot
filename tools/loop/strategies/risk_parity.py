"""Unlevered risk parity across asset classes (inverse-volatility weights; Asness, Frazzini & Pedersen 2012)."""
from __future__ import annotations

from .base import apply_filters, month_ends, vol

ID = "risk_parity"
LIBRARY_ID = "AFP2012-RP"
UNIVERSE = ("SPY", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")
PARAMS = {"vol_days": 63, "rebalance_months": 1}
GRID = {"vol_days": [21, 63, 126, 252], "rebalance_months": [1, 3]}
RULES = ("Every {rebalance_months} month(s), at the month's last close, weight each of SPY, EFA, IEF, TLT, GLD, DBC and "
         "VNQ by the inverse of its annualised volatility over the last {vol_days} trading days, scaled to add up to "
         "100%. Deviation from the paper: the paper levers the risk-parity portfolio to the market's volatility; our "
         "accounts do not borrow, so it is held unlevered.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    out = []
    for i, d in enumerate(days):
        if not me[i]:
            out.append(None)
            continue
        if (int(d[5:7]) % int(p["rebalance_months"])) != 0:
            out.append(None)
            continue
        inv = {}
        for s in UNIVERSE:
            v = vol(closes[s], i, int(p["vol_days"]))
            if v:
                inv[s] = 1.0 / v
        tot = sum(inv.values())
        w = {s: x / tot for s, x in inv.items()} if tot else {}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
