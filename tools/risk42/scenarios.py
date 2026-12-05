"""Stress scenarios A-F, custom shocks and historical analogs.

Method for a shock: the expected move of every holding given the shocked instruments' moves, from the
covariance of weekly returns in a named period: E[r | shock] = S_os S_ss^-1 shock (zero drift over the
crash). This is a linear estimate from the past, not a prediction; real crashes are often worse in the tails.
"""
from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D
from .engine import MKT, Model, drawdown, market_episodes

KEYWORDS = {  # words in a question -> instrument used for the shock
    "semiconductor": "FSELX", "semis": "FSELX", "chip": "FSELX", "technology": "FSPTX", "tech": "FSPTX",
    "nasdaq": "QQQ", "energy": "VGENX", "oil": "VGENX", "real estate": "VNQ", "reit": "VNQ",
    "long bond": "TLT", "treasur": "IEF", "bond": "IEF", "gold": "GLD", "commodit": "DBC",
    "international": "EFA", "europe": "EFA", "emerging": "VEIEX", "small cap": "NAESX", "bank": "FSRBX",
    "high yield": "VWEHX", "junk": "VWEHX", "credit": "VWEHX", "health": "VGHCX", "utilit": "FSUTX",
    "s&p": "SPY", "sp500": "SPY", "spy": "SPY", "market": "SPY", "stock": "SPY",
}
LABEL = {"SPY": "S&P 500 (SPY)", "FSPTX": "technology (FSPTX)", "FSELX": "semiconductors (FSELX)", "QQQ": "Nasdaq-100 (QQQ)",
         "VGENX": "energy (VGENX)", "VNQ": "US real estate (VNQ)", "TLT": "long Treasuries (TLT)", "IEF": "7-10y Treasuries (IEF)",
         "GLD": "gold (GLD)", "DBC": "commodities (DBC)", "EFA": "developed ex-US stocks (EFA)", "VEIEX": "emerging markets",
         "NAESX": "US small caps", "FSRBX": "banks (FSRBX)", "VWEHX": "high-yield bonds (VWEHX)", "VGHCX": "health care",
         "FSUTX": "utilities"}


def weekly_frame(model: Model, instruments: List[str], start=None, end=None) -> pd.DataFrame:
    syms = sorted(set(model.series.values()) | set(instruments))
    own = sorted(set(model.own.values()))
    P = D.prices(syms).dropna(how="all")
    if start is not None:
        P = P[P.index >= pd.Timestamp(start)]
    if end is not None:
        P = P[P.index <= pd.Timestamp(end)]
    W = P.resample("W-FRI").last().dropna()
    r = W.pct_change().iloc[1:]
    ro = D.prices(own).reindex(P.index).resample("W-FRI").last().reindex(W.index).pct_change(fill_method=None).iloc[1:] if own else None
    out = pd.DataFrame(index=r.index)
    for t in model.names:
        out[t] = r[model.series[t]] if t in model.series else 0.0
        if t in model.own:
            out[t] = ro[model.own[t]].where(ro[model.own[t]].notna(), out[t])
    for s in instruments:
        out["@" + s] = r[s]
    return out


def regimes(model: Model) -> Dict[str, tuple]:
    end = model.R.index[-1]
    full_start = pd.Timestamp(model.full_history["from"])
    return {"last 10 years": (model.R.index[0], end, None),
            "stress weeks (S&P 500 >10% below its 1-year high), all history": (full_start, end, "stress"),
            "2022 (stocks and bonds fell together)": (pd.Timestamp("2022-01-01"), pd.Timestamp("2022-12-31"), None),
            "before 2021 (bonds usually rose when stocks fell)": (max(full_start, pd.Timestamp("2003-01-01")), pd.Timestamp("2020-12-31"), None)}


def conditional(model: Model, shocks: Dict[str, float], regime: str, w: Optional[np.ndarray] = None) -> dict:
    a, b, kind = regimes(model)[regime]
    F = weekly_frame(model, sorted(set(shocks) | {MKT}), a, b)
    if kind == "stress":
        lv = (1 + F["@" + MKT]).cumprod()
        F = F[(lv / lv.rolling(52, min_periods=4).max() - 1) < -0.10]
    if len(F) < 26:
        return {"error": f"only {len(F)} weeks of data in '{regime}'"}
    sc = ["@" + s for s in shocks]
    C = F.cov().values
    cols = list(F.columns)
    io = [cols.index(t) for t in model.names]
    is_ = [cols.index(s) for s in sc]
    S_ss = C[np.ix_(is_, is_)]
    S_os = C[np.ix_(io, is_)]
    x = np.array([shocks[s] for s in shocks])
    r = S_os @ np.linalg.solve(S_ss, x)
    for i, t in enumerate(model.names):        # a holding that IS a shocked instrument moves exactly by the shock
        if model.series.get(t) in shocks:
            r[i] = shocks[model.series[t]]
    w = model.wvec if w is None else w
    implied_mkt = shocks.get(MKT)
    if implied_mkt is None:
        Sm = C[np.ix_([cols.index("@" + MKT)], is_)]
        implied_mkt = float((Sm @ np.linalg.solve(S_ss, x))[0])
    return {"per_holding": dict(zip(model.names, r.tolist())), "weeks": int(len(F)),
            "from": F.index[0].strftime("%Y-%m-%d"), "to": F.index[-1].strftime("%Y-%m-%d"), "implied_market": implied_mkt}


