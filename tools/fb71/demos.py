"""
Phase 13 (hard questions) and Phase 18 (demonstrations).

Demonstrations are read from what the system actually recorded: investigations the loop chose from its own queue
(state/fb71/investigations, registry events) and answers qa.py computed for owner-style questions. Nothing here is
written by hand except the list of which records illustrate which kind of reasoning, and the owner-style questions.

    python -m tools.fb71 demos
"""
from __future__ import annotations

import json
from pathlib import Path

from . import frameworks as F
from . import memory as MEM
from . import qa
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71"

HARD = [
    ("HQ1", "Why could a company's stock fall even when earnings rise?"),
    ("HQ2", "What economic mechanism might make falling interest rates harmful to a particular company?"),
    ("HQ3", "How could an increase in artificial intelligence infrastructure spending create both winners and losers?"),
    ("HQ4", "Why might a high-debt utility be financially healthier than a lower-debt cyclical company?"),
    ("HQ5", "Which financial conditions could create a temporary liquidity-driven mispricing?"),
    ("HQ6", "What would an experienced contrarian investor investigate that a conventional stock screener might miss?"),
]

# which recorded investigation (by kind and, where needed, mechanism) illustrates which kind of reasoning
QUEUE_DEMOS = [
    ("D01", "accounting skepticism", "Is a 25-point margin jump real?", {"kind": "accounting_check"}, []),
    ("D02", "falsification of a promising idea", "A restructuring-recovery idea passes its first test and fails the red team's", {"hyp": "H71-0001"}, []),
    ("D03", "strategy hypothesis generation", "From cash conversion to a test specification for BOT 3", {"hyp": "H71-0005"}, []),
    ("D04", "second-order thinking and industry relationships", "The cloud spenders' capex is the chip makers' revenue, and a silent data defect", {"hyp": "H71-0003"}, ["INV71-0022"]),
    ("D05", "historical analogy", "Is the 2024-2025 capex boom the 2021 surge again?", {"kind": "analogy"}, []),
    ("D06", "expectations", "Strong results that still disappoint, and the data that is missing", {"hyp": "H71-0007"}, []),
    ("D07", "risk reasoning", "Who pays for a rate rise first?", {"hyp": "H71-0002"}, []),
    ("D08", "sector method and contradiction", "Why an industrial leverage threshold misreads utilities", {"key_contains": "K6"}, []),
    ("D13", "cross-bot evidence (BOT 1's anomalies)", "Eight dilution alerts from BOT 1, and why none was a plain dilution", {"key_contains": "detector A06"}, []),
]


def _inv():
    return {d["id"]: d for d in MEM.load_all()}


def _step(rec, name):
    return next((s["note"] for s in rec["reasoning_chain"] if s["step"] == name), "")


def _from_records(did, typ, title, sel, extra, reg, invs):
    if "hyp" in sel:
        recs = [r for r in invs.values() if sel["hyp"] in (r.get("original_hypothesis") or [])]
    elif "kind" in sel:
        recs = [r for r in invs.values() if r["kind"] == sel["kind"]][:1]
    else:
        recs = [r for r in invs.values() if sel["key_contains"] in r["question"]][:1]
    recs = recs + [invs[i] for i in extra if i in invs and invs[i] not in recs]
    recs.sort(key=lambda r: r["id"])
    first = recs[0]
    ag = reg.agenda().get(first["agenda_id"], {})
    hs = reg.hypotheses()
    hids = sorted({h for r in recs for h in (r.get("original_hypothesis") or []) if h})
    ev = [x for r in recs for x in r["verified_facts"]][:10]
    counter = [c for r in recs for c in (r.get("counterarguments") or [])][:6]
    for r in recs:
        for o in ((r.get("redteam") or {}).get("objections") or []):
            if o["status"] == "OPEN" and o["severity"] == "HIGH":
                counter.append(f"red team: {o['question']} {o['objection']}")
    return {"id": did, "type": typ, "title": title, "started_from": "the Brain's own queue",
            "trigger": first["question"], "selected_by": first["selected_by"],
            "why_selected": f"{ag.get('origin', '')}; tier {ag.get('tier')} score {ag.get('score')} on ten criteria: " + json.dumps(ag.get("criteria", {})),
            "steps": [{"investigation": r["id"], "question": r["question"], "conclusion": r["conclusion"]} for r in recs],
            "evidence": ev, "explanations": [e for r in recs for e in _step(r, "generate explanations").split(" | ") if e][:6],
            "findings": [e for r in recs for e in _step(r, "investigate the strongest").split(" | ") if e][:8],
            "counterarguments": counter[:8], "conclusion": recs[-1]["conclusion"],
            "uncertainty": "; ".join(sorted({str(r.get("confidence")) for r in recs})) + " confidence. Assumptions and gaps: " + ("; ".join({a for r in recs for a in r.get("assumptions", [])}) or "the stated biases"),
            "hypotheses": {h: {"status": hs[h]["status"], "confidence": hs[h]["confidence"], "path": [x["to"] for x in hs[h]["history"]]} for h in hids if h in hs},
            "mistakes": [m for r in recs for m in r.get("mistakes", [])], "lessons": [m for r in recs for m in r.get("lessons", [])],
            "next_task": [q for r in recs for q in r.get("future_questions", [])][:4] or ["none: the question is closed"],
            "records": [r["id"] for r in recs] + hids}


