"""K-Means and a Gaussian hidden Markov model, written out in numpy (no scikit-learn or hmmlearn in the runners).

Both are fitted on standardised features of a fit window that ends before the day they label. Labelling is
point in time:
  K-Means  the nearest centroid of the latest scheduled fit (distance in the fit window's standard units)
  HMM      the FILTERED state probability P(state on day t | features up to day t), from the forward pass only;
           the smoothed (forward-backward) probabilities use later days and are used only inside the fit
Deterministic: fixed seeds, so the same data always gives the same fit.
"""
from __future__ import annotations

import math
from typing import Dict, Optional

import numpy as np

K = 4
SEED = 7
RIDGE = 1e-3          # added to every covariance diagonal (standard units), keeps a state from collapsing


class Scaler:
    def __init__(self, mean, std):
        self.mean, self.std = np.asarray(mean, float), np.asarray(std, float)

    @classmethod
    def fit(cls, X):
        s = X.std(axis=0)
        return cls(X.mean(axis=0), np.where(s > 0, s, 1.0))

    def __call__(self, X):
        return (np.asarray(X, float) - self.mean) / self.std

    def to_dict(self):
        return {"mean": self.mean.tolist(), "std": self.std.tolist()}


# ---------------------------------------------------------------- K-Means

def kmeans(Z: np.ndarray, k: int = K, seed: int = SEED, restarts: int = 10, iters: int = 300) -> dict:
    """Lloyd's algorithm with k-means++ starts; the restart with the lowest within-cluster sum of squares wins."""
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        c = [Z[rng.integers(len(Z))]]
        for _ in range(k - 1):
            d2 = np.min(((Z[:, None, :] - np.array(c)[None]) ** 2).sum(-1), axis=1)
            c.append(Z[rng.choice(len(Z), p=d2 / d2.sum())])
        C = np.array(c)
        for _ in range(iters):
            lab = np.argmin(((Z[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
            new = np.array([Z[lab == j].mean(axis=0) if np.any(lab == j) else C[j] for j in range(k)])
            if np.allclose(new, C):
                break
            C = new
        lab = np.argmin(((Z[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        sse = float(((Z - C[lab]) ** 2).sum())
        if best is None or sse < best["sse"]:
            best = {"centroids": C, "sse": sse, "labels": lab}
    return best


def kmeans_assign(Z: np.ndarray, centroids) -> np.ndarray:
    C = np.asarray(centroids, float)
    return np.argmin(((np.atleast_2d(Z)[:, None, :] - C[None]) ** 2).sum(-1), axis=1)


# ---------------------------------------------------------------- Gaussian HMM

def _logpdf(Z, means, covs):
    T, d = Z.shape
    out = np.empty((T, len(means)))
    for j, (m, S) in enumerate(zip(means, covs)):
        L = np.linalg.cholesky(S)
        y = np.linalg.solve(L, (Z - m).T)
        out[:, j] = -0.5 * (y ** 2).sum(0) - np.log(np.diag(L)).sum() - 0.5 * d * math.log(2 * math.pi)
    return out


def _forward(logB, pi, A):
    """Scaled forward pass: alpha[t] = P(state_t | z_1..t); returns alphas and the log-likelihood."""
    T, k = logB.shape
    mx = logB.max(axis=1, keepdims=True)
    B = np.exp(logB - mx)
    alpha = np.empty((T, k))
    c = np.empty(T)
    a = pi * B[0]
    c[0] = a.sum()
    alpha[0] = a / c[0]
    for t in range(1, T):
        a = (alpha[t - 1] @ A) * B[t]
        if not a.sum() > 0:                 # every reachable state has ~0 density: restart from this day's densities
            a = B[t] / k
        c[t] = a.sum()
        alpha[t] = a / c[t]
    return alpha, float(np.log(c).sum() + mx.sum()), B, c


def _backward(B, A, c):
    T, k = B.shape
    beta = np.empty((T, k))
    beta[-1] = 1.0
    for t in range(T - 2, -1, -1):
        beta[t] = (A @ (B[t + 1] * beta[t + 1])) / c[t + 1]
    return beta


def hmm_fit(Z: np.ndarray, k: int = K, seed: int = SEED, iters: int = 200, tol: float = 1e-4,
            init: Optional[dict] = None) -> dict:
    """Baum-Welch for a Gaussian HMM with full covariances, started from K-Means (or `init`)."""
    T, d = Z.shape
    if init is None:
        km = kmeans(Z, k, seed)
        lab = km["labels"]
        means = km["centroids"].copy()
        covs = np.array([np.cov(Z[lab == j].T) + RIDGE * np.eye(d) if np.sum(lab == j) > d else np.eye(d) for j in range(k)])
        A = np.full((k, k), 0.02 / (k - 1))
        np.fill_diagonal(A, 0.98)
        pi = np.bincount(lab, minlength=k) / T
    else:
        means, covs, A, pi = (np.array(init[x], float) for x in ("means", "covs", "A", "pi"))
    prev = -np.inf
    ll = prev
    for it in range(iters):
        logB = _logpdf(Z, means, covs)
        alpha, ll, B, c = _forward(logB, pi, A)
        beta = _backward(B, A, c)
        gamma = alpha * beta
        gamma /= gamma.sum(axis=1, keepdims=True)
        xi = A * (alpha[:-1].T @ (B[1:] * beta[1:] / c[1:, None]))
        A = xi / xi.sum(axis=1, keepdims=True) + 1e-8       # no transition is ever exactly impossible
        A /= A.sum(axis=1, keepdims=True)
        pi = gamma[0] + 1e-12
        pi /= pi.sum()
        w = gamma.sum(axis=0) + 1e-12
        means = (gamma.T @ Z) / w[:, None]
        covs = np.array([((gamma[:, j, None] * (Z - means[j])).T @ (Z - means[j])) / w[j] + RIDGE * np.eye(d) for j in range(k)])
        if it > 0 and ll - prev < tol * abs(prev) * 1e-2:      # relative gain below 1e-6: converged
            break
        prev = ll
    return {"means": means, "covs": covs, "A": A, "pi": pi, "loglik": float(ll), "iterations": it + 1,
            "smoothed": gamma}


def hmm_filter(Z: np.ndarray, model: dict) -> np.ndarray:
    """P(state_t | z_1..t) for every t: forward pass only, so day t's answer uses nothing after day t."""
    logB = _logpdf(np.atleast_2d(Z), np.asarray(model["means"]), np.asarray(model["covs"]))
    alpha, _, _, _ = _forward(logB, np.asarray(model["pi"]), np.asarray(model["A"]))
    return alpha


def to_lists(model: dict) -> Dict[str, list]:
    return {k: np.asarray(v).tolist() for k, v in model.items() if k in ("means", "covs", "A", "pi", "centroids")}
