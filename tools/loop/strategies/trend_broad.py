"""Trend following on a broad ETF set: sectors, countries, bonds, credit, metals and commodities (Hurst, Ooi &
Pedersen 2017, "A century of evidence on trend-following investing"; Moskowitz, Ooi & Pedersen 2012)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends, ret_over, vol

ID = "trend_broad"
LIBRARY_ID = "HOP2017-TREND-BROAD"
UNIVERSE = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "EWJ", "EWG", "EWU", "EWC", "EWA", "EEM",
            "SHY", "IEF", "TLT", "LQD", "TIP", "GLD", "SLV", "DBC", "VNQ")
PARAMS = {"lookback_months": 12, "vol_days": 63}
GRID = {"lookback_months": [1, 3, 6, 12], "vol_days": [21, 63, 126]}
TARGET_VOL = 0.10
RULES = ("At each month's last close, for each of 24 ETFs (9 sectors, 6 country/region, 5 bond, 3 metal and "
         "commodity, 1 real estate): if its return over the last {lookback_months} months beats the cash ETF's, hold "
         "it with weight (10% / its annualised {vol_days}-day volatility) / 24; otherwise none. Weights above 100% in "
         "total are scaled down (no leverage); the rest is cash (BIL). Deviation from the source: futures long-short "
         "with leverage in the paper; ETFs long only here. Differs from the dead tsmom (H-061) by breadth: 24 ETFs "
         "instead of 7 and a lower per-position volatility target.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        cash = ret_over(closes["BIL"], i, n)
        w = {}
        for s in UNIVERSE:
            r, v = ret_over(closes[s], i, n), vol(closes[s], i, int(p["vol_days"]))
            if r is None or v is None or v <= 0 or cash is None:
                continue
            if r > cash:
                w[s] = TARGET_VOL / v / len(UNIVERSE)
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
