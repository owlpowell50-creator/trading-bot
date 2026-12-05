"""Candidate portfolios B-E next to the current one (A), with robustness checks.

No expected-return forecasts are used. B, C and D are built from risk alone (caps, minimum variance on a
shrunk covariance, equal risk contributions). E keeps as much broad-equity exposure as explicit limits allow.
Every candidate is then re-measured on bootstrap resamples and on each half of the history.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D, scenarios as SC
from .engine import TD, Model, drawdown

MENU = ["SPY", "EFA", "IEF", "TLT", "GLD", "VNQ", "DBC", "BIL"]
GROWTH = {"SPY": 0.7, "EFA": 0.3}
CAP_B = 0.25          # B: no risky holding above 25%
CAP = 0.40            # C, D, E: no single holding above 40%
E_MAX_STRESS_LOSS = 0.15   # E: loss in scenario A (stress co-movement) at most 15%
E_MAX_DRAWDOWN = 0.25      # E: worst historical fall at most 25% (the long-term bot's own halt level)
COST_BPS = 10              # per side, from 02 - Risk Limits.md (cost_bps)


def menu_model(port: D.Portfolio, lookback_years: float = 10.0) -> Model:
    held_series = {D.resolve(h.ticker)[0] for h in port.holdings if h.ticker != D.CASH}
    extra = [s for s in MENU if s not in held_series]
    hs = [D.Holding(h.ticker, h.weight, h.shares, h.value) for h in port.holdings] + [D.Holding(s, 0.0) for s in extra]
    p = D.Portfolio(port.name + " + menu", hs, port.total_value, port.account, port.as_of, port.source, port.hypothetical)
    return Model(p, lookback_years)


def project(v: np.ndarray, upper: np.ndarray) -> np.ndarray:
    lo, hi = v.min() - 1, v.max() + 1
    for _ in range(100):
        lam = (lo + hi) / 2
        s = np.clip(v - lam, 0, upper).sum()
        lo, hi = (lam, hi) if s > 1 else (lo, lam)
    return np.clip(v - (lo + hi) / 2, 0, upper)


def min_variance(S: np.ndarray, upper: np.ndarray) -> np.ndarray:
    n = len(S)
    w = project(np.ones(n) / n, upper)
    eta = 1 / (2 * np.linalg.eigvalsh(S).max())
    for _ in range(20000):
        w2 = project(w - eta * 2 * S @ w, upper)
        if np.abs(w2 - w).max() < 1e-12:
            break
        w = w2
    return w


def erc(S: np.ndarray) -> np.ndarray:
    w = 1 / np.sqrt(np.diag(S))
    w /= w.sum()
    for _ in range(5000):
        rc = w * (S @ w)
        w2 = w * np.sqrt(rc.mean() / rc)
        w2 /= w2.sum()
        if np.abs(w2 - w).max() < 1e-13:
            break
        w = w2
    return w


def candidates(mm: Model) -> Dict[str, np.ndarray]:
    names = mm.names
    w0 = mm.wvec.copy()
    risky = np.array([mm.vol[t] >= 0.02 for t in names])
    Ssh = mm.cov_shrunk.values
    out = {"A. Current": w0}
    # B: cap risky holdings at 25%, hand the excess equally to risky menu assets under the cap
    w = w0.copy()
    for _ in range(50):
        over = risky & (w > CAP_B + 1e-12)
        ex = (w[over] - CAP_B).sum()
        if ex <= 1e-12:
            break
        w[over] = CAP_B
        room = risky & (w < CAP_B - 1e-12)
        w[room] += ex / room.sum()
    out["B. Lower concentration"] = w
    # C: minimum variance (shrunk covariance), every holding <= 40%; cash and the T-bill fund are one bucket
    # (cash's weight is held through the T-bill fund) so the bucket is capped at 40% too
    up = np.full(len(names), CAP)
    if D.CASH in names and any(D.resolve(t)[0] == "BIL" for t in names):
        up[names.index(D.CASH)] = 0.0
    out["C. Defensive (minimum variance)"] = min_variance(Ssh, up)
    # D: equal risk contributions across risky assets; keep today's cash-like share
    cash_share = w0[~risky].sum()
    idx = np.where(risky)[0]
    wr = erc(Ssh[np.ix_(idx, idx)])
    w = np.zeros(len(names))
    w[idx] = wr * (1 - cash_share)
    cidx = np.where(~risky)[0]
    if cash_share > 0:
        w[cidx] = w0[cidx]
    else:
        w[idx] = wr
    out["D. Risk-balanced (equal risk contributions)"] = w
    # E: most equity exposure that stays inside explicit limits
    full_erc = np.zeros(len(names))
    full_erc[idx] = wr
    g = np.zeros(len(names))
    for s, x in GROWTH.items():
        g[names.index(_holding_for(mm, s))] += x
    best = full_erc
    for lam in np.arange(0, 1.0001, 0.01):
        w = (1 - lam) * full_erc + lam * g
        if w.max() > CAP + 1e-9:
            break
        sl = stress_loss(mm, w)
        dd = drawdown(pd.Series(np.cumprod(1 + mm.Rfull.values @ w), mm.Rfull.index))["max_drawdown"]
        if sl > -E_MAX_STRESS_LOSS and dd > -E_MAX_DRAWDOWN:
            best = w
        else:
            break
    out["E. Growth with risk limits"] = best
    return out


def _holding_for(mm: Model, series: str) -> str:
    for t, s in mm.series.items():
        if s == series:
            return t
    raise KeyError(series)


def stress_loss(mm: Model, w: np.ndarray) -> float:
    b = mm.beta_stress.fillna(mm.beta).values
    return float(-0.20 * (b @ w))


def bootstrap(mm: Model, w0: np.ndarray, w: np.ndarray, n: int = 300, block: int = 21, seed: int = 42) -> dict:
    R = mm.R.values
    T = len(R)
    rng = np.random.default_rng(seed)
    better_vol = better_es = both = 0
    for _ in range(n):
        starts = rng.integers(0, T - block, size=T // block + 1)
        idx = np.concatenate([np.arange(s, s + block) for s in starts])[:T]
        x = R[idx]
        a, b = x @ w0, x @ w
        va, vb = a.std(), b.std()
        qa, qb = np.quantile(a, 0.01), np.quantile(b, 0.01)
        ea, eb = a[a <= qa].mean(), b[b <= qb].mean()
        better_vol += vb < va
        better_es += eb > ea
        both += (vb < va) and (eb > ea)
    half = len(R) // 2
    halves = []
    for part in (slice(0, half), slice(half, None)):
        a, b = R[part] @ w0, R[part] @ w
        dda = (np.cumprod(1 + a) / np.maximum.accumulate(np.cumprod(1 + a)) - 1).min()
        ddb = (np.cumprod(1 + b) / np.maximum.accumulate(np.cumprod(1 + b)) - 1).min()
        halves.append({"vol_lower": bool(b.std() < a.std()), "drawdown_smaller": bool(ddb > dda)})
    return {"resamples": n, "block_days": block, "share_lower_vol": better_vol / n, "share_lower_es99": better_es / n,
            "share_both": both / n, "halves": halves}


def evaluate(mm: Model, value: Optional[float] = None) -> List[dict]:
    cands = candidates(mm)
    w0 = cands["A. Current"]
    sample = mm.cov_sample.values
    hist_years = len(mm.Rfull) / TD
    out = []
    for name, w in cands.items():
        w = np.where(np.abs(w) < 1e-6, 0, w)
        w = w / w.sum()
        sc = {s["name"]: s for s in SC.scenario_set(mm, w, value)}
        pick = lambda pre: next((s["loss"] for k, s in sc.items() if k.startswith(pre)), None)
        rp = mm.Rfull.values @ w
        lv = np.cumprod(1 + rp)
        dd = drawdown(pd.Series(lv, mm.Rfull.index))
        vol = math.sqrt(w @ sample @ w)
        turnover = 0.5 * np.abs(w - w0).sum()
        rcs = w * (sample @ w) / vol if vol > 0 else w * 0
        row = {"name": name, "weights": {t: float(x) for t, x in zip(mm.names, w) if x > 1e-6},
               "hhi": float((w ** 2).sum()), "effective_n": float(1 / (w ** 2).sum()),
               "largest": float(w.max()), "vol": vol, "vol_shrunk": math.sqrt(w @ mm.cov_shrunk.values @ w),
               "beta": float(mm.beta.values @ w), "stress_loss_A": stress_loss(mm, w),
               "risk_share_max": float((rcs / vol).max()) if vol > 0 else 0.0,
               "diversification_ratio": float((w * mm.vol.values).sum() / vol) if vol > 0 else None,
               "scenarios": {"A (10y)": pick("A. S&P 500 falls 20% (last"), "A (stress)": pick("A. S&P 500 falls 20% (stress"),
                             "B tech": pick("B."), "C recession": pick("C."), "D1 rates 2022": pick("D1."),
                             "D2 rates pre-2021": pick("D2."), "E corr. breakdown": pick("E."), "F liquidity": pick("F."),
                             "2008": pick("History: Oct 2007"), "2020": pick("History: Feb 2020"), "2022": pick("History: Jan 2022")},
               "hist_cagr": float(lv[-1] ** (1 / hist_years) - 1), "hist_max_drawdown": dd["max_drawdown"],
               "hist_from": mm.full_history["from"], "turnover": float(turnover),
               "trade_cost_$": float(2 * turnover * value * COST_BPS / 1e4) if value else None,
               "trade_cost_share": float(2 * turnover * COST_BPS / 1e4)}
        if name != "A. Current":
            row["robustness"] = bootstrap(mm, w0, w)
            row["verdict"] = _verdict(name, row, out[0])
        out.append(row)
    return out


def _verdict(name: str, row: dict, base: dict) -> str:
    rb = row["robustness"]
    halves_ok = all(h["vol_lower"] and h["drawdown_smaller"] for h in rb["halves"])
    if name.startswith("E."):
        ok = row["largest"] <= CAP + 1e-9 and row["stress_loss_A"] > -E_MAX_STRESS_LOSS and row["hist_max_drawdown"] > -E_MAX_DRAWDOWN
        return ("WITHIN LIMITS: the limits hold on the full history; a higher future return is not established"
                if ok else "REJECTED: breaks its own limits")
    if rb["share_both"] >= 0.9 and halves_ok:
        return "SUPPORTED as a risk reduction (lower volatility and tail loss in >=90% of resamples and in both halves)"
    if rb["share_both"] >= 0.6:
        return "NOT SUFFICIENTLY SUPPORTED: lower risk in most resamples but not robustly"
    return "NOT SUPPORTED: does not reliably lower risk"