def _package(model: Model, name: str, per: Dict[str, float], w: np.ndarray, value, assumptions, limitations,
             method: str, direct: Optional[Dict[str, float]] = None, market_move: Optional[float] = None) -> dict:
    contrib = {t: float(w[i] * per[t]) for i, t in enumerate(model.names)}
    total = float(sum(contrib.values()))
    by_class: Dict[str, float] = {}
    for t, c in contrib.items():
        k = D.classify(t)["asset_class"]
        by_class[k] = by_class.get(k, 0) + c
    cashlike = sum(w[i] for i, t in enumerate(model.names) if model.vol[t] < 0.02)
    res = {"name": name, "method": method, "loss": total, "loss_$": total * value if value else None,
           "per_holding": per, "contrib": contrib, "by_asset_class": by_class,
           "cash_effect": {"cash_like_share": float(cashlike),
                           "loss_on_invested_part": total / (1 - cashlike) if cashlike < 1 else 0.0},
           "assumptions": assumptions, "limitations": limitations, "market_move": market_move}
    if direct is not None:
        d_total = float(sum(w[i] * direct.get(t, 0.0) for i, t in enumerate(model.names)))
        res["correlation_effect"] = {"only_directly_hit_holdings": d_total, "spillover_through_correlation": total - d_total}
    hedge = hedge_effect(model, market_move)
    if hedge:
        res["hedge_effect"] = hedge
        res["loss_after_hedges"] = total + hedge["pnl"]
    return res


def hedge_effect(model: Model, market_move: Optional[float]) -> Optional[dict]:
    if not model.port.overlays or market_move is None:
        return None
    from . import hedges as H
    pnl = sum(H.overlay_pnl(o, market_move) for o in model.port.overlays)
    return {"pnl": pnl, "note": "option overlay held to expiry; payoff at the scenario's S&P 500 move, net of the premium paid"}


def _direct(model: Model, shocks: Dict[str, float]) -> Dict[str, float]:
    return {t: shocks[s] for t, s in model.series.items() if s in shocks}


def scenario_set(model: Model, w: Optional[np.ndarray] = None, value=None, analogs: bool = True) -> List[dict]:
    w = model.wvec if w is None else w
    out = []
    lim_lin = "linear estimate from past co-movement; crashes are often non-linear and worse in the tails"
    # A
    for reg in ("last 10 years", "stress weeks (S&P 500 >10% below its 1-year high), all history"):
        c = conditional(model, {MKT: -0.20}, reg, w)
        if "error" in c:
            continue
        out.append(_package(model, f"A. S&P 500 falls 20% ({reg})", c["per_holding"], w, value,
                            [f"S&P 500 (SPY) -20%", f"co-movement measured on {c['weeks']} weeks, {c['from']} to {c['to']}"],
                            [lim_lin], "conditional on SPY", _direct(model, {MKT: -0.20}), -0.20))
    # B
    shocks = {MKT: -0.20, "FSPTX": -0.35, "FSELX": -0.45}
    c = conditional(model, shocks, "last 10 years", w)
    out.append(_package(model, "B. Technology-led crash", c["per_holding"], w, value,
                        ["S&P 500 -20%, technology fund -35%, semiconductor fund -45% (assumed sizes; 2022 reference below)",
                         f"co-movement {c['from']} to {c['to']}"],
                        [lim_lin, "look-through holdings are not available, so tech exposure inside broad funds is measured statistically"],
                        "conditional on SPY, FSPTX, FSELX", _direct(model, shocks), -0.20))
    # C
    shocks = {MKT: -0.25, "VWEHX": -0.10, "DBC": -0.30, "IEF": 0.06}
    c = conditional(model, shocks, "stress weeks (S&P 500 >10% below its 1-year high), all history", w)
    if "error" not in c:
        out.append(_package(model, "C. Recession", c["per_holding"], w, value,
                            ["S&P 500 -25%, high-yield bonds -10% (credit stress), commodities -30% (demand falls), "
                             "7-10y Treasuries +6% (about 0.85 percentage points lower yields)",
                             f"co-movement in stress weeks {c['from']} to {c['to']}"],
                            [lim_lin, "assumes Treasuries rally; in an inflationary recession they may not (see D)"],
                            "conditional on SPY, VWEHX, DBC, IEF", _direct(model, shocks), -0.25))
    # D
    for reg, tag in (("2022 (stocks and bonds fell together)", "D1"), ("before 2021 (bonds usually rose when stocks fell)", "D2")):
        c = conditional(model, {"IEF": -0.10}, reg, w)
        if "error" in c:
            continue
        out.append(_package(model, f"{tag}. Interest-rate shock, 7-10y Treasuries -10% ({reg})", c["per_holding"], w, value,
                            ["IEF -10%, roughly +1.4 percentage points on the 10-year yield (duration about 7)",
                             f"co-movement {c['from']} to {c['to']} ({c['weeks']} weeks)"],
                            [lim_lin, "the sign of the stock-bond link changed between periods; D1 and D2 bracket it"],
                            "conditional on IEF", _direct(model, {"IEF": -0.10}), c["implied_market"]))
    # E
    sd = model.stress_days
    per = {}
    for t in model.names:
        if model.vol[t] < 0.02:
            per[t] = 0.0
            continue
        s_i = model.R[t][sd].std() if sd.sum() > 30 else model.R[t].std()
        s_m = model.m[sd].std() if sd.sum() > 30 else model.m.std()
        rho = max(0.8, model.R[t][sd].corr(model.m[sd]) if sd.sum() > 30 else 0.8)
        per[t] = float(-0.20 * rho * s_i / s_m) if model.series.get(t) != MKT else -0.20
    out.append(_package(model, "E. Correlation breakdown with a 20% S&P 500 fall", per, w, value,
                        ["every risky holding's correlation with the S&P 500 rises to at least 0.8 (bonds, gold, commodities "
                         "included); T-bills and cash still do not fall", "volatilities from stress days"],
                        ["a deliberate worst case, not an estimate of the most likely outcome"],
                        "forced correlation 0.8", None, -0.20))
    # F
    a = next((s for s in out if s["name"].startswith("A.") and "stress" in s["name"]), out[0])
    liq = model.liquidity(value)
    wl = 0.0
    for i, t in enumerate(model.names):
        c = D.classify(t)
        hs = D.HALF_SPREAD_BPS.get(c["liquidity"], 10.0) / 1e4
        wl += w[i] * (hs * D.STRESS_SPREAD_MULT + D.STRESS_NAV_DISCOUNT.get(c["asset_class"], 0.0))
    per = {t: a["per_holding"][t] for t in model.names}
    f = _package(model, "F. Liquidity stress (scenario A plus selling everything at stressed prices)", per, w, value,
                 [f"spreads {D.STRESS_SPREAD_MULT:.0f}x normal; bond-fund discounts to NAV up to 2% (assumptions)"],
                 ["no bid/ask history in the repo: spread and discount sizes are assumptions"], "A + exit cost", None, -0.20)
    f["exit_cost"] = wl
    f["loss"] = a["loss"] - wl
    f["loss_$"] = f["loss"] * value if value else None
    out.append(f)
    if analogs:
        out.extend(historical_analogs(model, w, value))
    return out


