"""Part B, measurement: the gap between implied volatility and the volatility that followed.

Data (already in the repository, no new download): data/loop/prices.csv daily closes of ^GSPC (from 1970), ^VIX (the
Cboe 30-day implied vol of the S&P 500, from 1990), ^VIX3M (from 2006), SPY, QQQ, BIL. Optional:
data/volsurface/vxn.csv (^VXN, the Nasdaq-100 30-day implied vol, from the same Yahoo route the repo already uses)
for QQQ.

  realised_fwd[t]  sqrt(252/21 * sum of the next 21 daily squared log returns): what the 30 calendar days after
                   day t actually delivered (21 trading days ~ the VIX's 30 calendar days)
  gap[t]           VIX[t]/100 - realised_fwd[t], in vol points (positive = implied was higher)
  var_gap[t]       (VIX/100)^2 - realised_fwd^2, the payoff per unit variance notional of a variance swap seller,
                   before costs (the VIX is close to, not exactly, a tradable 30-day variance swap rate)

The expected realised vol for "implied high relative to expected" is a HAR model (Corsi 2009) of the next 21 days'
realised vol on the last day's, week's and month's realised vol, fitted by least squares ONLY on days whose 21-day
target ends by 2020-12-31. Its coefficients are frozen before any later day is looked at.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Dict, List, Optional


ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "loop" / "prices.csv"
VXN = ROOT / "data" / "volsurface" / "vxn.csv"
H = 21
FIT_END, VAL_END, HOLDOUT_END = "2020-12-31", "2022-12-31", "2025-11-28"
WINDOWS = {"fit (to 2020)": ("1990-01-01", FIT_END), "validation 2021-22": ("2021-01-01", VAL_END),
           "holdout 2023 to Nov 2025": ("2023-01-01", HOLDOUT_END), "replay Dec 2025 on": ("2025-12-01", "2099-12-31")}
CRASHES = {"2008 crisis (Sep-Dec 2008)": ("2008-09-01", "2008-12-31"),
           "2008 full bear (Oct 2007-Mar 2009)": ("2007-10-09", "2009-03-09"),
           "2020 Covid crash (Feb 19-Apr 30)": ("2020-02-19", "2020-04-30"),
           "2022 bear market (Jan-Oct)": ("2022-01-03", "2022-10-12"),
           "Feb 2018 volatility spike": ("2018-01-26", "2018-02-28"),
           "Aug 2015 flash fall": ("2015-08-17", "2015-09-30"),
           "Aug 2024 carry unwind": ("2024-07-16", "2024-08-30"),
           "Apr 2025 tariff fall": ("2025-03-25", "2025-04-30")}


def load(symbols=("^GSPC", "^VIX", "^VIX3M", "SPY", "QQQ", "BIL"), path: Path = PRICES) -> Dict[str, Dict[str, float]]:
    want = set(symbols)
    out: Dict[str, Dict[str, float]] = {s: {} for s in symbols}
    with open(path) as f:
        for r in csv.DictReader(f):
            s = r["symbol"]
            if s in want:
                try:
                    out[s][r["date"]] = float(r["adjclose"] or r["close"])
                except (TypeError, ValueError):
                    continue
    if VXN.exists():
        out["^VXN"] = {}
        with open(VXN) as f:
            for r in csv.DictReader(f):
                try:
                    out["^VXN"][r["date"]] = float(r["close"])
                except (TypeError, ValueError, KeyError):
                    continue
    return out


def realised_forward(dates: List[str], closes: List[float], h: int = H) -> List[Optional[float]]:
    lr = [None] + [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    out: List[Optional[float]] = []
    for t in range(len(dates)):
        if t + h >= len(dates):
            out.append(None)
            continue
        ss = sum(lr[i] ** 2 for i in range(t + 1, t + h + 1))
        out.append(math.sqrt(252.0 / h * ss))
    return out


def har_features(closes: List[float]) -> List[Optional[tuple]]:
    """(rv_day, rv_week, rv_month) known at the close of day t, annualised."""
    lr = [0.0] + [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    sq = [x * x for x in lr]
    cs = [0.0]
    for x in sq:
        cs.append(cs[-1] + x)
    out: List[Optional[tuple]] = []
    for t in range(len(closes)):
        if t < 22:
            out.append(None)
            continue
        d = math.sqrt(252 * sq[t])
        w = math.sqrt(252 * (cs[t + 1] - cs[t - 4]) / 5)
        m = math.sqrt(252 * (cs[t + 1] - cs[t - 21]) / 22)
        out.append((d, w, m))
    return out


def fit_har(dates, feats, target, fit_end: str = FIT_END, h: int = H) -> dict:
    """OLS on rows whose target window ends by fit_end (the target of day t ends on day t+h)."""
    X, y = [], []
    for t, (d, f, z) in enumerate(zip(dates, feats, target)):
        if f is None or z is None or t + h >= len(dates) or dates[t + h] > fit_end:
            continue
        X.append([1.0, *f])
        y.append(z)
    beta = _lstsq(X, y)
    pred = [sum(b * x for b, x in zip(beta, row)) for row in X]
    my = sum(y) / len(y)
    r2 = 1 - sum((a - b) ** 2 for a, b in zip(y, pred)) / sum((a - my) ** 2 for a in y)
    return {"beta": [round(float(b), 6) for b in beta], "n": len(y), "r2": round(r2, 4), "fit_end": fit_end,
            "first": dates[0], "names": ["const", "rv_day", "rv_week", "rv_month"]}


def _lstsq(X, y):
    """Least squares by the normal equations (4 columns), Gaussian elimination with partial pivoting; no numpy."""
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] + [sum(r[i] * v for r, v in zip(X, y))] for i in range(k)]
    for i in range(k):
        piv = max(range(i, k), key=lambda r: abs(A[r][i]))
        A[i], A[piv] = A[piv], A[i]
        if abs(A[i][i]) < 1e-15:
            raise ValueError("singular design matrix")
        for r in range(k):
            if r != i:
                f = A[r][i] / A[i][i]
                A[r] = [a - f * b for a, b in zip(A[r], A[i])]
    return [A[i][k] / A[i][i] for i in range(k)]


def har_forecast(beta: List[float], f) -> Optional[float]:
    if f is None:
        return None
    return max(0.0, beta[0] + beta[1] * f[0] + beta[2] * f[1] + beta[3] * f[2])


def panel(px: Dict[str, Dict[str, float]], index: str = "^GSPC", ivol: str = "^VIX") -> dict:
    """Aligned daily rows on the implied-vol index's days."""
    dates = sorted(d for d in px[ivol] if d in px[index])
    closes = [px[index][d] for d in dates]
    iv = [px[ivol][d] / 100.0 for d in dates]
    rv = realised_forward(dates, closes)
    feats = har_features(closes)
    return {"dates": dates, "closes": closes, "iv": iv, "rv_fwd": rv, "feats": feats}


