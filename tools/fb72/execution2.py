"""
execution2.py - EXEC-2, the execution assumptions of FB72-PROTOCOL-2 (the strategy ecosystem). Daily bars only.

Everything here is an ASSUMPTION estimated from daily open/high/low/close/volume bars, never observed execution:
no quotes, no order book, no intraday timing. The labels in each output say so.

  spread      Abdi and Ranaldo (2017) close-high-low estimator over the 21 sessions to the formation session:
              s^2 = 4 * mean[(c_t - eta_t)(c_t - eta_t+1)], c = log close, eta = mid of log high and log low; floored
              at 0, clipped to 1-300 bp; half of it is paid per side
  slippage    1 bp per side (BOT 1's level-2 default, bot/reality/execution.DEFAULT_COSTS)
  impact      0.1 x daily volatility x sqrt(participation) (BOT 1's square-root form), participation = order value /
              the 21-session average dollar volume, for a $100,000 account (and $10,000,000 as a stress)
  commission  $0 (Alpaca charges no commission on US equities: an assumption about the broker, stated, not measured)
  SEC fee     on sales, BOT 1's rate
  floor       the cost per side is never below 10 bp (FB72-PROTOCOL-1's base), so EXEC-2 is never cheaper than cycle 1
  timing      base fill at the next session's open; sensitivities: the next session's close, and the open one session later
  halts       a stock with no bar when it should fill is not filled (its weight stays in cash)
  delisting   a stock that stops trading is valued at its last close; when its filer's records show a delisting
              notice (8-K item 3.01 or a Form 25 / 25-NSE) in the 120 days before its last bar and no merger (8-K item
              2.01), a -30% delisting return is applied in a sensitivity (Shumway 1997's order of magnitude; an assumption)
"""
from __future__ import annotations

import math
from datetime import date, timedelta

FLOOR = 0.0010
SLIPPAGE = 0.0001
IMPACT_COEF = 0.1
SPREAD_CLIP = (0.0001, 0.0300)
ACCOUNTS = {"base": 100_000, "stress": 10_000_000}
DELIST_RETURN = -0.30
LABEL = "ASSUMPTIONS FROM DAILY BARS (not quotes, not order-book or intraday validation)"


def spread_estimate(o, h, l, c) -> float | None:
    """Abdi-Ranaldo full spread from aligned arrays (oldest first). Returns None with fewer than 10 usable days."""
    import numpy as np
    ok = np.isfinite(h) & np.isfinite(l) & np.isfinite(c) & (h > 0) & (l > 0) & (c > 0)
    if ok.sum() < 10:
        return None
    lc, eta = np.log(np.where(ok, c, np.nan)), (np.log(np.where(ok, h, np.nan)) + np.log(np.where(ok, l, np.nan))) / 2
    prod = (lc[:-1] - eta[:-1]) * (lc[:-1] - eta[1:])
    prod = prod[np.isfinite(prod)]
    if len(prod) < 8:
        return None
    s2 = 4 * float(prod.mean())
    s = math.sqrt(s2) if s2 > 0 else 0.0
    return min(max(s, SPREAD_CLIP[0]), SPREAD_CLIP[1])


def name_costs(B, jd: int, k: int, weight: float) -> dict:
    """Cost per side for one stock at formation session k (estimated from sessions k-20..k)."""
    import numpy as np
    sl = slice(max(0, k - 20), k + 1)
    s = spread_estimate(B["o"][jd, sl], B["h"][jd, sl], B["l"][jd, sl], B["c"][jd, sl])
    c = B["c"][jd, sl]
    v = B["v"][jd, sl]
    raw = B["raw"][jd, sl] if "raw" in B else c
    dv = raw * v
    adv = float(np.nanmean(dv)) if np.isfinite(dv).any() else None
    r = np.diff(np.log(c[np.isfinite(c) & (c > 0)])) if np.isfinite(c).sum() > 2 else np.array([])
    vol = float(r.std()) if len(r) > 2 else None
    out = {"spread": s, "adv": adv, "vol_daily": vol}
    for acct, cap in ACCOUNTS.items():
        part = (cap * weight / adv) if adv else None
        impact = IMPACT_COEF * vol * math.sqrt(part) if (vol is not None and part is not None) else None
        est = (s / 2 if s is not None else None)
        raw_cost = None if est is None else est + SLIPPAGE + (impact or 0.0)
        out[acct] = {"participation": part, "impact": impact, "estimate": raw_cost,
                     "per_side": max(FLOOR, raw_cost) if raw_cost is not None else FLOOR * 2}   # unknown spread: twice the floor
    return out


def delisting_class(forms: list, last_day: str) -> str:
    """forms: [(date 'YYYY-MM-DD', form, items set)] of the filer. 'PERFORMANCE' (delisting notice, no merger),
    'MERGER', or 'UNKNOWN'. Only records dated on or before 30 days after the last bar are used."""
    try:
        d1 = date.fromisoformat(last_day)
    except ValueError:
        return "UNKNOWN"
    lo, hi = (d1 - timedelta(days=120)).isoformat(), (d1 + timedelta(days=30)).isoformat()
    merger = notice = False
    for d, f, items in forms:
        if not (lo <= d <= hi):
            continue
        if f in ("8-K", "8-K/A") and "2.01" in items or f in ("SC 14D9", "DEFM14A", "SC TO-T"):
            merger = True
        if (f in ("8-K", "8-K/A") and "3.01" in items) or f in ("25", "25-NSE"):
            notice = True
    if merger:
        return "MERGER"
    return "PERFORMANCE" if notice else "UNKNOWN"