def custom_shock(model: Model, instrument: str, move: float, value=None, w=None) -> List[dict]:
    w = model.wvec if w is None else w
    res = []
    for reg in ("last 10 years", "stress weeks (S&P 500 >10% below its 1-year high), all history"):
        c = conditional(model, {instrument: move}, reg, w)
        if "error" in c:
            continue
        res.append(_package(model, f"{LABEL.get(instrument, instrument)} {move:+.0%} ({reg})", c["per_holding"], w, value,
                            [f"{instrument} {move:+.0%}", f"co-movement {c['from']} to {c['to']} ({c['weeks']} weeks)",
                             f"implied S&P 500 move {c['implied_market']:+.1%}" if c["implied_market"] is not None else ""],
                            ["linear estimate from past co-movement"], f"conditional on {instrument}",
                            _direct(model, {instrument: move}), c["implied_market"]))
    return res


def historical_analogs(model: Model, w: Optional[np.ndarray] = None, value=None, min_fall: float = 0.15) -> List[dict]:
    w = model.wvec if w is None else w
    out = []
    first = model.Rfull.index[0]
    for e in market_episodes(min_fall):
        if e["peak"] < first:
            continue
        R = model.Rfull[(model.Rfull.index > e["peak"]) & (model.Rfull.index <= e["trough"])]
        if len(R) < 3:
            continue
        per = {t: float((1 + R[t]).prod() - 1) for t in model.names}
        port = float((1 + R.values @ w).prod() - 1)   # daily-rebalanced, like the other history numbers
        res = _package(model, f"History: {e['peak']:%b %Y} to {e['trough']:%b %Y} (S&P 500 {e['fall']:+.1%})", per, w, value,
                       ["actual daily returns, constant weights rebalanced daily"],
                       ["one past path; the next crash will differ"], "historical replay", None, e["fall"])
        res["loss"] = port
        res["loss_$"] = port * value if value else None
        res["scaled_to_20"] = port * (-0.20 / e["fall"])
        res["market_fall"] = e["fall"]
        out.append(res)
    return out


def reference_2022() -> Dict[str, float]:
    P = D.prices(["SPY", "FSPTX", "FSELX", "QQQ", "IEF", "TLT", "VNQ", "DBC"])
    a = P[(P.index >= "2022-01-03") & (P.index <= "2022-10-12")]
    return {s: float(a[s].iloc[-1] / a[s].iloc[0] - 1) for s in P.columns}
