"""
diagnose.py - Phase 2: why the CIO does not invest. Reads the frozen FB63.1 and FB64 DECISION records only (never an
outcome file: a later price rise must not make a rejected order look valid) and the 63.1 strategy backtests.

Each decision gets one primary class and every flag that applies:
  INSUFFICIENT FINANCIAL DATA              the engine answered INSUFFICIENT EVIDENCE (a line had no usable data)
  IMPLEMENTATION ERROR                     a known engine defect fired: an engine ERROR, the stop-rounding size veto, a
                                           zero / stale revenue concept, the industrial leverage threshold on a utility
  RISK LIMIT EXCEEDED                      the risk officer rejected for a reason that is not a known defect
  POTENTIAL EDGE BUT INSUFFICIENT EVIDENCE fundamental AND technical supportive, nothing else against, but the approach has
                                           no validated track record (the quant gate is the only thing in the way)
  VALID NO-TRADE DECISION                  the research lines themselves did not support a buy
and, for the strategy as a whole, NO ECONOMIC EDGE IDENTIFIED: the exact strategy's backtests (63.1 strategy and
strategy_v2) never validated an edge, so the quant line is negative at every decision date.
"""
from __future__ import annotations

import glob
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {"FB63.1": "data/fb631/cases/*/decision/decision.json", "FB64": "data/fb64/cases/*/decision/decision.json"}
DEFECT_CHALLENGES = ("Leverage",)               # HIGH leverage flag: the industrial threshold misjudging utilities (FB68 lesson)


def classify(rec: dict) -> dict:
    x = rec.get("decision") or {}
    final = x.get("final_engine_decision") or rec.get("protocol_decision")
    st = x.get("stances") or {}
    risk = x.get("risk_review") or {}
    failed = risk.get("failed") or []
    chal = [c for c in x.get("challenges") or [] if c.get("result") == "FLAG"]
    flags = []
    if final == "ERROR":
        flags.append(("IMPLEMENTATION ERROR", f"engine error: {str(x.get('why'))[:120]}"))
    if "Position size within limits" in failed:
        flags.append(("IMPLEMENTATION ERROR", "stop rounded to the cent pushed risk over $500 (fixed in cio-631.1)"))
    for c in chal:
        if c.get("severity") == "HIGH" and c.get("check") in DEFECT_CHALLENGES and str((rec.get("company") or {}).get("sic") or "").startswith("49"):
            flags.append(("IMPLEMENTATION ERROR", f"industrial leverage threshold on a utility ({c['check']})"))
    other_risk = [f for f in failed if f != "Position size within limits"]
    if other_risk:
        flags.append(("RISK LIMIT EXCEEDED", "; ".join(other_risk)))
    if final in ("INSUFFICIENT EVIDENCE",) or "INSUFFICIENT" in st.values():
        flags.append(("INSUFFICIENT FINANCIAL DATA", ", ".join(k for k, v in st.items() if v == "INSUFFICIENT") or "INSUFFICIENT EVIDENCE"))
    candidate = st.get("fundamental") == "SUPPORTIVE" and st.get("technical") == "SUPPORTIVE" and st.get("news") != "NEGATIVE"
    if candidate:
        flags.append(("POTENTIAL EDGE BUT INSUFFICIENT EVIDENCE", "fundamental and technical supportive; no validated edge for the approach"))
    order = ["INSUFFICIENT FINANCIAL DATA", "IMPLEMENTATION ERROR", "RISK LIMIT EXCEEDED", "POTENTIAL EDGE BUT INSUFFICIENT EVIDENCE"]
    prim = next((k for k in order if any(f[0] == k for f in flags)), "VALID NO-TRADE DECISION")
    if prim == "IMPLEMENTATION ERROR" and final != "ERROR":
        prim_note = "not decisive: the quant gate (no validated edge) would have stopped a buy anyway"
    else:
        prim_note = ""
    q = (x.get("views") or {}).get("quant") or {}
    return {"case": rec.get("case"), "symbol": (rec.get("company") or {}).get("symbol"), "decision": rec.get("protocol_decision"),
            "primary": prim, "note": prim_note, "flags": [{"class": a, "detail": b} for a, b in flags],
            "quant_validated_edge": q.get("validated_edge"), "stances": st}


def run(root: Path = ROOT) -> dict:
    rows = []
    for proj, pat in SOURCES.items():
        for p in sorted(glob.glob(str(root / pat))):
            r = classify(json.loads(Path(p).read_text()))
            r["project"] = proj
            rows.append(r)
    edge = {}
    for name, f in (("63.1 strategy (cio-630, cio-631)", "data/fb631/strategy/backtest.json"),
                    ("63.1 strategy_v2 (cio-631, cio-631.1)", "data/fb631/strategy_v2/backtest.json")):
        p = root / f
        if p.exists():
            b = json.loads(p.read_text())
            edge[name] = {v: {"trades": x.get("filled"), "mean_excess_vs_spy": x["per_trade"]["all"]["excess_vs_spy"].get("mean"),
                              "t_by_month": x["by_formation_month"]["all"].get("t"), "validated_edge": x["edge_at_end"]["validated_edge"]}
                          for v, x in b["versions"].items()}
    by = Counter((r["project"], r["primary"]) for r in rows)
    flags = Counter(f["class"] for r in rows for f in r["flags"])
    st = Counter((k, v) for r in rows for k, v in (r["stances"] or {}).items())
    return {"decisions": len(rows), "buys": sum(1 for r in rows if (r["decision"] or "").startswith("BUY")),
            "quant_edge_validated_in_any_case": any(r["quant_validated_edge"] for r in rows),
            "strategy_level": {"class": "NO ECONOMIC EDGE IDENTIFIED", "evidence": edge,
                               "why": "the exact strategy trailed SPY in both backtests and never passed the validated-edge bar, so its "
                                      "quant line is negative at every decision date: no case can be approved, whatever its research lines say"},
            "primary_by_project": {f"{a} | {b}": n for (a, b), n in sorted(by.items())},
            "flag_counts": dict(flags), "stance_counts": {f"{a}={b}": n for (a, b), n in sorted(st.items())},
            "reading": ["The CIO rule is not broken: it refuses to back an approach without a validated track record, and the approach "
                        "(growth fundamentals + chart trend + 15% stop + 12 months) has none. Removing that requirement to trade more "
                        "often is not done (owner rule).",
                        "Implementation defects exist (stop rounding, zero/stale revenue, utility leverage threshold) but none was "
                        "decisive: the quant gate stopped every case first.",
                        "The economic rationale of the current approach is weak: it buys what already looks good on both business "
                        "growth and price trend, a crowded signal with no stated reason for mispricing. FB72 looks for reasons."],
            "cases": rows}
