"""
Persistent failure learning (FB71.1): every meaningful failure becomes a LESSON event in the FB71 registry (append-only,
hash-chained), with

  what_happened        the failure, with its numbers
  why                  the cause
  explanation_status   SUPPORTED (the cause was shown, with the evidence named) | PLAUSIBLE (consistent, not shown) | UNKNOWN
  do_differently       what the Brain now does instead
  enforced_by          the code, test or check that makes it happen, or "not enforced: a retrieval reminder only"
  applies_to           kinds of investigation and tags (data, mechanism, company) it is retrieved for

Sources (harvested, never rewritten; a lesson is corrected by a new LESSON event that names the one it supersedes):
  FB71's own corrections, falsified hypotheses, investigation mistakes, held-out failures and post-evaluation changes;
  BOT 1's rebuttal of an FB71 verdict and BOT 1's FB70 amendments (data artifacts it learnt to block);
  FB65's mistake classes (BOT 2's FB64 work); the owner's ledger (dead strategies, with their evidence).

relevant(item) returns the lessons for an investigation before it starts; the loop records which were consulted.

    python -m tools.fb71 lessons
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from . import memory as MEM
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]

TAGS = {  # word stems in a question or idea -> lesson tags
    "capex": ["capex", "capital expenditure", "construction"], "shares": ["share", "dilution", "issuance", "buyback"],
    "identity": ["ticker", "cik", "spin", "listing", "ipo", "merger", "identity"], "margin": ["margin"],
    "acquisition": ["acqui", "merger", "deal"], "restructuring": ["restructur", "recovery", "bad year", "temporary"],
    "expectations": ["expect", "consensus", "estimate", "surprise", "beat"], "accruals": ["accrual", "cash conversion", "cash flow", "earnings quality"],
    "rates": ["rate", "yield", "interest", "debt"], "base rate": ["hit rate", "slowdown", "episode", "cycle"], "sample": ["sample", "correlation", "years"],
    "utilities": ["utilit"], "momentum": ["momentum", "trend", "breakout", "moving average"], "macro filter": ["recession", "macro", "vix", "crash", "yield curve"],
    "reversal": ["revers", "mean reversion", "oversold", "pullback"], "fallback concept": ["fallback", "productiveassets"],
    "growth": ["growth", "acceleration", "revenue"], "valuation": ["valuation", "multiple", "earnings yield", "cheap"],
    "price": ["return", "price", "stock"], "process": ["seal", "commit", "registered", "freeze"],
}


def tags_of(text: str) -> set:
    t = (text or "").lower()
    return {k for k, ws in TAGS.items() if any(w in t for w in ws)}


def _clean(t):
    """Registry records never use the words the registry bans; a quoted text keeps its meaning with a neutral word."""
    from .registry import BANNED
    sub = {"profitable": "profit-making", "approved strategy": "adopted strategy", "guaranteed": "certain"}
    return BANNED.sub(lambda m: sub.get(m.group(0).lower(), "[removed]"), t)


def _lesson(key, kind, what, why, status, evidence, do, enforced, kinds, tags, source):
    what, why, do = _clean(str(what)), _clean(str(why)), _clean(str(do))
    return {"key": key, "kind": kind, "what_happened": what, "why": why, "explanation_status": status, "explanation_evidence": evidence,
            "do_differently": do, "enforced_by": enforced, "applies_to": {"kinds": kinds, "tags": sorted(tags)}, "source": source}


def harvest_fb71(reg: Registry) -> list:
    out = []
    for e in reg.of_type("TEST_CORRECTION"):
        d = e["data"]
        out.append(_lesson(f"fb71:correction:{e['key']}", "data artifact", f"registered test {e['key']} ran on a different sample than registered: {d['defect']}",
                           "a missing company was skipped instead of stopping the test; share classes and new CIKs break ticker lookups", "SUPPORTED",
                           ", ".join(d["supersedes_investigations"]) + f"; verdict {d['superseded_result_verdict']} -> {d['corrected_verdict']}",
                           "a named company missing from a sample stops the test; compute growth over companies reporting in both years",
                           "mechanisms.t4 raises; tests/test_fb71.py Evidence.test_a_registered_spender_cannot_go_missing_silently",
                           ["mechanism", "followup_test", "challenge", "causal"], {"identity", "sample", "capex"}, f"registry TEST_CORRECTION {e['key']}"))
    hs = reg.hypotheses()
    for h in hs.values():
        if h["status"] == "FALSIFIED":
            last = [x for x in h["history"] if x["to"] == "FALSIFIED"][-1]
            out.append(_lesson(f"fb71:falsified:{h['id']}", "falsified hypothesis", f"{h['id']} ({h['title']}) was falsified: {last['reason']}",
                               "the intuition matched a pattern that a control or the data did not support", "SUPPORTED", f"registry {h['id']}; test {h['fundamental_test']['id']}",
                               "an idea with the same mechanism needs a new reason (different universe, signal or control) before it is re-tested",
                               "memory.recall maps re-worded ideas to the falsified mechanism", ["mechanism", "bot1_ideas", "owner_question", "challenge"],
                               tags_of(h["title"] + " " + h["economic_mechanism"]), f"registry {h['id']}"))
    for r in MEM.load_all():
        for m in r.get("mistakes", []):
            t = tags_of(m + " " + r["question"])
            key = f"fb71:mistake:{r['id']}:{hashlib.sha256(m.encode()).hexdigest()[:8]}"
            out.append(_lesson(key, "investigation mistake", m, r.get("lessons", [""])[0] or "see the investigation", "SUPPORTED" if r.get("supersedes") or r["kind"] in ("bot1_package", "correction", "identity_gap") else "PLAUSIBLE",
                               r["id"], (r.get("lessons") or ["record the cause and check it before the next similar investigation"])[0],
                               "not enforced: a retrieval reminder only" if r["kind"] not in ("identity_gap", "correction") else "loop programs (identity gap, correction)",
                               [r["kind"], "bot1_ideas", "mechanism"], t, f"investigation {r['id']}"))
    for a in reg.agenda().values():
        for x in a.get("history", []):
            if "previous run stopped before recording" in str(x.get("reason")):
                out.append(_lesson(f"fb71:interrupted:{a['id']}", "software failure", f"a research-loop run stopped half-way through {a['id']} ({a['question'][:120]}): "
                                   "a verdict's wording tripped the registry's banned-word check and the exception escaped the loop",
                                   "the loop caught only permission errors; a failing investigation left its queue item IN PROGRESS", "SUPPORTED", f"agenda {a['id']} history",
                                   "the loop records any error as the investigation's outcome, blocks the item, and resumes an interrupted item on the next run",
                                   "loop.investigate (error containment) and loop.run (resume)", ["bot1_ideas", "mechanism", "challenge", "causal"], {"process"}, f"agenda {a['id']}"))
    return out


def harvest_eval() -> list:
    from .benchrun import POST_EVAL
    out = []
    for x in POST_EVAL:
        out.append(_lesson(f"fb71:heldout:{x['item']}", "reasoning failure" if "crash" not in x["failure"] else "software failure",
                           f"held-out benchmark item {x['item']}: {x['failure']}", x["failure"], "SUPPORTED", "state/fb71/bench_runs.jsonl",
                           x["change"], "the change itself (after the held-out run; not measured on held-out data)" if x["change"] != "none: left as a known weakness of the originality check (title and body word overlap)" else "not enforced: known weakness",
                           ["owner_question", "mechanism", "bot1_ideas"], tags_of(x["failure"] + " " + x["change"]), "tools/fb71/benchrun.py POST_EVAL"))
    return out


def harvest_bot1() -> list:
    out = []
    p = ROOT / "state" / "fb70" / "registry.jsonl"
    if not p.exists():
        return out
    for l in p.read_text().splitlines():
        r = json.loads(l)
        b = r["body"]
        if b.get("kind") == "amendment":
            out.append(_lesson(f"fb70:amendment:{r['recorded_at']}", "data artifact (BOT 1)", b["what"][:400], b["why"][:400], "SUPPORTED", "state/fb70/registry.jsonl (BOT 1)",
                               "apply the same block when reading BOT 1's ideas or similar FB71 screens", "BOT 1's tools/fb70 artifacts; FB71 bot1ideas.artifacts",
                               ["bot1_ideas", "mechanism", "earnings_quality"], tags_of(b["what"]) | {"fallback concept"} if "Productive" in b["what"] else tags_of(b["what"]),
                               f"FB70 amendment {r['recorded_at']}"))
    out.append(_lesson("fb70:rebuttal:D70-0052", "interpretation error", "FB71 rejected D70-0052 (Pinterest) for a fallback capex concept that appears only in FY2023, which the detector does not compare",
                       "the artifact rule looked at every capex figure in the idea, not only the two compared years", "SUPPORTED", "INV71-0034; BOT 1 FB70 registry 18:56 UTC",
                       "an artifact check looks only at the figures the claim actually compares", "bot1ideas.artifacts (compared years only)",
                       ["bot1_ideas"], {"capex", "fallback concept"}, "BOT 1 rebuttal (M-0107)"))
    return out


def harvest_fb65() -> list:
    p = ROOT / "state" / "fb64" / "improve.json"
    if not p.exists():
        return []
    d = json.loads(p.read_text())
    out = []
    for coh in ("B",):
        for cls, x in d["mistakes"][coh]["by_class"].items():
            out.append(_lesson(f"fb65:{coh}:{cls}", f"decision process ({x['kind'].lower()})", f"FB64 cohort {coh}: {x['cases']} cases of {cls}: {x['meaning']}",
                               x["meaning"], "SUPPORTED" if x["kind"] in ("DATA", "PROCESS", "RISK") else "PLAUSIBLE", f"state/fb64/improve.json cohort {coh}",
                               {"SHARES_UNRESOLVED": "reconcile the share count by class before any per-share figure", "REPORT_DATE_MISS": "do not rely on an estimated report date; use the filing's acceptance time",
                                "HIGH_CHALLENGE": "a HIGH research challenge blocks a decision until answered", "COSTLY_NO_TRADE": "an outcome-only miss is not a process mistake unless the rule was misapplied",
                                "MISSING_EVIDENCE": "name the missing evidence; do not decide without it", "DATA_INVALID": "stop on invalid data", "RISK_SIZE_VETO": "check order sizing after rounding",
                                "RISK_OTHER_VETO": "respect the risk officer's veto"}.get(cls, "see the FB65 report"),
                               "FB65 classifiers (tools/fb64)", ["owner_question", "bot1_ideas", "mechanism"], tags_of(x["meaning"]) | ({"shares"} if "SHARES" in cls else set()),
                               "FB65 (state/fb64/improve.json)"))
    return out


def harvest_ledger() -> list:
    p = ROOT / "state" / "hypotheses.json"
    if not p.exists():
        return []
    out = []
    d = json.loads(p.read_text())
    for x in (d.get("entries") or d.get("hypotheses") or []) if isinstance(d, dict) else d:
        if x.get("status") == "dead":
            out.append(_lesson(f"ledger:{x['id']}", "failed strategy (owner's ledger)", f"{x['id']} {x['idea']}: {x.get('evidence', '')}", x.get("why", ""),
                               "SUPPORTED" if re.search(r"\d", x.get("evidence", "")) else "PLAUSIBLE", f"state/hypotheses.json {x['id']}",
                               "check bot.ledger before testing a similar idea; a re-test needs a stated difference", "ideas.originality reads the ledger",
                               ["mechanism", "bot1_ideas", "owner_question"], tags_of(x["idea"] + " " + x.get("why", "")) | {"price"}, "owner's ledger"))
    return out


def harvest_wiki() -> list:
    """FB71's own method lessons, written to Wiki from registered tests."""
    from .notes import WIKI
    extra = {"mean reversion": {"reversal", "restructuring", "margin", "sample"}, "silently drops": {"identity", "sample", "capex", "shares"},
             "base rate": {"base rate", "sample", "capex"}, "one-off": {"accruals", "margin", "capex"}}
    def tg(t):
        return set().union(*[v for k, v in extra.items() if k in t.lower()]) | tags_of(t)
    return [_lesson(f"wiki:{w['title'][:60]}", "method lesson (FB71 Wiki)", w["title"], w["why"], "SUPPORTED", w["source"], w["why"], "Wiki note (a reminder; registered tests hold the evidence)",
                    ["mechanism", "challenge", "causal", "followup_test", "bot1_ideas", "analogy"], tg(w["title"]), f"Wiki/{w['title']}.md") for w in WIKI]


