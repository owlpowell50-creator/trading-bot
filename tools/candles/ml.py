"""Pattern recognition in numpy: multinomial logistic regression and a small neural network (one hidden layer of 64
ReLU units). Both use a class-balanced cross-entropy (each class weighs the same in total), Adam, fixed seeds, and
standardisation fitted on the training rows only. No scikit-learn or torch: the runners and the owner's Mac have numpy.

    m = fit("logreg" | "mlp", X_train, y_train, n_classes)
    p = predict_proba(m, X)          # n x n_classes
    scores(y_true, y_pred, n_classes) -> accuracy, balanced accuracy, macro F1, per-class recall/precision, confusion
"""
from __future__ import annotations

from typing import Dict

import numpy as np

SEED = 17
HIDDEN = 64
L2 = 1e-4


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def _class_weights(y: np.ndarray, k: int) -> np.ndarray:
    counts = np.bincount(y, minlength=k).astype(float)
    w = np.zeros(k)
    have = counts > 0
    w[have] = len(y) / (have.sum() * counts[have])
    return w


class _Adam:
    def __init__(self, params, lr):
        self.p, self.lr, self.t = params, lr, 0
        self.m = [np.zeros_like(x) for x in params]
        self.v = [np.zeros_like(x) for x in params]

    def step(self, grads, b1=0.9, b2=0.999, eps=1e-8):
        self.t += 1
        for i, (p, g) in enumerate(zip(self.p, grads)):
            self.m[i] = b1 * self.m[i] + (1 - b1) * g
            self.v[i] = b2 * self.v[i] + (1 - b2) * g * g
            mh, vh = self.m[i] / (1 - b1 ** self.t), self.v[i] / (1 - b2 ** self.t)
            p -= self.lr * mh / (np.sqrt(vh) + eps)


def fit(kind: str, X: np.ndarray, y: np.ndarray, n_classes: int, *, epochs: int = None, seed: int = SEED,
        batch: int = 2048, lr: float = None) -> Dict:
    if kind not in ("logreg", "mlp"):
        raise ValueError("kind is 'logreg' or 'mlp'")
    if not np.isfinite(X).all():
        raise ValueError("X has missing values: drop those rows first")
    rng = np.random.default_rng(seed)
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    n, d = Z.shape
    cw = _class_weights(y, n_classes)
    sw = cw[y]
    Y = np.eye(n_classes)[y]
    if kind == "logreg":
        W = np.zeros((d, n_classes)); b = np.zeros(n_classes)
        params = [W, b]
        epochs, lr = epochs or 60, lr or 0.02
    else:
        W1 = rng.normal(0, np.sqrt(2 / d), (d, HIDDEN)); b1 = np.zeros(HIDDEN)
        W2 = rng.normal(0, np.sqrt(2 / HIDDEN), (HIDDEN, n_classes)); b2 = np.zeros(n_classes)
        params = [W1, b1, W2, b2]
        epochs, lr = epochs or 40, lr or 0.003
    opt = _Adam(params, lr)
    hist = []
    for ep in range(epochs):
        order = rng.permutation(n)
        tot = 0.0
        for i in range(0, n, batch):
            j = order[i:i + batch]
            z, yy, ww = Z[j], Y[j], sw[j][:, None]
            norm = ww.sum()
            if kind == "logreg":
                P = _softmax(z @ params[0] + params[1])
                G = ww * (P - yy) / norm
                grads = [z.T @ G + L2 * params[0], G.sum(0)]
            else:
                a = z @ params[0] + params[1]
                hdd = np.maximum(a, 0)
                P = _softmax(hdd @ params[2] + params[3])
                G = ww * (P - yy) / norm
                gh = (G @ params[2].T) * (a > 0)
                grads = [z.T @ gh + L2 * params[0], gh.sum(0), hdd.T @ G + L2 * params[2], G.sum(0)]
            tot += float(-(ww[:, 0] * np.log(np.clip((P * yy).sum(1), 1e-12, None))).sum())
            opt.step(grads)
        hist.append(tot / sw.sum())
    return {"kind": kind, "params": params, "mu": mu, "sd": sd, "n_classes": n_classes, "loss": hist,
            "epochs": epochs, "lr": lr, "seed": seed, "n_train": int(n)}


def predict_proba(m: Dict, X: np.ndarray) -> np.ndarray:
    Z = (X - m["mu"]) / m["sd"]
    p = m["params"]
    if m["kind"] == "logreg":
        return _softmax(Z @ p[0] + p[1])
    return _softmax(np.maximum(Z @ p[0] + p[1], 0) @ p[2] + p[3])


def predict(m: Dict, X: np.ndarray) -> np.ndarray:
    return predict_proba(m, X).argmax(1)


def confusion(y_true: np.ndarray, y_pred: np.ndarray, k: int) -> np.ndarray:
    cm = np.zeros((k, k), dtype=int)
    np.add.at(cm, (y_true, y_pred), 1)
    return cm


def scores(y_true: np.ndarray, y_pred: np.ndarray, k: int) -> Dict:
    cm = confusion(y_true, y_pred, k)
    support = cm.sum(1)
    predicted = cm.sum(0)
    tp = np.diag(cm).astype(float)
    recall = np.where(support > 0, tp / np.maximum(support, 1), np.nan)
    precision = np.where(predicted > 0, tp / np.maximum(predicted, 1), np.nan)
    f1 = np.where((recall + precision) > 0, 2 * recall * precision / np.maximum(recall + precision, 1e-12), 0.0)
    have = support > 0
    return {"n": int(len(y_true)), "accuracy": float(tp.sum() / max(len(y_true), 1)),
            "balanced_accuracy": float(np.nanmean(recall[have])),
            "macro_f1": float(np.mean(np.nan_to_num(f1[have]))),
            "accuracy_patterns_only": float(tp[1:].sum() / max(support[1:].sum(), 1)),
            "recall": recall.tolist(), "precision": precision.tolist(), "support": support.tolist(),
            "confusion": cm.tolist()}
