"""Prospective evaluation of shadow forecasts (Financial Brain 67.0, phase 17). Reads the journal only.

Shadow forecast accuracy is not trading profitability: no order, cost or fill is involved here, and paper trading is
evaluated separately (PROJECT REALITY ledgers)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Optional

from bot.learn.core import Log


def wilson(k: int, n: int, z: float = 1.96) -> Optional[tuple]:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def evaluate(path: Path, as_of: Optional[str] = None) -> dict:
    from bot.reality import forward as F
    L = Log(path)
    if not path.exists():
        return {"journal": str(path), "forecasts": 0, "status": "NO FORECASTS", "note": "no shadow forecast has been registered"}
    ok, probs = L.verify()
    recs = L.load()
    preds = {r["id"]: r for r in recs if r["kind"] == "prediction"}
    amends = {}
    for r in recs:
        if r["kind"] == "amendment":
            amends.setdefault(r.get("ref"), []).append(r)
    res = {r.get("ref"): r for r in recs if r["kind"] == "resolution"}
    rows, missing, invalid, abstain, versions = [], [], [], 0, {}
    for pid, p in preds.items():
        d = p["data"]
        valid = d["valid"] and not any(a["data"].get("changes", {}).get("valid") is False for a in amends.get(pid, []))
        versions[d["strategy"]] = versions.get(d["strategy"], 0) + 1
        if not valid:
            invalid.append({"id": pid, "problems": d.get("problems") or [p_ for a in amends.get(pid, []) for p_ in a["data"].get("changes", {}).get("problems", [])]})
            continue
        if d["outcome"].get("kind") == "abstain":
            abstain += 1
            continue
        r = res.get(pid)
        if r is None:
            if as_of and d["horizon_end"] <= as_of:
                missing.append(pid)
            continue
        if not r["data"]["valid"]:
            invalid.append({"id": pid, "problems": r["data"].get("problems")})
            continue
        ex = r["data"]["observed"]["return"]
        hit = (ex > 0) == (d["outcome"]["value"] == "up")
        rows.append({"id": pid, "excess": ex, "hit": hit, "probabilities": d["outcome"].get("probabilities")})
    n, k = len(rows), sum(1 for x in rows if x["hit"])
    cal = [(x["probabilities"], "up" if x["excess"] > 0 else "down") for x in rows if x["probabilities"]]
    mean_ex = sum(x["excess"] for x in rows) / n if n else None
    sd = math.sqrt(sum((x["excess"] - mean_ex) ** 2 for x in rows) / (n - 1)) if n > 1 else None
    return {"journal": str(path), "chain_intact": ok, "chain_problems": probs[:3], "forecasts": len(preds),
            "directional_calls": len(preds) - abstain - len(invalid), "abstentions": abstain, "invalid": invalid,
            "resolved": n, "missing_outcomes": missing,
            "coverage": round(n / (len(preds) - len(invalid)), 4) if len(preds) - len(invalid) else None,
            "directional_accuracy": round(k / n, 4) if n else None, "accuracy_95ci": wilson(k, n),
            "calibration_brier": F.brier(cal) if cal else None, "calibration_note": None if cal else "no probability was claimed by any forecast",
            "mean_excess_vs_spy": mean_ex, "excess_sd": sd,
            "excess_95ci": (round(mean_ex - 1.96 * sd / math.sqrt(n), 4), round(mean_ex + 1.96 * sd / math.sqrt(n), 4)) if sd and n > 1 else None,
            "model_versions": versions, "rule_compliance": f"{len(preds) - len(invalid)} of {len(preds)} forecasts valid under the journal's rules",
            "status": "EVALUATED" if n else "NO RESOLVED FORECASTS",
            "note": "shadow accuracy only; not executable trading profitability (no costs, fills or orders); paper trading is evaluated by PROJECT REALITY"}
