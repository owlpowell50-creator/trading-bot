"""Options positioning from free data, CONTEXT ONLY: it describes where open interest sits, it is not a signal.

Inputs: open interest from the broker's contract list (as of the previous session) and implied vol and gamma from the
free indicative options feed (delayed, quotes modified), for contracts expiring within 35 days and strikes within
12% of the last close. Plus the VIX term structure from data/loop/prices.csv.

  put/call OI ratio    total put open interest / total call open interest
  max pain             the strike at which option holders' total payoff at expiry would be smallest (nearest expiry
                       with open interest); widely quoted, weak as a forecast
  call / put wall      strike with the most call (put) open interest in the window
  ATM implied vol      average of call and put implied vol at the strike nearest the close, nearest expiry >= 7 days
  naive dealer gamma   sum of gamma x OI x 100 x close^2 x 1%, calls positive, puts negative: assumes dealers are long
                       the calls and short the puts customers trade, which is often wrong. Sign only, as context.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date


def _oi(c):
    return c.get("oi") or 0.0


def put_call_ratio(chain):
    p = sum(_oi(c) for c in chain if c["type"] == "put")
    k = sum(_oi(c) for c in chain if c["type"] == "call")
    return None if k <= 0 else round(p / k, 3)


def max_pain(chain, expiry):
    cs = [c for c in chain if c["expiry"] == expiry and _oi(c) > 0]
    strikes = sorted({c["strike"] for c in cs})
    if not strikes:
        return None
    best, best_pay = None, None
    for s in strikes:
        pay = sum(_oi(c) * (max(0.0, s - c["strike"]) if c["type"] == "call" else max(0.0, c["strike"] - s)) for c in cs)
        if best_pay is None or pay < best_pay:
            best, best_pay = s, pay
    return best


def wall(chain, kind):
    by = defaultdict(float)
    for c in chain:
        if c["type"] == kind:
            by[c["strike"]] += _oi(c)
    if not by or max(by.values()) <= 0:
        return None
    s = max(by, key=lambda k: by[k])
    return {"strike": s, "oi": int(by[s])}


def atm_iv(chain, spot, day: date, min_days=7):
    exps = sorted({c["expiry"] for c in chain if (date.fromisoformat(c["expiry"]) - day).days >= min_days})
    for e in exps:
        cs = [c for c in chain if c["expiry"] == e and c.get("iv")]
        if not cs:
            continue
        k = min({c["strike"] for c in cs}, key=lambda s: abs(s - spot))
        ivs = [float(c["iv"]) for c in cs if c["strike"] == k]
        if ivs:
            return {"expiry": e, "strike": k, "iv": round(sum(ivs) / len(ivs), 4)}
    return None


def naive_gamma(chain, spot):
    tot, n = 0.0, 0
    for c in chain:
        if c.get("gamma") is None or not _oi(c):
            continue
        n += 1
        g = float(c["gamma"]) * _oi(c) * 100 * spot * spot * 0.01
        tot += g if c["type"] == "call" else -g
    return None if not n else round(tot)


def summarize(underlying, chain, spot, day: date):
    if not chain:
        return {"underlying": underlying, "ok": False, "why": "no option contracts returned"}
    with_oi = [c for c in chain if _oi(c) > 0]
    near = sorted({c["expiry"] for c in with_oi})
    mp_exp = near[0] if near else None
    oi_dates = sorted({c["oi_date"] for c in chain if c.get("oi_date")})
    g = naive_gamma(chain, spot)
    return {"underlying": underlying, "ok": True, "spot": spot, "contracts": len(chain),
            "oi_as_of": oi_dates[-1] if oi_dates else None,
            "put_call_oi": put_call_ratio(chain), "max_pain": {"expiry": mp_exp, "strike": max_pain(chain, mp_exp)} if mp_exp else None,
            "call_wall": wall(chain, "call"), "put_wall": wall(chain, "put"), "atm_iv": atm_iv(chain, spot, day),
            "naive_dealer_gamma_usd_per_1pct": g,
            "gamma_read": None if g is None else ("positive (naive): hedging would tend to damp moves" if g > 0 else
                                                  "negative (naive): hedging would tend to amplify moves")}


def vix_term(vix, vix3m):
    """vix, vix3m: [(date, close)]. VIX above VIX3M (ratio > 1) = near-term stress (inverted curve)."""
    if not vix or not vix3m:
        return None
    d = {x[0]: x[1] for x in vix3m}
    for day, v in reversed(vix):
        if day in d and d[day]:
            r = v / d[day]
            return {"date": day, "vix": round(v, 2), "vix3m": round(d[day], 2), "ratio": round(r, 3),
                    "read": "inverted: near-term stress" if r > 1 else "normal (upward-sloping)" if r < 0.95 else "flat"}
    return None