def _stats(xs: List[float]) -> dict:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    n = len(s)
    mean = sum(s) / n
    return {"n": n, "mean": round(mean, 4), "median": round(s[n // 2], 4), "share_positive": round(sum(x > 0 for x in s) / n, 3),
            "p05": round(s[int(n * 0.05)], 4), "worst": round(s[0], 4)}


def measure(P: dict, beta: List[float], spread_cut: Optional[float] = None) -> dict:
    """Gap statistics by window, by year, by VIX bucket and by the HAR spread; worst 21-day stretches."""
    d, iv, rv = P["dates"], P["iv"], P["rv_fwd"]
    rows = []
    for t in range(len(d)):
        if rv[t] is None:
            continue
        f = har_forecast(beta, P["feats"][t])
        rows.append({"date": d[t], "iv": iv[t], "rv": rv[t], "gap": iv[t] - rv[t], "var_gap": iv[t] ** 2 - rv[t] ** 2,
                     "har": f, "spread": None if f is None else iv[t] - f})
    out = {"windows": {}, "by_year": {}, "by_vix": {}, "by_spread": {}, "worst": []}
    for name, (a, b) in WINDOWS.items():
        g = [r for r in rows if a <= r["date"] <= b]
        out["windows"][name] = {"gap": _stats([r["gap"] for r in g]), "var_gap": _stats([r["var_gap"] for r in g]),
                                "mean_iv": round(sum(r["iv"] for r in g) / len(g), 4) if g else None,
                                "mean_rv": round(sum(r["rv"] for r in g) / len(g), 4) if g else None}
    for r in rows:
        out["by_year"].setdefault(r["date"][:4], []).append(r["gap"])
    out["by_year"] = {y: {"mean_gap": round(sum(v) / len(v), 4), "share_positive": round(sum(x > 0 for x in v) / len(v), 3)}
                      for y, v in sorted(out["by_year"].items())}
    for lo, hi in ((0, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .40), (.40, 9)):
        g = [r["gap"] for r in rows if lo <= r["iv"] < hi and r["date"] <= HOLDOUT_END]
        out["by_vix"][f"{lo * 100:.0f}-{hi * 100:.0f}" if hi < 9 else f"{lo * 100:.0f}+"] = _stats(g)
    if spread_cut is not None:
        for name, (a, b) in WINDOWS.items():
            g = [r for r in rows if a <= r["date"] <= b and r["spread"] is not None]
            out["by_spread"][name] = {"high": _stats([r["gap"] for r in g if r["spread"] > spread_cut]),
                                      "low": _stats([r["gap"] for r in g if r["spread"] <= spread_cut])}
    w = sorted((r for r in rows if r["date"] <= HOLDOUT_END), key=lambda r: r["gap"])
    seen = []
    for r in w:                        # worst gaps, at most one per month
        if r["date"][:7] in {x["date"][:7] for x in seen}:
            continue
        seen.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k in ("date", "iv", "rv", "gap")})
        if len(seen) == 10:
            break
    out["worst"] = seen
    out["crashes"] = {}
    for name, (a, b) in CRASHES.items():
        g = [r for r in rows if a <= r["date"] <= b]
        out["crashes"][name] = _stats([r["gap"] for r in g])
    out["series"] = [{"date": r["date"], "iv": round(r["iv"], 4), "rv": round(r["rv"], 4)} for r in rows]
    return out


def fit_spread_cut(P: dict, beta: List[float], fit_end: str = FIT_END) -> float:
    """The median of VIX - HAR forecast over the fit window: the pre-registered 'implied is high' line."""
    xs = []
    for t, d in enumerate(P["dates"]):
        if t + H >= len(P["dates"]) or P["dates"][t + H] > fit_end:
            continue
        f = har_forecast(beta, P["feats"][t])
        if f is not None:
            xs.append(P["iv"][t] - f)
    xs.sort()
    return round(xs[len(xs) // 2], 5)
