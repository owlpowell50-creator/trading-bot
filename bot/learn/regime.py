"""
regime.py - market regimes from a documented, point-in-time classification (method "R1", 4 Dec 2026).

Only data published before the decision is used: every label for a decision on day D is computed from closes up to
the previous trading day. The labels are descriptions, not forecasts, and nothing here assumes a regime will last.

    volatility  S&P 500 20-day realised volatility vs its own last 252 values: high above the 80th percentile,
                low below the 20th, else normal
    trend       S&P 500 close above / below its 200-day average: up / down
    strength    63-day return divided by its expected spread (daily vol x sqrt(63)): |z| > 1 strong, else range
    rates       7-10-year Treasury fund 63-day total return: below -2% rising rates, above +2% falling, else flat
                (a price proxy: the repo has no daily yield series)
    stress      S&P 500 more than 10% below its 252-day high, or the high-yield spread above 5 points
                (weekly FRED series in state/macro.json, latest band published before the day; the value itself is ICE's)
    liquidity   not classified: the daily data has no volume. Intraday liquidity is judged per trade from its fills.
"""
from __future__ import annotations

import json
import math
from datetime import date
from statistics import pstdev

from ..data import ROOT

METHOD = "R1"
_S = None


def series():
    global _S
    if _S is None:
        from .. import data
        _S = data.build_series()
    return _S


def _hy_spread(before: str):
    """The high-yield spread's derived band in the last week before `before` (ICE data: state/macro.json keeps bands, not values)."""
    try:
        m = json.loads((ROOT / "state" / "macro.json").read_text())
        s = m["series"]["BAMLH0A0HYM2"]
        rows = [b for b in (s.get("bands") or []) if b[0] < before]
        if rows:
            old = (date.fromisoformat(before) - date.fromisoformat(rows[-1][0])).days > 35     # no longer refreshed: unknown, not "calm"
            return None if old else (rows[-1][0], rows[-1][1])
        vals = [(d, v) for d, v in zip(s.get("dates") or [], s.get("values") or []) if d < before and v is not None]   # older files
        return (vals[-1][0], "above 6" if vals[-1][1] > 6 else "5 to 6" if vals[-1][1] > 5 else "below 5") if vals else None
    except Exception:  # noqa: BLE001
        return None


def classify(day: str, s=None) -> dict:
    s = s or series()
    import bisect
    i = bisect.bisect_left(s.dates, day) - 1            # the last close strictly before `day`
    out = {"method": METHOD, "as_of": None}
    if i < 260:
        return dict(out, note="not enough history")
    us = s.levels["US"]
    out["as_of"] = s.dates[i]
    px = [us[k] for k in range(i - 300, i + 1)]
    if any(p is None for p in px):
        return dict(out, note="missing prices in the window")
    rets = [math.log(px[k] / px[k - 1]) for k in range(1, len(px))]
    vols = [pstdev(rets[k - 20:k]) * math.sqrt(252) for k in range(len(rets) - 251, len(rets) + 1)]
    v = vols[-1]
    pct = sum(1 for x in vols[:-1] if x < v) / (len(vols) - 1)
    out["volatility"] = "high" if pct > 0.8 else "low" if pct < 0.2 else "normal"
    out["vol20"] = round(v, 4)
    ma200 = sum(px[-200:]) / 200
    out["trend"] = "up" if px[-1] >= ma200 else "down"
    r63 = px[-1] / px[-64] - 1
    z = r63 / (pstdev(rets[-63:]) * math.sqrt(63) or 1e-9)
    out["strength"] = "strong trend" if abs(z) > 1 else "range"
    b = s.levels.get("BONDS")
    if b and b[i] and b[i - 63]:
        rb = b[i] / b[i - 63] - 1
        out["rates"] = "rising" if rb < -0.02 else "falling" if rb > 0.02 else "flat"
    else:
        out["rates"] = "unknown"
    dd = px[-1] / max(px[-252:]) - 1
    hy = _hy_spread(day)
    out["stress"] = "stress" if (dd < -0.10 or (hy and hy[1] != "below 5")) else "calm"
    out["drawdown_252"] = round(dd, 4)
    if hy:
        out["hy_spread"] = {"date": hy[0], "band": hy[1]}      # a band, not the value: ICE data is not redistributed
    out["liquidity"] = "not classified (no volume data)"
    return out


def label(reg: dict) -> str:
    if not reg or not reg.get("as_of"):
        return "unclassified"
    return f"{reg['volatility']} vol / {reg['trend']} / {reg['strength']} / rates {reg['rates']} / {reg['stress']}"
