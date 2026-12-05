"""Hedging research: protective puts, put spreads, collars, index futures, more cash, and a historical replay.

Option prices here are Black-Scholes MODEL values. Inputs: SPY close and dividend yield from the repo's price
files, the 13-week T-bill rate (^IRX) and the VIX close (30-day implied volatility of the S&P 500). The skew
(extra volatility for lower strikes) and the 3-month term are ASSUMPTIONS. None of this is a quote you
could trade at; real prices include bid/ask spreads and differ.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D
from .engine import MKT, TD, Model

PUT_SKEW = 0.006        # +0.6 volatility points per 1% below the current price (assumption)
CALL_SKEW = 0.003       # -0.3 volatility points per 1% above (assumption)
OPTION_SPREAD = 0.03    # assumed round-trip cost, as a share of the option premium (assumption)
T_DEFAULT = 0.25        # 3-month options, rolled quarterly
MULT = 100              # SPY option contract multiplier
MES_MULT = 5            # Micro E-mini S&P 500 futures: $5 x index
MOVES = [-0.30, -0.20, -0.15, -0.10, -0.05, 0.0, 0.10, 0.20]


def ncdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S: float, K: float, T: float, r: float, q: float, vol: float, kind: str) -> float:
    if T <= 0 or vol <= 0:
        return max(K - S, 0.0) if kind == "put" else max(S - K, 0.0)
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2)
    return K * math.exp(-r * T) * ncdf(-d2) - S * math.exp(-q * T) * ncdf(-d1)


def iv(base: float, moneyness: float, kind: str) -> float:
    """Volatility for a strike at `moneyness` = K/S, from an ATM level plus the assumed skew."""
    if moneyness < 1:
        return base + PUT_SKEW * (1 - moneyness) * 100
    return max(base * 0.6, base - CALL_SKEW * (moneyness - 1) * 100)


def market_inputs() -> dict:
    sd, S = D.last_close(MKT)
    vd, vix = D.last_close("^VIX")
    rd, irx = D.last_close("^IRX")
    gd, spx = D.last_close("^GSPC")
    P = D._load()[1]
    common = P[["^GSPC", MKT]].dropna()
    ratio = float(common["^GSPC"].iloc[-1] / common[MKT].iloc[-1])
    return {"S": S, "S_date": sd, "vix": vix / 100, "vix_date": vd, "r": irx / 100, "r_date": rd,
            "q": D.trailing_dividend_yield(MKT), "spx_per_spy": ratio, "spx_ratio_date": common.index[-1].strftime("%Y-%m-%d"),
            "source": "repo price files (Yahoo Finance): SPY close, ^VIX close, ^IRX close; dividend yield from close vs adjusted close"}


def price_structures(inp: dict, T: float = T_DEFAULT, vol_shift: float = 0.0) -> Dict[str, dict]:
    S, r, q, v = inp["S"], inp["r"], inp["q"], inp["vix"] + vol_shift
    p = lambda m, k: bs(S, S * m, T, r, q, iv(v, m, k), k)
    out = {
        "Protective put 95%": {"legs": [("long put", 0.95)], "cost": p(0.95, "put")},
        "Protective put 90%": {"legs": [("long put", 0.90)], "cost": p(0.90, "put")},
        "Put spread 95%/80%": {"legs": [("long put", 0.95), ("short put", 0.80)], "cost": p(0.95, "put") - p(0.80, "put")},
    }
    put = p(0.95, "put")
    lo, hi = 1.0, 1.6
    for _ in range(80):                       # strike of the call that pays for the put (zero-cost collar)
        mid = (lo + hi) / 2
        if p(mid, "call") > put:
            lo = mid
        else:
            hi = mid
    kc = (lo + hi) / 2
    out[f"Collar 95% put / {kc:.1%} call"] = {"legs": [("long put", 0.95), ("short call", kc)], "cost": put - p(kc, "call"), "call": kc}
    for k, o in out.items():
        o["cost_pct_of_spy"] = o["cost"] / S
        o["T"] = T
    return out


def structure_payoff(legs, S0: float, ST: float) -> float:
    v = 0.0
    for kind, m in legs:
        K = S0 * m
        if kind == "long put":
            v += max(K - ST, 0)
        elif kind == "short put":
            v -= max(K - ST, 0)
        elif kind == "short call":
            v -= max(ST - K, 0)
    return v


def overlay_pnl(o: dict, market_move: float) -> float:
    """P&L of an option overlay as a share of portfolio value: o = {'legs', 'notional_share', 'cost_pct_of_spy'}."""
    pay = structure_payoff(o["legs"], 1.0, 1.0 + market_move)
    return o["notional_share"] * (pay - o["cost_pct_of_spy"])


def plan(model: Model, value: Optional[float], T: float = T_DEFAULT) -> dict:
    """Size every hedge for this portfolio and show its outcome under each market move."""
    inp = market_inputs()
    S = inp["S"]
    beta = model.port_beta
    sd = model.stress_days
    beta_stress = float(np.nansum(model.beta_stress.fillna(model.beta).values * model.wvec))
    resid = math.sqrt(max(model.port_vol ** 2 - (beta * model.mkt_vol) ** 2, 0))
    r2 = (beta * model.mkt_vol / model.port_vol) ** 2 if model.port_vol else 0
    V = value or 100_000.0
    need = beta * V / (MULT * S)                          # SPY option contracts for a beta-weighted hedge
    n_round = max(1, int(round(need)))                   # options trade in whole contracts
    structs = price_structures(inp, T)
    rows = []
    hedge_share_exact = beta                               # notional / value
    hedge_share_round = n_round * MULT * S / V
    for name, st in structs.items():
        cost_share = hedge_share_round * st["cost_pct_of_spy"]
        friction = abs(cost_share) * OPTION_SPREAD
        outcomes = {}
        for mv in MOVES:
            unhedged = beta * mv
            pay = hedge_share_round * structure_payoff(st["legs"], 1.0, 1.0 + mv)
            outcomes[f"{mv:+.0%}"] = {"unhedged": unhedged, "hedged": unhedged + pay - cost_share - friction}
        rows.append({"name": name, "legs": st["legs"], "premium_per_share": st["cost"], "cost_pct_of_spy": st["cost_pct_of_spy"],
                     "contracts": n_round, "contracts_needed_exact": need, "notional": n_round * MULT * S,
                     "cost_share": cost_share, "cost_$": cost_share * V, "friction_$": friction * V,
                     "annualized_cost_share": (cost_share + friction) / T, "outcomes": outcomes,
                     "max_protection_note": _max_protection(st["legs"], hedge_share_round),
                     "collateral": "premium paid up front" if "Collar" not in name else "shares (or margin) must cover the short call"})
    # futures
    F = S * math.exp((inp["r"] - inp["q"]) * T)
    mes_notional = MES_MULT * S * inp["spx_per_spy"]
    n_mes = beta * V / mes_notional
    fut = {"name": "Short Micro E-mini S&P 500 futures", "contracts_needed_exact": n_mes, "contracts": int(round(n_mes)),
           "notional_per_contract": mes_notional, "fair_futures_vs_spot": F / S - 1,
           "outcomes": {f"{mv:+.0%}": {"unhedged": beta * mv,
                                       "hedged": beta * mv - int(round(n_mes)) * mes_notional / V * (mv - (F / S - 1))}
                        for mv in MOVES},
           "collateral": "exchange margin: not in the repo's data, ask the broker",
           "note": "no premium, but gives up gains one for one; the futures price embeds interest minus dividends"}
    # cash
    cash = {"name": "Move a quarter of the risky holdings to T-bills",
            "outcomes": {f"{mv:+.0%}": {"unhedged": beta * mv, "hedged": beta * 0.75 * mv} for mv in MOVES},
            "note": "cost is the return the moved money would have earned above T-bills: not forecastable, shown historically in the replay"}
    return {"inputs": inp, "T": T, "beta": beta, "beta_stress": beta_stress, "resid_vol": resid, "r2_vs_spy": r2,
            "basis_risk_1sd": resid * math.sqrt(T), "value": V, "value_assumed": value is None,
            "options": rows, "futures": fut, "cash": cash,
            "sensitivity": {f"{s:+.0%} vol": {k: v["cost_pct_of_spy"] for k, v in price_structures(inp, T, s).items()}
                            for s in (-0.05, 0.05)},
            "coverage": hedge_share_round / max(hedge_share_exact, 1e-9),
            "rounding_note": (f"A beta-weighted hedge needs {need:.2f} SPY option contracts. Options trade in whole contracts, "
                              f"so the table uses {n_round}, which covers {hedge_share_round / max(hedge_share_exact, 1e-9):.0%} "
                              "of the portfolio's market exposure" + (" (an over-hedge: below a full contract the account is "
                              "too small for index options)" if need < 0.75 else ""))}


def _max_protection(legs, share) -> str:
    kinds = [k for k, _ in legs]
    if "short put" in kinds:
        lo = [m for k, m in legs if k == "short put"][0]
        hi = [m for k, m in legs if k == "long put"][0]
        return f"pays at most {(hi - lo):.0%} of the hedged notional (between strikes {lo:.0%} and {hi:.0%})"
    return "protection below the put strike, with no floor on how much it pays"


def replay(start: str = "1993-02-01", T_days: int = 63) -> dict:
    """Rolling 3-month hedges on SPY since 1993, priced each quarter from that day's VIX and T-bill rate plus the
    skew assumption. Shows what insurance cost and saved historically. Model-priced: real costs were higher."""
    P = D.prices([MKT, "^VIX", "^IRX"]).dropna()
    C = D._load()[1][MKT].reindex(P.index)
    P = P[P.index >= start]
    C = C.reindex(P.index)
    idx = list(range(0, len(P) - T_days, T_days))
    names = ["S&P 500 only", "Protective put 95%", "Protective put 90%", "Put spread 95%/80%", "Collar 95% put / zero-cost call"]
    rets = {n: [] for n in names}
    dates = []
    for i in idx:
        j = i + T_days
        S0, S1 = float(C.iloc[i]), float(C.iloc[j])
        tr = float(P[MKT].iloc[j] / P[MKT].iloc[i] - 1)
        v, r = float(P["^VIX"].iloc[i]) / 100, float(P["^IRX"].iloc[i]) / 100
        T = T_days / TD
        q = 0.015
        pp = lambda m, k: bs(S0, S0 * m, T, r, q, iv(v, m, k), k)
        put95, put90, put80 = pp(0.95, "put"), pp(0.90, "put"), pp(0.80, "put")
        lo, hi = 1.0, 1.6
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if pp(mid, "call") > put95 else (lo, mid)
        kc = (lo + hi) / 2
        f = 1 + OPTION_SPREAD
        rets["S&P 500 only"].append(tr)
        rets["Protective put 95%"].append(tr + (max(0.95 * S0 - S1, 0) - put95 * f) / S0)
        rets["Protective put 90%"].append(tr + (max(0.90 * S0 - S1, 0) - put90 * f) / S0)
        rets["Put spread 95%/80%"].append(tr + (max(0.95 * S0 - S1, 0) - max(0.80 * S0 - S1, 0) - (put95 - put80) * f) / S0)
        rets["Collar 95% put / zero-cost call"].append(tr + (max(0.95 * S0 - S1, 0) - max(S1 - kc * S0, 0)) / S0
                                                       - OPTION_SPREAD * put95 * 2 / S0)
        dates.append(P.index[j])
    out = {"from": P.index[0].strftime("%Y-%m-%d"), "to": dates[-1].strftime("%Y-%m-%d"), "quarters": len(dates), "rows": {}}
    yrs = len(dates) * T_days / TD
    for n, r in rets.items():
        lv = np.cumprod(1 + np.array(r))
        dd = lv / np.maximum.accumulate(lv) - 1
        out["rows"][n] = {"cagr": float(lv[-1] ** (1 / yrs) - 1), "worst_quarter": float(min(r)), "best_quarter": float(max(r)),
                          "max_drawdown_quarterly": float(min(dd.min(), min(r))),
                          "vol": float(np.std(r, ddof=1) * math.sqrt(TD / T_days))}
    out["note"] = ("priced with Black-Scholes from each quarter's VIX and T-bill rate plus the skew assumption, "
                   f"{OPTION_SPREAD:.0%} of premium as trading cost, dividend yield 1.5% assumed; drawdowns measured on "
                   "quarter ends, so they understate falls inside a quarter")
    return out
