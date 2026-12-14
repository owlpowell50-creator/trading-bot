"""Credit leads stocks: hold SPY while high-yield bonds beat Treasuries over recent weeks, otherwise step aside
(practitioner rule; related evidence: Gilchrist & Zakrajsek 2012 on credit spreads and the economy)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, ret_over

ID = "credit_lead"
LIBRARY_ID = "GZ2012-CREDIT-LEAD"
UNIVERSE = ("SPY", "IEF")
PARAMS = {"lookback_days": 63, "off_asset": 0}
GRID = {"lookback_days": [21, 42, 63, 126], "off_asset": [0, 1]}
RULES = ("At each week's last close (Friday or the last session of the week): if HYG's return over the last "
         "{lookback_days} days beats IEF's, hold SPY (100%); otherwise hold cash (off_asset 0) or IEF (off_asset 1).")
SIGNALS = ("HYG",)


def targets(closes, days, p, filters=()):
    from datetime import date
    out = []
    n = int(p["lookback_days"])
    for i in range(len(days)):
        last_of_week = i + 1 < len(days) and date.fromisoformat(days[i + 1]).isocalendar()[1] != date.fromisoformat(days[i]).isocalendar()[1]
        if not last_of_week:
            out.append(None)
            continue
        h, t = ret_over(closes["HYG"], i, n), ret_over(closes["IEF"], i, n)
        if h is None or t is None:
            out.append(None)
            continue
        w = {"SPY": 1.0} if h > t else ({"IEF": 1.0} if int(p["off_asset"]) else {})
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