def harvest(reg: Registry = None) -> dict:
    """Append every lesson not yet recorded (by key). Never edits or removes one."""
    reg = reg or Registry()
    have = {e["key"] for e in reg.of_type("LESSON")}
    new = []
    for L in harvest_fb71(reg) + harvest_eval() + harvest_bot1() + harvest_fb65() + harvest_ledger() + harvest_wiki():
        if L["key"] not in have:
            reg.append("LESSON", L["key"], L)
            have.add(L["key"])
            new.append(L["key"])
    return {"new": len(new), "total": len(have)}


def all_lessons(reg: Registry) -> list:
    return [e["data"] | {"seq": e["seq"], "at": e["at"]} for e in reg.of_type("LESSON")]


def relevant(item: dict, reg: Registry, k: int = 5) -> list:
    """Lessons for an investigation before it starts: same kind of investigation and shared tags first, then word overlap."""
    q = " ".join(str(item.get(f, "")) for f in ("question", "mechanism", "detector", "name", "kind"))
    tg = tags_of(q)
    scored = []
    for L in all_lessons(reg):
        s = 2.0 * len(tg & set(L["applies_to"]["tags"])) + (1.5 if item.get("kind") in L["applies_to"]["kinds"] else 0) \
            + 3.0 * MEM.jaccard(q, L["what_happened"] + " " + L["do_differently"])
        if L["kind"].startswith("failed strategy") and not (tg & {"momentum", "macro filter", "reversal", "price"}):
            s -= 2  # the owner's dead trading rules matter for trading-rule questions, not for accounting ones
        if s >= 2.5:
            scored.append((s, L))
    scored.sort(key=lambda x: -x[0])
    return [{"key": L["key"], "kind": L["kind"], "do_differently": L["do_differently"], "enforced_by": L["enforced_by"], "score": round(s, 2)} for s, L in scored[:k]]


def summary(reg: Registry) -> dict:
    from collections import Counter
    ls = all_lessons(reg)
    return {"lessons": len(ls), "by_kind": dict(Counter(L["kind"] for L in ls)), "by_status": dict(Counter(L["explanation_status"] for L in ls)),
            "enforced": sum(1 for L in ls if not L["enforced_by"].startswith("not enforced")), "by_source": dict(Counter(L["source"].split(" ")[0] for L in ls))}
