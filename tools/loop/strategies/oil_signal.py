"""Oil predicts stocks: step out of SPY for a month after a large rise in oil (Driesprong, Jacobsen & Maat 2008)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends, ret_over

ID = "oil_signal"
LIBRARY_ID = "DJM2008-OIL"
UNIVERSE = ("SPY",)
SIGNALS = ("CL=F",)
PARAMS = {"lookback_months": 1, "threshold": 0.10}
GRID = {"lookback_months": [1, 2, 3], "threshold": [0.0, 0.05, 0.10, 0.20]}
RULES = ("At each month's last close: if the front-month WTI crude future (CL=F) rose more than {threshold} over the "
         "last {lookback_months} months, hold cash (BIL) for the next month; otherwise hold SPY. Deviation from the "
         "source: the paper regresses next-month returns on last month's oil change; this is the sign-and-threshold "
         "version, long or cash.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        r = ret_over(closes["CL=F"], i, n)
        w = {} if (r is None or r > float(p["threshold"])) else {"SPY": 1.0}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