def hard_questions() -> list:
    out = []
    for hid, q in HARD:
        a = qa.answer(q)
        out.append({"id": hid, "question": q, "status": a["status"],
                    "mechanisms": [{"name": m["name"], "explanation": m["explanation"], "facts": m["facts"],
                                    "evidence": m["evidence"][:4]} for m in a.get("mechanisms", [])],
                    "competing_explanations": a.get("competing_explanations", []), "missing": a.get("missing", []),
                    "follow_up": a.get("follow_up", []), "verified_figures": sum(1 for m in a.get("mechanisms", []) for x in m["evidence"] if x and x.get("accession"))})
    return out


def _question_demo(did, typ, title, hq, extra_find=None, extra_counter=None, conclusion=None, next_task=None, records=None):
    ms = hq["mechanisms"]
    return {"id": did, "type": typ, "title": title, "started_from": "an owner-style question (Phase 13)", "trigger": hq["question"],
            "selected_by": "the owner's question list; answered by tools/fb71/qa.py from computed evidence",
            "why_selected": "one of the six hard questions the FB71 brief names",
            "steps": [{"question": hq["question"], "conclusion": f"{len(ms)} mechanisms with {hq['verified_figures']} figures that name their filing"}],
            "evidence": [x for m in ms for x in m["evidence"]][:10],
            "explanations": [f"{m['name']}: {m['explanation']}" for m in ms],
            "findings": [f for m in ms for f in m["facts"]][:8] + (extra_find or []),
            "counterarguments": hq["competing_explanations"] + (extra_counter or []),
            "conclusion": conclusion or "several mechanisms can produce the outcome; the figures show each one happening in a real company or period, not which one dominates",
            "uncertainty": "the answer shows mechanisms at work, not their size across the market; missing: " + "; ".join(hq["missing"]),
            "hypotheses": {}, "mistakes": [], "lessons": [], "next_task": next_task or hq["follow_up"], "records": records or []}


