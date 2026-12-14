"""Scheduled fits and point-in-time labels.

Schedule: the models are re-fitted at the start of every quarter (the first trading day of January, April, July and
October), on every feature row dated BEFORE that day (an expanding window). The first fit is on the first trading day
of 2010, so it has seen the 2008 crash. A fit, once made, is kept in state/regime/fits.json and never redone: later
data revisions cannot rewrite what a past fit knew. Each fit labels the days from its refit date until the next one.

Plain words: every fitted state is named from its own average features (standard units of its fit window):
  stress = vol + vix_ts - ret - trend - breadth - credit
  crash          the state with the highest stress
  volatile       of the other three, the one with the highest volatility
  calm uptrend   of the last two, the one with the higher trend
  sideways       the last one
So the four words always exist, and their meaning is shown next to them (each state's average features).
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from . import features as F
from . import models as M
from . import WORDS, STATE, LABELS, TODAY, FITS

FIRST_FIT = "2010-01-01"
QUARTER_STARTS = ("01-01", "04-01", "07-01", "10-01")
METHODS = ("kmeans", "hmm")


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def refit_dates(dates: List[str], first: str = FIRST_FIT) -> List[str]:
    """The first feature day on or after each quarter start from `first` on."""
    out, y = [], int(first[:4])
    last = dates[-1]
    while f"{y}-01-01" <= last:
        for q in QUARTER_STARTS:
            q_day = f"{y}-{q}"
            if q_day < first:
                continue
            nxt = next((d for d in dates if d >= q_day), None)
            if nxt and (not out or nxt != out[-1]):
                out.append(nxt)
        y += 1
    return out


def name_states(means_z: np.ndarray) -> Dict[int, str]:
    i = {n: k for k, n in enumerate(F.NAMES)}
    m = np.asarray(means_z)
    stress = m[:, i["vol"]] + m[:, i["vix_ts"]] - m[:, i["ret"]] - m[:, i["trend"]] - m[:, i["breadth"]] - m[:, i["credit"]]
    left = list(range(len(m)))
    crash = max(left, key=lambda j: stress[j]); left.remove(crash)
    volatile = max(left, key=lambda j: m[j, i["vol"]]); left.remove(volatile)
    calm = max(left, key=lambda j: m[j, i["trend"]]); left.remove(calm)
    return {crash: "crash", volatile: "volatile", calm: "calm uptrend", left[0]: "sideways"}


def fit_at(refit: str, dates: List[str], X: np.ndarray) -> dict:
    n = sum(1 for d in dates if d < refit)
    Xf = X[:n]
    sc = M.Scaler.fit(Xf)
    Z = sc(Xf)
    km = M.kmeans(Z)
    hm = M.hmm_fit(Z)
    out = {"refit": refit, "data_from": dates[0], "data_through": dates[n - 1], "n_days": n, "scaler": sc.to_dict(),
           "fitted_at": _now(), "features": list(F.NAMES)}
    for meth, means, extra in (("kmeans", km["centroids"], {"centroids": km["centroids"].tolist(), "sse": km["sse"]}),
                               ("hmm", hm["means"], M.to_lists(hm) | {"loglik": hm["loglik"], "iterations": hm["iterations"]})):
        names = name_states(means)
        raw = sc.mean + np.asarray(means) * sc.std
        share = (np.bincount(km["labels"], minlength=M.K) / n if meth == "kmeans" else hm["smoothed"].mean(axis=0))
        out[meth] = extra | {"names": {str(j): w for j, w in names.items()},
                             "states": {w: {"features": F.describe(raw[j]), "share_of_fit_days": round(float(share[j]), 3)}
                                        for j, w in names.items()}}
    return out


def load_fits(path: Path = FITS) -> Dict[str, dict]:
    return json.loads(path.read_text()) if path.exists() else {}


def label_all(dates: List[str], X: np.ndarray, fits: Dict[str, dict]) -> List[dict]:
    """One row per day from the first refit on: both models' words and the HMM's filtered probabilities."""
    refits = sorted(fits)
    rows = []
    for a, b in zip(refits, refits[1:] + ["9999-12-31"]):
        f = fits[a]
        sc = M.Scaler(f["scaler"]["mean"], f["scaler"]["std"])
        end = sum(1 for d in dates if d < b)
        start = sum(1 for d in dates if d < a)
        if end <= start:
            continue
        Z = sc(X[:end])
        km = M.kmeans_assign(Z[start:end], f["kmeans"]["centroids"])
        alpha = M.hmm_filter(Z, f["hmm"])[start:end]          # forward pass from the first day; row t uses days <= t
        kn = {int(j): w for j, w in f["kmeans"]["names"].items()}
        hn = {int(j): w for j, w in f["hmm"]["names"].items()}
        for t in range(end - start):
            p = {hn[j]: float(alpha[t, j]) for j in range(M.K)}
            rows.append({"date": dates[start + t], "kmeans": kn[int(km[t])], "hmm": hn[int(np.argmax(alpha[t]))],
                         **{f"p_{w.replace(' ', '_')}": round(p[w], 4) for w in WORDS}, "fit": a})
    return rows


def run(closes: Optional[dict] = None, fits_path: Path = FITS, labels_path: Path = LABELS, today_path: Path = TODAY,
        write: bool = True) -> dict:
    closes = closes or F.load_closes()
    FT = F.build(closes)
    dates, X = FT["dates"], FT["X"]
    fits = load_fits(fits_path) if write or fits_path.exists() else {}
    new = []
    for r in refit_dates(dates):
        if r not in fits:
            fits[r] = fit_at(r, dates, X)
            new.append(r)
    rows = label_all(dates, X, fits)
    last = rows[-1]
    i = dates.index(last["date"])
    cur = fits[last["fit"]]
    today = {
        "date": last["date"], "label": last["hmm"], "model": "hmm",
        "kmeans_label": last["kmeans"], "models_agree": last["hmm"] == last["kmeans"],
        "probabilities": {w: last[f"p_{w.replace(' ', '_')}"] for w in WORDS},
        "features": F.describe(X[i]), "feature_names": F.PLAIN,
        "fit": {"refit": cur["refit"], "data_through": cur["data_through"], "n_days": cur["n_days"],
                "next_refit": "first trading day of the next quarter"},
        "state_means": {m: cur[m]["states"] for m in METHODS},
        "since": _since(rows),
        "built": _now(),
        "note": "A description of the market at the last close, from the HMM (filtered: no later data). "
                "It is not a trading signal; no bot reads it to trade. Regime switching is a strategy change: "
                "version gate and the owner's approval first.",
    }
    if write:
        STATE.mkdir(parents=True, exist_ok=True)
        fits_path.write_text(json.dumps(fits, sort_keys=True, separators=(",", ":")) + "\n")
        with labels_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        today_path.write_text(json.dumps(today, indent=2))
    return {"today": today, "rows": rows, "new_fits": new, "fits": fits, "n_feature_days": len(dates)}


def _since(rows: List[dict]) -> str:
    lab = rows[-1]["hmm"]
    d = rows[-1]["date"]
    for r in reversed(rows):
        if r["hmm"] != lab:
            break
        d = r["date"]
    return d


def digest(rows: List[dict]) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]
