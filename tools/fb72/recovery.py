"""
recovery.py - Phase 1: recover and verify the state of FB63.0, FB63.1, FB64 and FB65 from the committed files, before
anything new is built. FB64's report numbers are recounted from the per-case files. The per-case counterfactual
returns are read ONLY to check FB64's own scorecard; no FB72 strategy uses them as evidence.
"""
from __future__ import annotations

import glob
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _j(p):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else None


def fb64() -> dict:
    sc = (_j("data/fb64/results/scorecard.json") or {}).get("scorecard") or {}
    dec, eng, d630, proc, qual, cf = Counter(), Counter(), Counter(), Counter(), Counter(), []
    for p in sorted(glob.glob(str(ROOT / "data/fb64/cases/*/decision/decision.json"))):
        d = json.loads(Path(p).read_text())
        dec[d.get("protocol_decision")] += 1
        eng[d["decision"].get("final_engine_decision")] += 1
        d630[(d.get("comparison_cio_630") or {}).get("final_engine_decision") or (d.get("comparison_cio_630") or {}).get("decision") or "?"] += 1
        case = Path(p).parents[1]
        a = _j(case.relative_to(ROOT) / "results" / "audit.json") or {}
        proc[a.get("process")] += 1
        qual[a.get("quality")] += 1
        s = _j(case.relative_to(ROOT) / "results" / "simulation.json") or {}
        o = s.get("counterfactual_candidate_order") or {}
        if o.get("excess") is not None:
            cf.append(o["excess"])
    recount = {"cases": sum(dec.values()), "decisions": dict(dec), "engine_decisions": dict(eng), "process": dict(proc), "quality": dict(qual),
               "counterfactual_n": len(cf), "counterfactual_mean_excess": sum(cf) / len(cf) if cf else None,
               "beat_by_10": sum(1 for x in cf if x > 0.10), "trailed": sum(1 for x in cf if x < 0)}
    checks = [
        ("cases", sc.get("cases"), recount["cases"]),
        ("NO TRADE", (sc.get("decisions_cio_631") or {}).get("NO TRADE"), dec.get("NO TRADE")),
        ("INSUFFICIENT EVIDENCE", (sc.get("decisions_cio_631") or {}).get("INSUFFICIENT EVIDENCE"), dec.get("INSUFFICIENT EVIDENCE")),
        ("ERROR", (sc.get("decisions_cio_631") or {}).get("ERROR"), dec.get("ERROR")),
        ("approved buys", sc.get("approved_buys"), sum(v for k, v in dec.items() if str(k).startswith("BUY"))),
        ("process GOOD", (sc.get("process") or {}).get("GOOD"), proc.get("GOOD")),
        ("process BAD", (sc.get("process") or {}).get("BAD"), proc.get("BAD")),
        ("counterfactual n", (sc.get("counterfactual_of_non_buys") or {}).get("n"), len(cf)),
        ("counterfactual mean excess", round((sc.get("counterfactual_of_non_buys") or {}).get("mean_excess_vs_spy") or 0, 6),
         round(recount["counterfactual_mean_excess"] or 0, 6)),
        ("beat SPY by > 10 points", (sc.get("counterfactual_of_non_buys") or {}).get("beat_spy_by_more_than_10_points"), recount["beat_by_10"]),
        ("trailed SPY", (sc.get("counterfactual_of_non_buys") or {}).get("trailed_spy"), recount["trailed"]),
    ]
    return {"report": "data/fb64/results/scorecard.json", "recount": recount,
            "checks": [{"item": a, "report": b, "recount": c, "match": b == c} for a, b, c in checks],
            "all_match": all(b == c for _, b, c in checks),
            "note": "counterfactual outcomes read only to verify FB64's scorecard; never evidence for an FB72 strategy"}


def fb631() -> dict:
    n = len(glob.glob(str(ROOT / "data/fb631/cases/*/decision/decision.json")))
    amend = _j("data/fb631/amendments.json") or []
    s2 = _j("data/fb631/strategy_v2/backtest.json") or {}
    return {"cases": n, "amendments": len(amend if isinstance(amend, list) else amend.get("amendments", [])),
            "strategy_v2_versions": sorted((s2.get("versions") or {}).keys()),
            "open_items": len((_j("data/fb631/results/open_items.json") or {}).get("items", []) if isinstance(_j("data/fb631/results/open_items.json"), dict)
                              else (_j("data/fb631/results/open_items.json") or []))}


def fb63() -> dict:
    a = _j("data/fb63/results/audit.json") or {}
    return {"case": "NuScale (SMR) 2025-09-30", "audit_keys": sorted(a.keys())[:8], "files": sorted(p.name for p in (ROOT / "data/fb63/results").glob("*"))}


def fb65() -> dict:
    p = ROOT / "data" / "fb64" / "results"
    improve = sorted(str(x.relative_to(ROOT)) for x in (ROOT / "state").glob("fb64/*") if x.is_file())
    return {"registry": improve, "note": "FB65 mistakes and challengers live in tools/fb64/improve.py and state/fb64/; no FB65 challenger "
                                          "was tested on cohort C (reserved)", "results_dir": str(p.relative_to(ROOT))}


def frozen_manifest() -> dict:
    """sha256 of every frozen FB63.1 / FB64 decision record, so the end of FB72 can prove none changed."""
    import hashlib
    out = {}
    for pat in ("data/fb631/cases/*/decision/decision.json", "data/fb64/cases/*/decision/decision.json", "data/fb64/protocol.json",
                "data/fb63/preregistration.json" if (ROOT / "data/fb63/preregistration.json").exists() else "data/fb63/checkpoint_63.json"):
        for p in sorted(glob.glob(str(ROOT / pat))):
            out[str(Path(p).relative_to(ROOT))] = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return out


def run() -> dict:
    return {"FB63.0": fb63(), "FB63.1": fb631(), "FB64": fb64(), "FB65": fb65(), "frozen_files": len(frozen_manifest())}
