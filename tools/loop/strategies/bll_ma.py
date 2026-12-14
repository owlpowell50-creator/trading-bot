"""Variable-length moving-average rule on the US stock market (Brock, Lakonishok & LeBaron 1992; KS 151 section 3.12)."""
from __future__ import annotations

from .base import apply_filters, sma

ID = "bll_ma"
LIBRARY_ID = "BLL1992-VMA"
UNIVERSE = ("SPY",)
PARAMS = {"short": 1, "long": 200}
GRID = {"short": [1, 2, 5], "long": [50, 100, 150, 200]}
BAND = 0.01
RULES = ("Every day at the close: if SPY's {short}-day average is more than 1% above its {long}-day average, hold SPY; "
         "if it is more than 1% below, hold cash (BIL); inside the 1% band keep the current holding. "
         "Deviation from the paper: the paper tests the Dow Jones index (no costs, no cash yield) and also short "
         "signals; here SPY is held long or in cash, with costs charged.")


def targets(closes, days, p, filters=()):
    c = closes["SPY"]
    fast, slow = sma(c, int(p["short"])), sma(c, int(p["long"]))
    out, held = [], None
    for i in range(len(days)):
        f, s = fast[i], slow[i]
        if f is None or s is None:
            out.append(None if held is None else {})
            continue
        if f > s * (1 + BAND):
            held = True
        elif f < s * (1 - BAND):
            held = False
        w = {"SPY": 1.0} if held else {}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
