"""Implied volatility surface from one day's option chain.

Steps (one underlying, one day):
 1. Per expiry, the forward F and discount D from put-call parity, C - P = D * (F - K): an ordinary least-squares
    line through the mid prices of strikes within 10% of spot that have usable call and put quotes. No rate or
    dividend has to be assumed. If the fit is poor (fewer than 3 pairs, D outside [0.85, 1.0]), D comes from the
    fallback rate and F from the pair nearest the money.
 2. Each out-of-the-money contract (puts with K < F, calls with K >= F) whose quote passes bs.check_quote is
    inverted from its mid with bs.implied_vol (q = 0 and r = -ln(D)/T, since F already carries the dividend).
 3. Per expiry: ATM implied vol at k = ln(K/F) = 0 by linear interpolation; the skew as IV at 90% and 110% of F and
    their difference; a quadratic fit IV(k) = a + b k + c k^2 (least squares) for the grid.
 4. A grid on fixed moneyness (k) and fixed tenors (days), each tenor interpolated linearly in total variance
    between the expiries either side; nothing extrapolated beyond the quoted expiries or strikes.
"""
from __future__ import annotations

import math
from datetime import date
from typing import Dict, List, Optional

from . import bs

FALLBACK_RATE = 0.04
PARITY_BAND = 0.10
GRID_K = [-0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15, 0.20]
GRID_DAYS = [7, 14, 30, 60, 91, 182, 273, 365]


def _ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def _mid(c):
    if c.get("bid") is None or c.get("ask") is None:
        return None
    try:
        b, a = float(c["bid"]), float(c["ask"])
    except (TypeError, ValueError):
        return None
    return 0.5 * (b + a) if b > 0 and a >= b else None


def forward(contracts: List[dict], s0: float, T: float) -> dict:
    """{F, D, method, pairs} for one expiry."""
    calls = {c["strike"]: _mid(c) for c in contracts if c["type"] == "call"}
    puts = {c["strike"]: _mid(c) for c in contracts if c["type"] == "put"}
    ks = sorted(k for k in calls if k in puts and calls[k] and puts[k] and abs(k / s0 - 1) <= PARITY_BAND)
    if len(ks) >= 3:
        fit = _ols(ks, [calls[k] - puts[k] for k in ks])
        if fit:
            a, b = fit
            D = -b
            if 0.85 <= D <= 1.0 + 1e-6 and a > 0:
                return {"F": a / D, "D": min(D, 1.0), "method": "parity regression", "pairs": len(ks)}
    D = math.exp(-FALLBACK_RATE * T)
    if ks:
        k = min(ks, key=lambda x: abs(x - s0))
        return {"F": k + (calls[k] - puts[k]) / D, "D": D, "method": "nearest pair, fallback rate", "pairs": len(ks)}
    return {"F": s0 / D, "D": D, "method": "spot and fallback rate, no dividend", "pairs": 0}


def _interp(xs, ys, x):
    if not xs or x < xs[0] or x > xs[-1]:
        return None
    for i in range(1, len(xs)):
        if x <= xs[i]:
            w = (x - xs[i - 1]) / (xs[i] - xs[i - 1]) if xs[i] > xs[i - 1] else 0.0
            return ys[i - 1] + w * (ys[i] - ys[i - 1])
    return ys[-1]


def _quad(ks, ivs):
    """Least squares IV = a + b k + c k^2; None with under 5 points."""
    n = len(ks)
    if n < 5:
        return None
    S = [[0.0] * 3 for _ in range(3)]
    t = [0.0] * 3
    for k, v in zip(ks, ivs):
        p = (1.0, k, k * k)
        for i in range(3):
            t[i] += p[i] * v
            for j in range(3):
                S[i][j] += p[i] * p[j]
    # Gaussian elimination
    M = [S[i][:] + [t[i]] for i in range(3)]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(M[r][i]))
        if abs(M[piv][i]) < 1e-14:
            return None
        M[i], M[piv] = M[piv], M[i]
        for r in range(3):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    return [M[i][3] / M[i][i] for i in range(3)]