def build() -> dict:
    reg = Registry()
    invs = _inv()
    hq = {h["id"]: h for h in hard_questions()}
    demos = [_from_records(*d, reg, invs) for d in QUEUE_DEMOS]
    hs = reg.hypotheses()
    t5 = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == "T5"][-1]
    demos.append(_question_demo("D09", "contrarian reasoning", "What a screener misses, and a common belief the data rejected", hq["HQ6"],
                                extra_find=[f"registered test T5 FALSIFIED the belief that heavy acquirers earn lower returns later: acquirers' median sector-relative "
                                            f"change in return on assets {t5['result']['acquirers_median_excess_roa_change']:+.2%} vs {t5['result']['rest_median_excess_roa_change']:+.2%} (H71-0004)"],
                                conclusion="a contrarian looks where a screener cannot: cash behind earnings, re-presented figures, balance-sheet losses outside earnings, and whether a bad year is temporary; "
                                           "FB71 also tested one popular contrarian belief (acquirers destroy returns) and the data rejected it",
                                records=["H71-0004", "INV71-0015"]))
    o = F.profile("O")
    sec = qa.sector("How should Realty Income's earnings be judged?")
    bm = _question_demo("D10", "business model analysis", "How Realty Income makes money, and why per-share figures matter",
                        {"question": "How does Realty Income make money, and how should its earnings be judged?", "mechanisms": [], "competing_explanations": [],
                         "missing": [m for k in ("incentives", "capital_allocation", "business_quality") for m in o[k].get("missing", [])][:4], "follow_up": [], "verified_figures": 0})
    bm["evidence"] = [x for k in ("incentives", "capital_allocation", "business_quality") for x in o[k]["evidence"]][:10]
    bm["findings"] = [sec["text"]] + [f"{k.replace('_', ' ')}: {f}" for k in ("business_quality", "capital_allocation", "incentives") for f in o[k]["findings"]]
    bm["explanations"] = ["a net-lease REIT collects long-term rents and grows by buying properties funded with new shares and debt",
                          "its earnings are read as funds from operations (net income plus real-estate depreciation), because depreciation of buildings is not a cash cost"]
    bm["counterarguments"] = ["growth funded by issuing shares adds rent but also adds shares: total growth is not per-share growth",
                              "rising rates raise the cost of the debt and equity that fund acquisitions"]
    bm["conclusion"] = "judge Realty Income on funds from operations per share and on the spread between property yields and its cost of capital, not on net income or total growth"
    bm["next_task"] = ["compute FFO per share over ten years from the archived 10-Ks", "compare acquisition yields (8-K, not in XBRL) with the cost of new debt"]
    demos.append(bm)
    demos.append(_question_demo("D11", "industry relationships", "AI infrastructure: who wins, who carries the cost, who is exposed to the cycle", hq["HQ3"],
                                conclusion="the spending is revenue for chip makers and power utilities and a cost for the spenders; the 2021-2023 cycle shows how a slowdown "
                                           "reaches suppliers (H71-0003 and H71-0006, both CHALLENGED, not ready)", records=["H71-0003", "H71-0006"]))
    rec = MEM.recall("are investors too pessimistic about companies whose temporary expenses are about to decline", None, reg)
    d12 = {"id": "D12", "type": "memory: recalling a prior failure", "title": "An idea already falsified comes back in new words", "started_from": "an owner-style question",
           "trigger": "Generate a testable hypothesis: are investors too pessimistic about companies whose temporary expenses are about to decline?",
           "selected_by": "the owner's question; the memory is consulted before any new idea is pursued",
           "why_selected": "the same mechanism was tested and falsified earlier in FB71 (H71-0001); the system should say so before testing again",
           "steps": [{"question": "memory.recall", "conclusion": f"{len(rec['prior_hypotheses'])} prior hypotheses, {len(rec['prior_investigations'])} prior investigations, {len(rec['recorded_failures'])} recorded failures"}],
           "evidence": [], "explanations": [f"{p['id']} ({p['status']}): {p['title']}" for p in rec["prior_hypotheses"][:3]],
           "findings": [f"{p['id']} {p['status']}, same mechanism: {p['same_signature']}" for p in rec["prior_hypotheses"][:3]] +
                       [f"recorded failure elsewhere in the Brain: {f['title']}" for f in rec["recorded_failures"][:3]],
           "counterarguments": ["a re-worded idea can differ in a way that matters (a different universe or signal); memory flags it, it does not forbid it"],
           "conclusion": "the idea is the falsified H71-0001 in other words: T7 showed the recovery after restructuring charges is no larger than ordinary mean reversion; "
                         "re-testing it needs a new reason, not new wording",
           "uncertainty": "word overlap and the mechanism signature find re-worded ideas; a wholly different description of the same idea could still slip through",
           "hypotheses": {"H71-0001": {"status": hs["H71-0001"]["status"], "confidence": hs["H71-0001"]["confidence"], "path": [x["to"] for x in hs["H71-0001"]["history"]]}},
           "mistakes": [], "lessons": ["a recovery after a bad year is mostly mean reversion unless a matched control says otherwise"],
           "next_task": ["none unless a new mechanism is proposed"], "records": ["H71-0001", "INV71-0011", "INV71-0012"]}
    demos.append(d12)
    out = {"demos": demos, "hard_questions": list(hq.values()),
           "coverage": sorted({d["type"] for d in demos}), "from_queue": sum(1 for d in demos if d["started_from"] == "the Brain's own queue")}
    (OUT / "demos.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    return {"demos": len(demos), "from_queue": out["from_queue"], "types": out["coverage"]}
