"""
rank.py - explainable ranking of candidate setups (Financial Brain 41.0).

score = sum of weight x component, each component in [0, 1], shown separately in every report. The score orders
candidates against each other on stated criteria. IT IS NOT A PROBABILITY: a setup scoring 90 does not have a 90%
chance of working, and no score is ever converted into one.
"""
from __future__ import annotations

import math

WEIGHTS = {
    "signal validity": 15, "trend / regime fit": 15, "price-level quality": 10, "volatility": 5, "liquidity": 10,
    "transaction costs": 5, "reward-to-risk": 15, "fundamental risk": 10, "catalyst evidence": 5, "concentration": 5,
    "historical validation": 5,
}
NOTE = "The score ranks candidates on the criteria shown; it is not a probability of success."


def _c(x):
    return max(0.0, min(1.0, x))


def components(setup, gate, snap, regime, fund_quality, validation, catalysts, sector_rank):
    d = setup["direction"]
    trend = (regime or {}).get("trend")
    if trend is None:
        reg = 0.5
    else:
        reg = 1.0 if (trend == "up") == (d == "long") else 0.2
    if (regime or {}).get("volatility") == "high":
        reg *= 0.7
    t1m = (setup.get("target1") or {}).get("method", "")
    lvl = 0.5 * (1.0 if ("swing" in t1m or "average" in t1m or "high" in t1m) and "projection" not in t1m else 0.4)
    atr_pct = (snap or {}).get("atr_pct")
    if atr_pct is not None and snap.get("close"):
        rk = abs(setup["entry"]["price"] - setup["stop"]["price"]) / (atr_pct * snap["close"])
        lvl += 0.5 * _c(1 - abs(rk - 1.5) / 1.5)
    else:
        lvl += 0.25
    band = {"swing": (0.01, 0.04), "long": (0.008, 0.03), "day": (0.005, 0.03)}[setup["horizon"]]
    vol = 0.5 if atr_pct is None else (1.0 if band[0] <= atr_pct <= band[1] else 0.4)
    dv = (snap or {}).get("dollar_volume20")
    liq = 0.0 if not dv else _c((math.log10(dv) - 7) / 2.5)            # $10M -> 0, ~$3B -> 1
    cost_frac = gate["cost_per_share"] / max(abs(setup["entry"]["price"] - setup["stop"]["price"]), 1e-9)
    costs = _c(1 - cost_frac / 0.10)
    rr = gate.get("reward_risk_after_costs") or 0
    rrs = _c((rr - 1) / 3)                                             # 1R -> 0, 4R -> 1
    fq = 0.5 if (fund_quality or {}).get("score") is None else fund_quality["score"]
    cat = 0.5
    if catalysts.get("earnings_overlap"):
        cat = 0.0
    elif catalysts.get("recent_filings"):
        cat = 0.6
    conc = 1.0 if sector_rank == 0 else (0.5 if sector_rank == 1 else 0.0)
    hv = (validation or {}).get("historical_score", 0.0)
    return {"signal validity": setup.get("signal_strength", 0.5), "trend / regime fit": reg, "price-level quality": _c(lvl), "volatility": vol,
            "liquidity": liq, "transaction costs": costs, "reward-to-risk": rrs, "fundamental risk": fq, "catalyst evidence": cat,
            "concentration": conc, "historical validation": hv}


def score(comp):
    return round(sum(WEIGHTS[k] * comp[k] for k in WEIGHTS), 1)
