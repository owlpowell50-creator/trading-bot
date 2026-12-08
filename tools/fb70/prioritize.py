"""prioritize.py - research priority from recorded facts (Phase 7). No component is a probability of profit; each is
0-3 and says what it rests on. The budget caps what is registered per run."""
from __future__ import annotations

from tools.fb70 import evidence as EV
from tools.fb70 import protocol as PR


def components(cand: dict, known: dict, overlap_symbols: set, causal_ids: set) -> dict:
    det = cand["detector"]
    # amendment 2: economic significance is the company's size (market value at the formation month), not the size of
    # the move - an extreme ratio is more often a tiny denominator than an important company
    mv = (cand.get("metrics") or {}).get("market_value")
    sig = 3 if mv and mv >= 10e9 else 2 if mv and mv >= 2e9 else 1
    prior = [x for x in known.values() if str(x.get("subject_id")) == str(cand.get("subject_id"))]
    novelty = 3 if not prior else 2 if all(x.get("detector") != det for x in prior) else 1
    mech = 2 if cand.get("causal_links") else 1
    if cand.get("causal_links") and any(c in causal_ids for c in cand["causal_links"]):
        mech = 3 if cand.get("documented_link") else 2
    ev = cand.get("evidence") or []
    has_missing = any(x["class"] == "MISSING EVIDENCE" for x in ev)
    no_acc = any(x["class"] == "VERIFIED FINANCIAL FACT" and "(accession not recorded)" in (x.get("source") or "") for x in ev)
    completeness = 3 - int(has_missing) - int(no_acc)
    testability = 3 if cand.get("subject_type") == "company" else 2
    downside = min(3, len(cand.get("alternatives") or []))
    overlap = 1 if (cand.get("symbol") in overlap_symbols) else 0
    cost = 1 if cand.get("subject_type") == "company" else 2
    return {"evidence": EV.strength(ev), "economic_significance": sig, "novelty": novelty, "mechanism": mech,
            "completeness": completeness, "testability": testability, "downside": downside, "overlap": overlap, "cost": cost}


def score(comp: dict) -> int:
    return sum(PR.PRIORITY_WEIGHTS[k] * v for k, v in comp.items())


def route(cand: dict, comp: dict) -> tuple:
    if comp["completeness"] < 2:
        return "GATHER EVIDENCE", "data incomplete: complete the evidence before reasoning about it"
    kinds = {a["kind"] for a in cand.get("alternatives") or []}
    if "recent combination (identity changed)" in kinds:
        return "GATHER EVIDENCE", "the company's identity changed recently: compare with its accounting predecessor first"
    if "acquisition or merger" in kinds or "acquired growth" in kinds:
        return "GATHER EVIDENCE", "assets jumped: rule out an acquisition before reading the change as organic"
    return "TO BOT 2", "verified data, alternatives listed: ready for BOT 2's reasoning and debate"


def apply_budget_split(cands: list, cap: int = None, new_cap: int = None) -> tuple:
    """Amendment 3: detectors added by an amendment get their own cap in the month the amendment applies to."""
    nd = set(PR.NEW_DETECTOR_CAP["detectors"])
    k1, p1 = apply_budget([c for c in cands if c["detector"] not in nd], cap)
    k2, p2 = apply_budget([c for c in cands if c["detector"] in nd], PR.NEW_DETECTOR_CAP["cap"] if new_cap is None else new_cap)
    return k1 + k2, p1 + p2


def apply_budget(cands: list, cap: int = None) -> tuple:
    """(kept, parked) in priority order under PR.BUDGET; `cap` = what is left of the formation month's budget after
    earlier runs of the same month (amendment 2: the budget is per formation month, not per run)."""
    B = PR.BUDGET
    cap = B["candidates_per_run"] if cap is None else max(0, min(cap, B["candidates_per_run"]))
    kept, parked, per_det, per_co = [], [], {}, {}
    # ties: the larger company first (amendment 2), then detector and subject
    for c in sorted(cands, key=lambda c: (-c["priority"]["score"], -((c.get("metrics") or {}).get("market_value") or 0),
                                          c["detector"], str(c.get("subject_id")))):
        d, s = c["detector"], str(c.get("subject_id"))
        if len(kept) >= cap:
            parked.append((c, "run budget"))
        elif per_det.get(d, 0) >= B["per_detector"]:
            parked.append((c, "detector budget"))
        elif per_co.get(s, 0) >= B["per_company"]:
            parked.append((c, "company budget"))
        else:
            kept.append(c)
            per_det[d] = per_det.get(d, 0) + 1
            per_co[s] = per_co.get(s, 0) + 1
    return kept, parked
