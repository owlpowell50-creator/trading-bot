"""Polaris's tactical mix, rebuilt from its public 13F filings and the firm's own description. No written rule was found:
the switch signal and the weights are our reconstruction, not Polaris's words."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends, ret_over, sma

ID = "polaris_tactical"
LIBRARY_ID = "POLARIS-13F-TACTICAL"
UNIVERSE = ("IWF", "IWD", "LQD", "HYG", "IEF")
PARAMS = {"ma_days": 200, "weak_stocks_pct": 50}
GRID = {"ma_days": [150, 200, 250], "weak_stocks_pct": [30, 50]}
STRONG_STOCKS = 0.80
STYLE_DAYS = 126
RULES = ("At each month's last close: if SPY is above its {ma_days}-day average, hold 80% stocks and 20% credit (half "
         "investment-grade corporates LQD, half high yield HYG); otherwise cut stocks to {weak_stocks_pct}% and put the rest "
         "in 7-10 year Treasuries (IEF). Inside stocks, two thirds go to the better of large growth (IWF) and large value "
         "(IWD) over the last 6 months and one third to the other. Reconstructed from the filings: about 80% of the "
         "disclosed money in stocks since 2016, stocks cut by about a third beyond the market's own fall in the first "
         "quarter of 2020, risky credit then sold to zero and Treasuries raised, growth and value funds swapped in 2014.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    ma = sma(closes["SPY"], int(p["ma_days"]))
    out = []
    for i in range(len(days)):
        g, v = (ret_over(closes[s], i, STYLE_DAYS) for s in ("IWF", "IWD")) if me[i] else (None, None)
        if not me[i] or ma[i] is None or g is None or v is None:
            out.append(None)
            continue
        strong = closes["SPY"][i] > ma[i]
        st = STRONG_STOCKS if strong else int(p["weak_stocks_pct"]) / 100.0
        lead, lag = ("IWF", "IWD") if g >= v else ("IWD", "IWF")
        w = {lead: st * 2 / 3, lag: st / 3}
        w.update({"LQD": (1 - st) / 2, "HYG": (1 - st) / 2} if strong else {"IEF": 1 - st})
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
