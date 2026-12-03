"""
Shared indicator panels, computed once for the whole population (vectorized; float32).

Every value at row t uses prices up to and including day t only. The engine decides at the close of t and the
new weights earn the returns of t+1, so no indicator can see the day it trades on (tested in tests/test_evolution.py).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MOM = [10, 20, 40, 63, 126, 189, 252, 378, 504, 756, 1008, 1260]
MA = [10, 20, 50, 100, 150, 200, 250]
Z = [3, 5, 10, 20, 40, 60]
VOL = [20, 63, 126, 252]
DON = [20, 55, 100, 200]
COV = [63, 126, 252]


class Features:
    def __init__(self, m):
        self.m = m
        P = pd.DataFrame(m.prices)
        R = pd.DataFrame(m.rets)
        lp = np.log(P)
        f32 = lambda x: np.asarray(x, dtype=np.float32)  # noqa: E731
        self.mom = {L: f32(P / P.shift(L) - 1) for L in MOM}
        self.ma = {L: f32(P / P.rolling(L, min_periods=L).mean() - 1) for L in MA}
        self.z = {L: f32((lp - lp.rolling(L, min_periods=L).mean()) / lp.rolling(L, min_periods=L).std()) for L in Z}
        self.vol = {L: f32(R.rolling(L, min_periods=L).std() * np.sqrt(252)) for L in VOL}
        self.hi = {L: f32(P / P.rolling(L, min_periods=L).max() - 1) for L in DON}         # 0 at a new L-day high
        self.lo = {L: f32(P / P.rolling(L, min_periods=L).min() - 1) for L in DON}         # 0 at a new L-day low
        # oscillators on daily closes (total-return levels; the data has no daily highs/lows, so the stochastic is
        # the close-only version: where today's close sits in the last n closes)
        d = P.diff()
        self.rsi = {}
        for n in (2, 5, 14, 21):
            up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
            dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
            self.rsi[n] = f32(100 - 100 / (1 + up / dn.where(dn > 0)))
        self.stoch_k, self.stoch_d = {}, {}
        for n in (5, 14, 21):
            lo_, hi_ = P.rolling(n, min_periods=n).min(), P.rolling(n, min_periods=n).max()
            k = 100 * (P - lo_) / (hi_ - lo_).where(hi_ > lo_)
            self.stoch_k[n] = f32(k); self.stoch_d[n] = f32(k.rolling(3, min_periods=3).mean())
        self.macd, self.macd_hist = {}, {}
        for fsg in ((12, 26, 9), (6, 13, 5), (24, 52, 18)):
            f_, s_, g_ = fsg
            line = (P.ewm(span=f_, adjust=False, min_periods=s_).mean() - P.ewm(span=s_, adjust=False, min_periods=s_).mean()) / P
            sig = line.ewm(span=g_, adjust=False, min_periods=g_).mean()
            self.macd[fsg] = f32(line); self.macd_hist[fsg] = f32(line - sig)
        vix = pd.Series(m.signals["^VIX"])
        self.vix = f32(vix)
        self.vix_z = {L: f32((vix - vix.rolling(L).mean()) / vix.rolling(L).std()) for L in (20, 63, 252)}
        tnx, irx = pd.Series(m.signals["^TNX"]), pd.Series(m.signals["^IRX"])
        self.slope = f32(tnx - irx)                                                        # yield curve, points
        self.d_tnx = {L: f32(tnx - tnx.shift(L)) for L in (63, 126, 252)}
        # month-end covariance matrices (shared by the portfolio-optimisation and defensive species)
        dates = m.dates
        self.month_end = np.array([i for i in range(len(dates) - 1) if dates[i][:7] != dates[i + 1][:7]] + [len(dates) - 1])
        self.cov = {}
        Rv = m.rets
        for L in COV:
            arr = np.full((len(self.month_end), m.A, m.A), np.nan, dtype=np.float32)
            for k, t in enumerate(self.month_end):
                if t < L:
                    continue
                x = Rv[t - L + 1:t + 1]
                ok = m.avail[t]
                c = np.cov(x[:, ok], rowvar=False) * 252
                sub = np.full((m.A, m.A), np.nan)
                sub[np.ix_(ok, ok)] = c
                arr[k] = sub
            self.cov[L] = arr
        self._me_idx = np.searchsorted(self.month_end, np.arange(len(dates)), side="right") - 1   # last month-end <= t

    def cov_at(self, L: int, t: int):
        k = self._me_idx[t]
        return self.cov[L][k] if k >= 0 else None


ML_WINDOWS = (252, 504, 1008)
ML_LAMBDAS = (1.0, 10.0, 100.0)
ML_FEATSETS = ((0, 1, 2), (0, 1, 2, 3, 4), (2, 3, 4, 5), (0, 1, 2, 3, 4, 5))   # mom20, mom63, mom252, z20, vol63, ma200


def build_ml(F):
    """36 ridge models (window x lambda x feature set), refit at every month-end on past data only.

    Training rows: days s in [t-W, t-21] (every 5th day), every available asset; features at s, target = the
    asset's return from s to s+21, which ends on or before t. Prediction for month-end t uses features at t.
    """
    m = F.m
    feats = [F.mom[20], F.mom[63], F.mom[252], F.z[20], F.vol[63], F.ma[200]]
    X = np.stack([np.nan_to_num(f.astype(np.float64)) for f in feats], axis=2)            # T x A x 6
    ok = np.stack([np.isfinite(f) for f in feats], axis=2).all(2) & m.avail                # T x A
    P = m.prices
    fwd = np.full(P.shape, np.nan)
    fwd[:-21] = P[21:] / P[:-21] - 1                                                       # return s -> s+21 (used only when s+21 <= t)
    keys = [(W, lam, fs) for W in ML_WINDOWS for lam in ML_LAMBDAS for fs in range(len(ML_FEATSETS))]
    pred = np.full((len(F.month_end), len(keys), m.A), np.nan, dtype=np.float32)
    for k_me, t in enumerate(F.month_end):
        for kk, (W, lam, fs) in enumerate(keys):
            s0, s1 = t - W, t - 21
            if s0 < 0 or s1 <= s0:
                continue
            ss = np.arange(s0, s1 + 1, 5)
            cols = list(ML_FEATSETS[fs])
            xs = X[ss][:, :, cols]; ys = fwd[ss]; good = ok[ss] & np.isfinite(ys)
            if good.sum() < 50:
                continue
            xa, ya = xs[good], ys[good]
            mu, sd = xa.mean(0), xa.std(0) + 1e-9
            xa = (xa - mu) / sd
            beta = np.linalg.solve(xa.T @ xa + lam * np.eye(len(cols)), xa.T @ (ya - ya.mean()))
            xt = (X[t][:, cols] - mu) / sd
            pr = xt @ beta + ya.mean()
            pred[k_me, kk] = np.where(ok[t], pr, np.nan)
    F.ml_keys, F.ml_pred = keys, pred


def _ml_pred_at(self, t):
    if not hasattr(self, "ml_pred"):
        return None
    k = self._me_idx[t]
    return None if k < 0 else self.ml_pred[k]


Features.ml_pred_at = _ml_pred_at
