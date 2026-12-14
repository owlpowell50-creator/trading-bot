"""The two optimisers: minimum CVaR (Rockafellar-Uryasev) and mean-variance, on a matrix of past daily returns.

Both solve with CVXPY (a new dependency of this package only: `pip install cvxpy`). Without it they raise ImportError
with that instruction; nothing falls back to an approximation.

Rockafellar and Uryasev (2000), "Optimization of conditional value-at-risk", Journal of Risk 2(3): for scenarios
r_1..r_T (rows of R, simple returns) and portfolio weights w, the loss of scenario t is L_t = -r_t . w, and

    CVaR_a(w) = min over z of   z + 1 / ((1 - a) T) * sum_t max(0, L_t - z)

so minimising CVaR is one linear programme in (w, z, u):

    minimise   z + 1 / ((1 - a) T) * sum_t u_t
    subject to u_t >= -r_t . w - z,  u_t >= 0                     (u_t = the loss beyond z in scenario t)
               sum w = 1                                          (fully invested)
               0 <= w_i <= cap_i                                  (long only; cap = the locked per-ETF limit, 80%)
               mean(R) . w >= target                              (only on the frontier / matched-return portfolios)

At the optimum z is the VaR at level a and the objective is the CVaR (expected loss in the worst 1 - a of the
scenarios). Mean-variance is the same feasible set with the sample covariance as the objective (a quadratic
programme). The limits come from bot.risk_lock: long only, no leverage, no ETF above MAX_SINGLE_ASSET; this module
never loosens them, and `long_only=False` (shorts allowed, gross <= 1) is research only: such weights can never be
proposed (see proposal.py).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np

ALPHA = 0.95
RESEARCH_GROSS = 1.6        # 130/30-style bound, used only when long_only=False (never proposable)


def _cp():
    try:
        import cvxpy as cp  # noqa: WPS433
    except ImportError as e:  # pragma: no cover - depends on the machine
        raise ImportError("tools.tailrisk needs CVXPY: pip install cvxpy (it is not used anywhere else)") from e
    return cp


def limits() -> dict:
    """The locked limits that bind a portfolio here (read-only; bot.risk_lock fails closed on drift)."""
    from bot import risk_lock as RL
    cap = RL.LIMITS["MAX_SINGLE_ASSET"]
    if cap is None:
        raise RuntimeError("max_single_asset is missing from '02 - Risk Limits.md': refusing to guess a cap")
    return {"cap": float(cap), "gross": float(RL.LIMITS["MAX_GROSS_EXPOSURE"]), "long_only": bool(RL.LIMITS["LONG_ONLY"])}


def _caps(n: int, cap) -> np.ndarray:
    c = np.full(n, float(cap)) if np.isscalar(cap) else np.asarray(cap, float)
    if c.shape != (n,):
        raise ValueError("one cap per asset")
    if c.sum() < 1 - 1e-9:
        raise ValueError(f"caps sum to {c.sum():.2f}: a fully invested long-only portfolio is impossible")
    return c


def _solve(prob, cp) -> None:
    for solver in ("CLARABEL", "ECOS", "SCS", "OSQP"):
        if solver not in cp.installed_solvers():
            continue
        try:
            prob.solve(solver=solver)
        except cp.error.SolverError:
            continue
        if prob.status in ("optimal", "optimal_inaccurate"):
            return
    raise RuntimeError(f"no solver found an optimum (status {prob.status})")


def _feasible(w, mu: np.ndarray, cap: np.ndarray, long_only: bool, target: Optional[float], cp) -> list:
    cons = [cp.sum(w) == 1]
    if long_only:
        cons += [w >= 0, w <= cap]
    else:                                   # research only: with shorts and sum = 1 gross exposure is above 100%,
        cons += [w <= cap, w >= -cap, cp.norm1(w) <= RESEARCH_GROSS]   # which the locked layer forbids
    if target is not None:
        cons.append(mu @ w >= target)
    return cons


def _clean(w: np.ndarray, long_only: bool) -> np.ndarray:
    w = np.where(np.abs(w) < 1e-7, 0.0, w)
    if long_only:
        w = np.clip(w, 0.0, None)
    return w / w.sum()


def min_cvar(R: np.ndarray, alpha: float = ALPHA, cap=0.8, target: Optional[float] = None,
             long_only: bool = True) -> dict:
    """R: T x N simple daily returns (rows = past days). Returns weights, the optimum CVaR and VaR (positive = loss)."""
    cp = _cp()
    R = np.asarray(R, float)
    T, n = R.shape
    c = _caps(n, cap)
    mu = R.mean(axis=0)
    w, z, u = cp.Variable(n), cp.Variable(), cp.Variable(T)
    cons = _feasible(w, mu, c, long_only, target, cp) + [u >= 0, u >= -R @ w - z]
    prob = cp.Problem(cp.Minimize(z + cp.sum(u) / ((1 - alpha) * T)), cons)
    _solve(prob, cp)
    wv = _clean(np.asarray(w.value).ravel(), long_only)
    return {"w": wv, "cvar": float(prob.value), "var": float(z.value), "status": prob.status}


def min_variance(R: np.ndarray, cap=0.8, target: Optional[float] = None, long_only: bool = True) -> dict:
    """Markowitz on the same feasible set: minimise w' S w (S = sample covariance of the rows of R)."""
    cp = _cp()
    R = np.asarray(R, float)
    T, n = R.shape
    c = _caps(n, cap)
    mu = R.mean(axis=0)
    S = np.cov(R, rowvar=False)
    S = (S + S.T) / 2 + 1e-12 * np.eye(n)
    w = cp.Variable(n)
    prob = cp.Problem(cp.Minimize(cp.quad_form(w, cp.psd_wrap(S))), _feasible(w, mu, c, long_only, target, cp))
    _solve(prob, cp)
    wv = _clean(np.asarray(w.value).ravel(), long_only)
    return {"w": wv, "variance": float(wv @ S @ wv), "status": prob.status}


