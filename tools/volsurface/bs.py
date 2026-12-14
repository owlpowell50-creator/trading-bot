"""Black-Scholes-Merton prices and implied volatility, standard library only.

  bs_price(S, K, T, r, q, sigma, kind)       European price; T in years, r and q continuous annual rates
  vega(S, K, T, r, q, sigma)                 dPrice/dSigma (per 1.00 of vol, not per vol point)
  implied_vol(price, S, K, T, r, q, kind)    Newton-Raphson from a Brenner-Subrahmanyam start, bisection fallback;
                                             None when no volatility in [VOL_MIN, VOL_MAX] reproduces the price
  check_quote(bid, ask, S, K, T, r, q, kind) None for a usable quote, else the reason it is dropped

SPY and QQQ options are American. The surface keeps only out-of-the-money contracts (puts below the forward, calls
above), where the early-exercise premium is small, so the European formula is a fair inversion. The binomial-tree
pricer from the quant-foundations thread, when present, checks that premium (tests/test_volsurface.py).
"""
from __future__ import annotations

import math
from typing import Optional

VOL_MIN, VOL_MAX = 0.005, 5.0
TOL = 1e-8
MIN_DAYS = 2                 # quotes this close to expiry are dropped: vega is tiny, the inversion is unstable
MAX_REL_SPREAD = 0.50        # (ask - bid) / mid above this: the quote says little about the price
MIN_MID = 0.05               # dollars; a sub-nickel mid is mostly tick size


def _ncdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def _npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def _d1d2(S, K, T, r, q, sigma):
    st = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / st
    return d1, d1 - st


def bs_price(S: float, K: float, T: float, r: float, q: float, sigma: float, kind: str) -> float:
    if kind not in ("call", "put"):
        raise ValueError(f"kind must be 'call' or 'put', not {kind!r}")
    if S <= 0 or K <= 0:
        raise ValueError("S and K must be positive")
    if T <= 0 or sigma <= 0:
        fwd_intr = S * math.exp(-q * max(T, 0)) - K * math.exp(-r * max(T, 0))
        return max(0.0, fwd_intr) if kind == "call" else max(0.0, -fwd_intr)
    d1, d2 = _d1d2(S, K, T, r, q, sigma)
    dq, dr = math.exp(-q * T), math.exp(-r * T)
    if kind == "call":
        return S * dq * _ncdf(d1) - K * dr * _ncdf(d2)
    return K * dr * _ncdf(-d2) - S * dq * _ncdf(-d1)


def vega(S: float, K: float, T: float, r: float, q: float, sigma: float) -> float:
    if T <= 0 or sigma <= 0:
        return 0.0
    d1, _ = _d1d2(S, K, T, r, q, sigma)
    return S * math.exp(-q * T) * _npdf(d1) * math.sqrt(T)


def delta(S: float, K: float, T: float, r: float, q: float, sigma: float, kind: str) -> float:
    d1, _ = _d1d2(S, K, T, r, q, sigma)
    dq = math.exp(-q * T)
    return dq * _ncdf(d1) if kind == "call" else -dq * _ncdf(-d1)


def bounds(S, K, T, r, q, kind):
    """No-arbitrage bounds of a European price: (lower, upper)."""
    fs, fk = S * math.exp(-q * T), K * math.exp(-r * T)
    return (max(0.0, fs - fk), fs) if kind == "call" else (max(0.0, fk - fs), fk)


def implied_vol(price: float, S: float, K: float, T: float, r: float, q: float, kind: str,
                tol: float = TOL, max_iter: int = 60) -> Optional[float]:
    if not (price > 0 and S > 0 and K > 0 and T > 0) or any(map(math.isnan, (price, S, K, T, r, q))):
        return None
    lo_b, hi_b = bounds(S, K, T, r, q, kind)
    if not (lo_b < price < hi_b):
        return None
    lo, hi = VOL_MIN, VOL_MAX
    if not (bs_price(S, K, T, r, q, lo, kind) <= price <= bs_price(S, K, T, r, q, hi, kind)):
        return None
    # Brenner-Subrahmanyam start (exact for ATM forward), kept inside the bracket
    sigma = min(max(math.sqrt(2 * math.pi / T) * price / S, 0.05), 2.0)
    for _ in range(max_iter):
        p = bs_price(S, K, T, r, q, sigma, kind)
        diff = p - price
        if abs(diff) < tol:
            return sigma
        if diff > 0:
            hi = min(hi, sigma)
        else:
            lo = max(lo, sigma)
        v = vega(S, K, T, r, q, sigma)
        step_ok = v > 1e-10
        if step_ok:
            nxt = sigma - diff / v
            step_ok = lo < nxt < hi
        sigma = nxt if step_ok else 0.5 * (lo + hi)     # Newton inside the bracket, else bisect
        if hi - lo < 1e-12:
            return sigma
    return sigma if abs(bs_price(S, K, T, r, q, sigma, kind) - price) < 1e-5 else None


def check_quote(bid, ask, S: float, K: float, T: float, r: float, q: float, kind: str) -> Optional[str]:
    """Why a quote is unusable, or None. Checks run before any inversion."""
    try:
        bid = float(bid) if bid is not None else None
        ask = float(ask) if ask is not None else None
    except (TypeError, ValueError):
        return "bid or ask is not a number"
    if bid is None or ask is None or math.isnan(bid) or math.isnan(ask):
        return "no two-sided quote"
    if bid <= 0:
        return "no bid"
    if ask < bid:
        return "crossed quote (ask below bid)"
    if T * 365.0 < MIN_DAYS:
        return f"under {MIN_DAYS} days to expiry"
    mid = 0.5 * (bid + ask)
    if mid < MIN_MID:
        return f"mid below ${MIN_MID:.2f}"
    if (ask - bid) / mid > MAX_REL_SPREAD:
        return f"spread over {MAX_REL_SPREAD:.0%} of mid"
    lo_b, hi_b = bounds(S, K, T, r, q, kind)
    if mid <= lo_b + 1e-9:
        return "mid at or below intrinsic value"
    if mid >= hi_b:
        return "mid above the no-arbitrage upper bound"
    return None