def build(underlying: str, chain: List[dict], s0: float, day: str) -> dict:
    d0 = date.fromisoformat(day)
    by_exp: Dict[str, List[dict]] = {}
    for c in chain:
        by_exp.setdefault(c["expiry"], []).append(c)
    dropped: Dict[str, int] = {}
    expiries, points, alp = [], [], []
    for e in sorted(by_exp):
        days = (date.fromisoformat(e) - d0).days
        if days < bs.MIN_DAYS:
            dropped[f"under {bs.MIN_DAYS} days to expiry"] = dropped.get(f"under {bs.MIN_DAYS} days to expiry", 0) + len(by_exp[e])
            continue
        T = days / 365.0
        fw = forward(by_exp[e], s0, T)
        F, D = fw["F"], fw["D"]
        r = -math.log(D) / T
        S_eff = F * D                       # spot net of the dividend's present value: S e^{-qT} = F D
        pts = []
        for c in by_exp[e]:
            K = c["strike"]
            if (c["type"] == "put") != (K < F):
                continue                    # in the money: skipped (early exercise, wide quotes)
            why = bs.check_quote(c.get("bid"), c.get("ask"), S_eff, K, T, r, 0.0, c["type"])
            if why:
                dropped[why] = dropped.get(why, 0) + 1
                continue
            mid = 0.5 * (float(c["bid"]) + float(c["ask"]))
            iv = bs.implied_vol(mid, S_eff, K, T, r, 0.0, c["type"])
            if iv is None:
                dropped["no volatility reproduces the mid"] = dropped.get("no volatility reproduces the mid", 0) + 1
                continue
            k = math.log(K / F)
            pts.append({"K": K, "k": round(k, 5), "iv": round(iv, 5), "type": c["type"],
                        "delta": round(bs.delta(S_eff, K, T, r, 0.0, iv, c["type"]), 4)})
            if c.get("alpaca_iv"):
                try:
                    alp.append(abs(iv - float(c["alpaca_iv"])))
                except (TypeError, ValueError):
                    pass
        pts.sort(key=lambda p: p["k"])
        if len(pts) < 3:
            dropped["expiry with under 3 usable strikes"] = dropped.get("expiry with under 3 usable strikes", 0) + len(pts)
            continue
        ks, ivs = [p["k"] for p in pts], [p["iv"] for p in pts]
        atm = _interp(ks, ivs, 0.0)
        iv90, iv110 = _interp(ks, ivs, math.log(0.9)), _interp(ks, ivs, math.log(1.1))
        expiries.append({"expiry": e, "days": days, "T": round(T, 5), "forward": round(F, 3), "discount": round(D, 6),
                         "forward_method": fw["method"], "parity_pairs": fw["pairs"], "points": len(pts),
                         "atm_iv": None if atm is None else round(atm, 5),
                         "iv_90": None if iv90 is None else round(iv90, 5),
                         "iv_110": None if iv110 is None else round(iv110, 5),
                         "skew_90_110": None if iv90 is None or iv110 is None else round(iv90 - iv110, 5),
                         "quad": [round(x, 5) for x in (_quad(ks, ivs) or [])] or None})
        points += [dict(p, expiry=e, days=days) for p in pts]
    grid = make_grid(expiries, points)
    alp.sort()
    return {"underlying": underlying, "date": day, "spot": round(s0, 4), "contracts_in": len(chain),
            "contracts_used": len(points), "dropped": dict(sorted(dropped.items(), key=lambda x: -x[1])),
            "expiries": expiries, "points": points, "grid": grid,
            "term_structure": [{"days": x["days"], "expiry": x["expiry"], "atm_iv": x["atm_iv"]} for x in expiries
                               if x["atm_iv"] is not None],
            "alpaca_iv_check": {"n": len(alp), "median_abs_diff": round(alp[len(alp) // 2], 5) if alp else None,
                                "p90_abs_diff": round(alp[int(len(alp) * 0.9)], 5) if alp else None}}


def make_grid(expiries: List[dict], points: List[dict]) -> dict:
    """IV on GRID_K x GRID_DAYS: per expiry linear in k inside the quoted strikes, then linear in total variance
    (iv^2 * T) between the two expiries either side of the tenor. None outside the data."""
    per = {}
    for x in expiries:
        pts = [p for p in points if p["expiry"] == x["expiry"]]
        ks = [p["k"] for p in pts]
        per[x["days"]] = {k: _interp(ks, [p["iv"] for p in pts], k) for k in GRID_K}
    ds = sorted(per)
    rows = []
    for t in GRID_DAYS:
        row = []
        lo = max([d for d in ds if d <= t], default=None)
        hi = min([d for d in ds if d >= t], default=None)
        for k in GRID_K:
            if lo is None or hi is None:
                row.append(None)
                continue
            a, b = per[lo][k], per[hi][k]
            if a is None or b is None:
                row.append(None)
                continue
            if hi == lo:
                row.append(round(a, 5))
                continue
            w = (t - lo) / (hi - lo)
            tv = (1 - w) * a * a * lo + w * b * b * hi
            row.append(round(math.sqrt(max(tv, 0.0) / t), 5))
        rows.append(row)
    return {"k": GRID_K, "days": GRID_DAYS, "iv": rows}


def summary(s: dict) -> dict:
    """The few numbers the note and the history file keep each day."""
    ts = {x["days"]: x["atm_iv"] for x in s["term_structure"]}
    g = dict(zip(s["grid"]["days"], s["grid"]["iv"]))
    k0 = s["grid"]["k"].index(0.0)
    k10 = s["grid"]["k"].index(-0.10)
    r30 = g.get(30) or []
    r365 = g.get(365) or []
    atm30 = r30[k0] if r30 else None
    put30 = r30[k10] if r30 else None
    return {"date": s["date"], "underlying": s["underlying"], "spot": s["spot"],
            "atm_iv_30d": atm30, "atm_iv_365d": r365[k0] if r365 else None,
            "put_skew_30d": None if atm30 is None or put30 is None else round(put30 - atm30, 5),
            "term_slope_30_365": None if atm30 is None or not r365 or r365[k0] is None else round(r365[k0] - atm30, 5),
            "expiries": len(s["expiries"]), "contracts_used": s["contracts_used"], "contracts_in": s["contracts_in"],
            "first_expiry_atm": s["term_structure"][0] if s["term_structure"] else None,
            "alpaca_median_abs_diff": s["alpaca_iv_check"]["median_abs_diff"], "nearest_days_atm": ts}
