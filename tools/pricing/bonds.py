"""Bonds, yields, the curve and forwards (book chapters 2, 23 and 24). Annual compounding unless stated.

  bond_price(face, coupon_rate, years, y)     P = sum C / (1 + y)^t + face / (1 + y)^T
  yield_to_maturity(price, ...)               the y that reprices the bond (bisection)
  macaulay_duration, modified_duration        D_mod = D / (1 + y): % price change per 1.00 of yield
  price_change(d_mod, dy)                     dP / P ~ -D_mod dy (first order)
  forward_price(S, r, T, income)              F = (S - PV(income)) (1 + r)^T: no-arbitrage, not a forecast
  forward_rate(r1, t1, r2, t2)                the rate between t1 and t2 implied by two spot rates
  curve_slope(long, short), curve_shape(...)  10-year minus 3-month (percentage points) and a word for it:
                                              "inverted" below 0, "flat" from 0 to 0.5, "normal" above 0.5
"""
from __future__ import annotations

import math
from typing import Optional, Sequence

FLAT_BAND = 0.5          # percentage points; the regime cut used by curve_shape


def cash_flows(face: float, coupon_rate: float, years: int, freq: int = 1) -> list:
    c = face * coupon_rate / freq
    n = int(round(years * freq))
    return [(k / freq, c + (face if k == n else 0.0)) for k in range(1, n + 1)]


def bond_price(face: float, coupon_rate: float, years: int, y: float, freq: int = 1) -> float:
    return math.fsum(cf / (1 + y / freq) ** (t * freq) for t, cf in cash_flows(face, coupon_rate, years, freq))


def price_from_flows(flows: Sequence[tuple], y: float) -> float:
    return math.fsum(cf / (1 + y) ** t for t, cf in flows)


def yield_to_maturity(price: float, face: float, coupon_rate: float, years: int, freq: int = 1) -> float:
    lo, hi = -0.99, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if bond_price(face, coupon_rate, years, mid, freq) > price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def macaulay_duration(face: float, coupon_rate: float, years: int, y: float) -> float:
    flows = cash_flows(face, coupon_rate, years)
    p = price_from_flows(flows, y)
    return math.fsum(t * cf / (1 + y) ** t for t, cf in flows) / p


def modified_duration(face: float, coupon_rate: float, years: int, y: float) -> float:
    return macaulay_duration(face, coupon_rate, years, y) / (1 + y)


def price_change(d_mod: float, dy: float) -> float:
    """Approximate fractional price change for a yield change dy (0.005 = half a point)."""
    return -d_mod * dy


def forward_price(spot: float, r: float, years: float, income_pv: float = 0.0, continuous: bool = False) -> float:
    """Price agreed today for delivery in `years`, from spot, the interest rate and the present value of income
    (dividends, coupons) paid before delivery."""
    grow = math.exp(r * years) if continuous else (1 + r) ** years
    return (spot - income_pv) * grow


def forward_arbitrage(quoted: float, spot: float, r: float, years: float, income_pv: float = 0.0) -> dict:
    fair = forward_price(spot, r, years, income_pv)
    if quoted > fair:
        how = "sell the forward, borrow to buy the asset now, deliver it"
    elif quoted < fair:
        how = "buy the forward, short the asset now and lend the cash"
    else:
        how = "no trade: the quote is fair"
    return {"fair": fair, "profit_at_delivery": abs(quoted - fair), "how": how}


def forward_rate(r1: float, t1: float, r2: float, t2: float) -> float:
    """(1 + r2)^t2 = (1 + r1)^t1 (1 + f)^(t2 - t1)."""
    return ((1 + r2) ** t2 / (1 + r1) ** t1) ** (1 / (t2 - t1)) - 1


def curve_slope(long_yield: Optional[float], short_yield: Optional[float]) -> Optional[float]:
    """Long minus short yield, in the units given (the repository's ^TNX and ^IRX are in percent)."""
    if long_yield is None or short_yield is None:
        return None
    return long_yield - short_yield


def curve_shape(slope: Optional[float], flat_band: float = FLAT_BAND) -> Optional[str]:
    if slope is None:
        return None
    if slope < 0:
        return "inverted"
    return "flat" if slope <= flat_band else "normal"