def cvar_of(port: np.ndarray, alpha: float = ALPHA) -> float:
    """The empirical CVaR the LP minimises, for a return series: mean loss of the worst (1 - a) share, with the
    fractional scenario at the boundary counted as Rockafellar-Uryasev do (so it equals the LP optimum exactly)."""
    L = np.sort(-np.asarray(port, float))[::-1]          # losses, largest first
    T = len(L)
    k = (1 - alpha) * T
    whole = int(np.floor(k))
    s = L[:whole].sum() + (k - whole) * (L[whole] if whole < T else 0.0)
    return float(s / k)


def max_return(mu: np.ndarray, cap) -> float:
    """The highest mean return any feasible long-only portfolio reaches (fill the best assets up to the cap)."""
    c = _caps(len(mu), cap)
    left, tot = 1.0, 0.0
    for i in np.argsort(-mu):
        x = min(c[i], left)
        tot += x * mu[i]
        left -= x
        if left <= 1e-12:
            break
    return float(tot)


def frontier(R: np.ndarray, kind: str, points: int = 15, alpha: float = ALPHA, cap=0.8) -> List[dict]:
    """The efficient frontier of one optimiser: from its minimum-risk portfolio up to the highest feasible mean.
    Every point is then measured both ways (CVaR and volatility), so the two frontiers can be drawn on one chart."""
    R = np.asarray(R, float)
    mu = R.mean(axis=0)
    solve = (lambda t: min_cvar(R, alpha, cap, t)) if kind == "cvar" else (lambda t: min_variance(R, cap, t))
    lo_w = solve(None)["w"]
    lo, hi = float(mu @ lo_w), max_return(mu, cap)
    out = []
    for t in np.linspace(lo, hi - 1e-9 * abs(hi), points):
        w = solve(None if t <= lo else float(t))["w"]
        port = R @ w
        out.append({"target": float(t), "w": [round(float(x), 4) for x in w], "mean": float(port.mean()),
                    "vol": float(port.std(ddof=1)), "cvar": cvar_of(port, alpha)})
    return out


def as_dict(names: Sequence[str], w: np.ndarray) -> Dict[str, float]:
    return {s: round(float(x), 4) for s, x in zip(names, w) if abs(x) >= 1e-4}
