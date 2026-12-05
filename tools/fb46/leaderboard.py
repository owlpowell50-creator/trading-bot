"""Head of Financial Model Evaluation: forecast accuracy by task, read from the hash-chained learning journal.

Each forecaster is scored only on its own task with a task-specific metric and its sample size. Nothing is
re-scored retrospectively: forecasts are read as registered; an outcome without its forecast is ignored.
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
from datetime import datetime, timezone
from typing import Dict, List

from .common import ROOT, STATE

CLASSES = ("target", "stop", "neither")


def journal() -> List[dict]:
    p = STATE / "learn" / "journal.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def probability_forecasts(J=None) -> List[dict]:
    J = journal() if J is None else J
    fc = {j["id"]: j for j in J if j["kind"] == "forecast"}
    out = []
    for j in J:
        if j["kind"] != "forecast_outcome" or j["ref"] not in fc:
            continue
        f = fc[j["ref"]]
        if f["seq"] > j["seq"]:
            continue                                   # an outcome recorded before its forecast cannot be scored
        p = f["data"]["probabilities"]
        out.append({"id": f["id"], "forecaster": f["data"].get("forecaster"), "registered": f["data"].get("registered_at"),
                    "p": {c: float(p.get(c, 0)) for c in CLASSES}, "outcome": j["data"]["outcome"]})
    return out


def brier(p: Dict[str, float], o: str) -> float:
    return sum((p[c] - (1.0 if c == o else 0.0)) ** 2 for c in CLASSES)


def score(rows: List[dict], seed: int = 46) -> dict:
    n = len(rows)
    if n == 0:
        return {"n": 0}
    b = [brier(r["p"], r["outcome"]) for r in rows]
    ll = [-math.log(max(1e-6, r["p"][r["outcome"]])) for r in rows]
    # climatology baseline: the base rates of outcomes seen BEFORE each forecast (no peeking)
    cb, counts = [], {c: 1.0 for c in CLASSES}
    for r in sorted(rows, key=lambda r: r["registered"] or ""):
        tot = sum(counts.values())
        cb.append(brier({c: counts[c] / tot for c in CLASSES}, r["outcome"]))
        counts[r["outcome"]] += 1
    acc = sum(1 for r in rows if max(CLASSES, key=lambda c: r["p"][c]) == r["outcome"]) / n
    rng = random.Random(seed)
    bss = []
    for _ in range(1000):
        idx = [rng.randrange(n) for _ in range(n)]
        mb, mc = st.mean(b[i] for i in idx), st.mean(cb[i] for i in idx)
        bss.append(1 - mb / mc if mc else 0)
    bss.sort()
    cal = []
    for lo, hi in ((0, 0.2), (0.2, 0.35), (0.35, 0.5), (0.5, 1.01)):
        grp = [r for r in rows if lo <= r["p"]["target"] < hi]
        if grp:
            cal.append({"p_target": f"{lo:.2f}-{min(hi, 1):.2f}", "n": len(grp), "mean_forecast": st.mean(r["p"]["target"] for r in grp),
                        "observed": sum(r["outcome"] == "target" for r in grp) / len(grp)})
    calstop = []
    for lo, hi in ((0, 0.4), (0.4, 0.55), (0.55, 0.7), (0.7, 1.01)):
        grp = [r for r in rows if lo <= r["p"]["stop"] < hi]
        if grp:
            calstop.append({"p_stop": f"{lo:.2f}-{min(hi, 1):.2f}", "n": len(grp), "mean_forecast": st.mean(r["p"]["stop"] for r in grp),
                            "observed": sum(r["outcome"] == "stop" for r in grp) / len(grp)})
    return {"n": n, "brier": st.mean(b), "climatology_brier": st.mean(cb), "brier_skill": 1 - st.mean(b) / st.mean(cb),
            "brier_skill_ci95": (bss[25], bss[974]), "log_loss": st.mean(ll), "argmax_accuracy": acc,
            "outcome_rates": {c: sum(r["outcome"] == c for r in rows) / n for c in CLASSES},
            "mean_forecast": {c: st.mean(r["p"][c] for r in rows) for c in CLASSES}, "calibration_target": cal, "calibration_stop": calstop}


def strategy_expectations(J=None) -> List[dict]:
    """Each version's stated expectation (avg R a trade, written in its decision records) against what its trades did."""
    J = J or journal()
    dec = {j["id"]: j["data"] for j in J if j["kind"] == "decision" and j["data"].get("action") == "enter"}
    outs = {j["ref"]: j["data"] for j in J if j["kind"] == "outcome"}
    amend = {j["ref"].split("~")[0]: j["data"]["changes"] for j in J if j["kind"] == "amendment" and "~OUT" in j["ref"]}
    by: Dict[str, dict] = {}
    for k, d in dec.items():
        o = outs.get(k)
        if not o or o.get("r") is None:
            continue
        r = amend.get(k, {}).get("r", o["r"])
        v = by.setdefault(d.get("version", "?"), {"expected": (d.get("expected") or {}).get("avg_r"),
                                                    "source": (d.get("expected") or {}).get("source"), "r": []})
        v["r"].append(r)
    out = []
    for ver, v in by.items():
        n = len(v["r"])
        m = st.mean(v["r"])
        se = st.stdev(v["r"]) / math.sqrt(n) if n > 1 else float("nan")
        out.append({"version": ver, "expected_avg_r": v["expected"], "realized_avg_r": m, "n": n,
                    "ci95": (m - 1.96 * se, m + 1.96 * se) if n > 1 else None,
                    "consistent": (v["expected"] is None) or (n > 1 and m - 1.96 * se <= v["expected"] <= m + 1.96 * se),
                    "source": v["source"]})
    return out


def news_bands() -> dict:
    p = STATE / "news" / "assessments.jsonl"
    if not p.exists():
        return {"forecasts": 0}
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    vb = [r for r in rows if (r.get("data") or {}).get("vol_bands")]
    return {"forecasts": len(vb), "first": min((r["recorded_at"] for r in vb), default=None),
            "matured": 0, "note": "volatility bands (next session, one week) registered by FB43 on 5 Dec; none has reached its horizon yet"}


def leaderboard() -> dict:
    J = journal()
    pf = probability_forecasts(J)
    by = {}
    for r in pf:
        by.setdefault(r["forecaster"], []).append(r)
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "probability_forecasters": {k: score(v) for k, v in by.items()},
            "strategy_expectations": strategy_expectations(J), "news_volatility_bands": news_bands(),
            "not_scored": ["equity research, valuation and macro forecasts: none are registered with a horizon yet",
                           "technical analyst (FB45): not on main yet"]}
