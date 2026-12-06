"""
Financial Brain 65.0: recurring mistakes, challengers, the learning scorecard (spec phases 10-12).

Rules this file keeps (written before cohort B's decisions or outcomes exist):

  * Mistakes are searched for in cohort A (development). Cohort B's mistakes are counted with the same classifier and
    reported, but nothing is tuned on them: B is the frozen evaluation.
  * A challenger is a named change with the mistake it addresses, the data it was developed on and its untouched test.
    The untouched test of the research-view challenger (CH-1) is cohort B: it was registered as H-FB64-1 before B was
    selected. A challenger developed after seeing B can only be tested on cohort C or forward.
  * Nothing here promotes a strategy, changes a bot or adopts a rule: a challenger that passes is a candidate for the
    owner's review (CLAUDE.md, PLAYBOOK section 13), nothing more.
  * Process and returns are scored apart: a NO TRADE that missed a gain is an outcome, not a process mistake, when the
    rule that produced it was applied correctly.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date

from . import protocol as PR
from . import report as RP

OUT = PR.ROOT / "state" / "fb64" / "improve.json"
VERSION = "fb65-improve-1"
RECURRING_MIN = 2            # a class seen in at least 2 development cases is recurring
REPORT_DATE_MISS_DAYS = 14

CLASSES = {
    "ENGINE_ERROR": ("ENGINE", "the engine raised an error or produced no decision"),
    "STAGE_BLOCKED": ("PROCESS", "a stage did not finish (no snapshot, decision or simulation)"),
    "AUDIT_FAIL": ("PROCESS", "a BOT 3 (A1-A8) or BOT 2 (S1-S6) audit check failed"),
    "DATA_INVALID": ("DATA", "the data report or the risk officer's data checks failed"),
    "MISSING_EVIDENCE": ("DATA", "the decision was INSUFFICIENT EVIDENCE (too little SEC history)"),
    "SHARES_UNRESOLVED": ("DATA", "the share count could not be reconciled by class"),
    "RISK_SIZE_VETO": ("RISK", "the risk officer rejected the candidate order's size (risk above $500 after rounding: the cio-631 stop-rounding defect)"),
    "RISK_OTHER_VETO": ("RISK", "the risk officer rejected the candidate order for another reason"),
    "HIGH_CHALLENGE": ("RESEARCH", "a HIGH-severity research challenge was raised"),
    "STALE_FUNDAMENTALS": ("DATA", "the fundamental table's latest fiscal year ended more than 15 months before the decision (a revenue concept outside the shared map, e.g. HCA 2015-16)"),
    "SEAL_ORDER_NOT_PROVEN": ("PROCESS", "git does not show the decision committed before the outcome (BOT 3's A4)"),
    "REPORT_DATE_MISS": ("ESTIMATE", f"the next report came more than {REPORT_DATE_MISS_DAYS} days from the estimate"),
    "VERSIONS_DISAGREE": ("RESEARCH", "cio-630 and cio-631 reached different engine decisions"),
    "COSTLY_NO_TRADE": ("OUTCOME ONLY", "no buy, and the candidate order beat SPY by more than 10 points; a mistake of process only if the rule was misapplied"),
}


def classify(c: dict) -> list:
    out = []

    def add(k, detail):
        out.append({"class": k, "kind": CLASSES[k][0], "detail": detail})

    if c["status"] in ("EMPTY", "INELIGIBLE"):
        return out
    if c["status"] == "BLOCKED":
        add("ENGINE_ERROR" if "ERROR" in str(c.get("why")) else "STAGE_BLOCKED", c.get("why"))
        return out
    d = c["decision"]["decision"]
    a4 = [x for x in (c.get("audit3") or {}).get("checks", []) if x.get("n") == "A4" and x.get("result") == "FAIL"]
    if a4:
        add("SEAL_ORDER_NOT_PROVEN", a4[0].get("detail"))
    fails = [x.get("n") or x["check"] for x in (c.get("audit3") or {}).get("checks", []) if x.get("result") == "FAIL" and x.get("n") != "A4"]
    fails += [x["check"] for x in (c.get("audit2") or {}).get("checks", []) if x.get("result") == "FAIL"]
    if fails:
        add("AUDIT_FAIL", fails)
    rr = d.get("risk_review") or {}
    series = (rr.get("data_report") or {}).get("series") or []
    bad = [s for s in series if s.get("status") not in ("PASS", None)] + [x for x in rr.get("checks", []) if x.get("n") in (2, 9) and x.get("result") == "FAIL"]
    if bad:
        add("DATA_INVALID", [s.get("symbol") or s.get("check") for s in bad])
    if c["decision"].get("protocol_decision") == "INSUFFICIENT EVIDENCE":
        add("MISSING_EVIDENCE", d.get("why"))
    yrs = (d.get("fundamental_table") or {}).get("years") or []
    if yrs and (date.fromisoformat(c["date"]) - date.fromisoformat(yrs[-1]["fiscal_year_end"])).days > 456:
        add("STALE_FUNDAMENTALS", f"latest fiscal year in the table ends {yrs[-1]['fiscal_year_end']}, decision {c['date']}")
    sr = c.get("shares_recheck") or {}
    if sr and sr.get("status") != "RECONCILED":
        add("SHARES_UNRESOLVED", str(sr.get("why"))[:160])
    if rr.get("decision") and not str(rr["decision"]).startswith("APPROVE"):
        f = [x for x in rr.get("checks", []) if x.get("result") == "FAIL"]
        if f and all(x.get("check") == "Position size within limits" for x in f):
            add("RISK_SIZE_VETO", [x.get("detail") for x in f])
        else:
            add("RISK_OTHER_VETO", [x.get("check") + ": " + str(x.get("detail")) for x in f])
    high = [x["check"] for x in d.get("challenges", []) if x.get("result") == "FLAG" and x.get("severity") == "HIGH"]
    if high:
        add("HIGH_CHALLENGE", high)
    e = c.get("earnings") or {}
    if e.get("error_days") is not None and abs(e["error_days"]) > REPORT_DATE_MISS_DAYS:
        add("REPORT_DATE_MISS", f"{e['error_days']:+d} days ({e.get('estimate_method')})")
    v630 = (c["decision"].get("comparison_cio_630") or {}).get("final_engine_decision")
    if v630 and v630 != d.get("final_engine_decision"):
        add("VERSIONS_DISAGREE", f"cio-630 {v630}, cio-631 {d.get('final_engine_decision')}")
    if RP.valid(c) and not (c.get("simulation") or {}).get("trade"):
        ex = RP._order(c)[1]["excess"]
        if ex > RP.COSTLY:
            add("COSTLY_NO_TRADE", f"candidate beat SPY by {ex:+.1%}; quant stance {d.get('stances', {}).get('quant')}; why: {str(d.get('why'))[:120]}")
    return out


def mistakes(cases: list, cohort: str) -> dict:
    cs = [c for c in cases if c["cohort"] == cohort and c["status"] not in ("EMPTY", "INELIGIBLE")]
    per = {c["case"]: classify(c) for c in cs}
    cnt = Counter(m["class"] for v in per.values() for m in v)
    rec = {k: {"cases": n, "kind": CLASSES[k][0], "meaning": CLASSES[k][1], "examples": [cid for cid, v in per.items() if any(m["class"] == k for m in v)][:6]}
           for k, n in cnt.most_common()}
    return {"cohort": cohort, "cases": len(cs), "by_class": rec,
            "recurring": [k for k, n in cnt.items() if n >= RECURRING_MIN and CLASSES[k][0] != "OUTCOME ONLY"] if cohort == "A" else None,
            "use": "development: recurring mistakes may motivate a challenger" if cohort == "A" else "frozen evaluation: reported, never used to tune",
            "per_case": per}


def _quant_blocks_every_buy(cases: list) -> dict:
    cs = [c for c in cases if c["status"] == "COMPLETED"]
    neg = [c["case"] for c in cs if RP._stances(c).get("quant") == "NEGATIVE"]
    return {"cases": len(cs), "quant_negative": len(neg), "all": len(cs) > 0 and len(neg) == len(cs)}


def challengers(cases: list, report: dict, mA: dict) -> list:
    h = report.get("H-FB64-1") or {}
    v = str(h.get("verdict"))
    if v.startswith("SUPPORTED"):
        st1 = ("PASSED ITS UNTOUCHED TEST (cohort B). A candidate for the owner's review and a forward shadow test (FB67 gate); "
               "not promoted, not traded")
    elif v.startswith("NOT SUPPORTED") or v.startswith("REJECTED"):
        st1 = "FAILED ITS UNTOUCHED TEST (cohort B): retired; not to be re-tested on B with a changed rule"
    elif v.startswith("INCONCLUSIVE"):
        st1 = ("INCONCLUSIVE on cohort B (groups too small for the pre-registered test): not promoted; a further test needs untouched "
               "cases (cohort C or forward), only if the owner wants this question pursued")
    else:
        st1 = "WAITING for cohort B"
    qb = _quant_blocks_every_buy(cases)
    lev_util = sum(1 for cid, ms in mA.get("per_case", {}).items() if cid.endswith("-XLU")
                   and any(m["class"] == "HIGH_CHALLENGE" and "Leverage" in str(m["detail"]) for m in ms))
    occurred = {k: (mA["by_class"].get(k) or {}).get("cases", 0) for k in ("ENGINE_ERROR", "RISK_SIZE_VETO")}
    return sorted([
        {"id": "CH-1", "name": "research view without the quant gate",
         "change": "buy (same order, stop and execution rule) when the CIO's fundamental AND technical stances are both SUPPORTIVE, ignoring the quant stance",
         "addresses": "COSTLY_NO_TRADE: every FB64 decision is blocked by the quant record, so the research views are never acted on",
         "developed_on": "FB63.1's 32 cases (BOT 3, 2022-2025) and the question as written in FB64-PROTOCOL-1 before any FB64 selection",
         "untouched_test": "cohort B, pre-registered as H-FB64-1 (permutation p < 0.05, both groups >= 5)",
         "result": {k: h.get(k) for k in ("verdict", "supportive", "others", "mean_supportive", "mean_others", "difference", "p_value",
                                          "ci95_supportive", "ci95_others") if k in h},
         "status": st1},
        {"id": "CH-2", "name": "cio-631.1 (BOT 3's engineering corrections)",
         "change": "the zero-revenue crash and the stop rounding that let candidate risk exceed $500 (claude-3/fb631 39dc7cc, not on main)",
         "addresses": f"ENGINE_ERROR ({occurred['ENGINE_ERROR']} development cases) and RISK_SIZE_VETO ({occurred['RISK_SIZE_VETO']} development cases)",
         "developed_on": "FB63.1's cases (BOT 3)",
         "untouched_test": "none needed for a decision effect: the quant stance is NEGATIVE in "
                           f"{qb['quant_negative']} of {qb['cases']} completed FB64 cases, which blocks a buy before the risk review or a crash fix "
                           "can change the final decision; the corrections are verified by BOT 3's unit tests and belong in a versioned re-run "
                           "next to this evaluation once merged",
         "status": "ENGINEERING CORRECTION, NOT A STRATEGY CHANGE: for BOT 3 to merge; FB64 keeps cio-631 as frozen"},
        {"id": "CH-4", "name": "sector-aware leverage challenge",
         "change": "judge leverage against the company's sector (regulated utilities carry debt by design) instead of one threshold",
         "addresses": f"HIGH_CHALLENGE 'Leverage' raised on utilities ({lev_util} development cases)",
         "developed_on": "cohort A and FB63.1 (BOT 3)",
         "untouched_test": "none that can show a decision effect while the quant stance blocks every buy; a forward test after the quant record "
                           "validates an edge, or cohort C if the owner wants it measured",
         "status": "DEFERRED: no measurable decision effect now; recorded for BOT 3"},
        {"id": "CH-3", "name": "stop rule",
         "change": "the 15% stop (tools/fb631/strategy.STOP) against a wider stop or none",
         "addresses": "candidate orders stopped out before a later recovery (seen in FB63.1)",
         "developed_on": "would be chosen by looking at FB63.1 and FB64 outcomes, which makes every historical cohort touched for it",
         "untouched_test": "forward only (FB67 shadow forecasts, after the owner's grant)",
         "status": "DEFERRED to prospective testing: no historical test of it would be honest"},
    ], key=lambda c: c["id"])


def scorecard(report: dict) -> dict:
    out = {}
    for co in ("A", "B"):
        r = report.get(f"cohort_{co}") or {}
        if "reliability" not in r:
            out[co] = {"status": "NOT RUN"}
            continue
        rel, cand, ed, dq = r["reliability"], r["candidate_orders"], r["earnings_dates"], r["decision_quality"]
        sel = max(rel["selected"], 1)
        out[co] = {
            "process": {
                "completed": f"{rel['completed']}/{rel['selected']}",
                "bot3_audit_good": f"{rel['audits']['bot3_process'].get('GOOD', 0)}/{rel['completed']}",
                "bot2_audit_pass": f"{rel['audits']['bot2_verdict'].get('PASS', 0) + rel['audits']['bot2_verdict'].get('PASS WITH WARNINGS', 0)}/{rel['completed']}",
                "auditors_agree": f"{rel['audits']['agree']}/{rel['completed']}",
                "look_ahead_violations": len(rel["look_ahead_violations"]),
                "rule_violations": len(rel["rule_violations"]),
                "provenance_failures": len(rel["provenance_failures"]),
                "accounting_failures": len(rel["accounting_failures"]),
                "repeatable": f"{rel['repeatable']['pass']}/{rel['repeatable']['of']}",
                "blocked": len(rel["blocked"]),
                "process_score": round((rel["audits"]["bot3_process"].get("GOOD", 0)) / sel, 3),
            },
            "data": {"invalid_source_data": len(rel["invalid_source_data"]), "missing_evidence": len(rel["missing_data"]),
                     "shares_unresolved": len(rel["share_count_flags"]), "risk_vetoes": len(rel["risk_vetoes"])},
            "estimates": {"report_dates_checked": ed.get("with_estimate_and_report"), "median_abs_error_days": ed.get("median_abs_error_days"),
                          "within_14_days": ed.get("within_14_days")},
            "returns_kept_apart": {"approved_trades": len(dq["approved_trades"]), "valid_candidate_orders": cand.get("n"),
                                   "candidate_mean_excess_vs_spy": cand.get("mean_excess_vs_spy"),
                                   "candidate_95ci_by_decision_day": cand.get("mean_95ci_resampling_decision_days"),
                                   "costly_no_trades": len(dq["costly_no_trades"]),
                                   "note": "candidate orders are what the rule would have bought; no account earned them"},
        }
    return out


def lessons(report: dict, mA: dict, mB: dict, chs: list) -> list:
    L = []
    relA = (report.get("cohort_A") or {}).get("reliability")
    relB = (report.get("cohort_B") or {}).get("reliability")
    for co, rel in (("A", relA), ("B", relB)):
        if not rel:
            continue
        L.append({"claim": f"cohort {co}: {rel['completed']} of {rel['selected']} selected cases completed every stage; "
                           f"{len(rel['look_ahead_violations'])} look-ahead violations; {len(rel['accounting_failures'])} accounting failures",
                  "evidence": f"FB64 cohort {co}, both auditors", "level": "MEASURED"})
    if mA.get("recurring"):
        L.append({"claim": "recurring development mistakes: " + ", ".join(mA["recurring"]), "evidence": "cohort A classifier",
                  "level": "DEVELOPMENT (not yet tested on untouched cases)"})
    if mB.get("by_class"):
        L.append({"claim": "mistake classes in the frozen evaluation: " + ", ".join(f"{k} {v['cases']}" for k, v in mB["by_class"].items()),
                  "evidence": "cohort B classifier (same code)", "level": "MEASURED, not used to tune"})
    L.append({"claim": "CH-1 (research view without the quant gate): " + chs[0]["status"], "evidence": "H-FB64-1 on cohort B",
              "level": "UNTOUCHED TEST" if chs[0]["result"].get("verdict") else "WAITING"})
    return L


def build() -> dict:
    report = RP.build()
    cases = RP.load_cases()
    mA, mB = mistakes(cases, "A"), mistakes(cases, "B")
    chs = challengers(cases, report, mA)
    res = {"version": VERSION, "made": RP.now(), "protocol": PR.ID, "report_version": report["version"],
           "mistakes": {"A": mA, "B": mB}, "challengers": chs, "cohort_C": "RESERVED: no challenger developed on cohort A needs an untouched "
           "historical test that cohort B has not already given (CH-1) or that history can honestly give (CH-3); C stays unselected",
           "scorecard": scorecard(report), "lessons": None, "not_done": ["no strategy promoted, no rule adopted, no bot changed (owner only)"]}
    res["lessons"] = lessons(report, mA, mB, chs)
    res["summary"] = {"recurring_development_mistakes": mA.get("recurring"),
                      "challengers": {c["id"]: c["status"][:90] for c in chs},
                      "process_score": {co: (res["scorecard"][co].get("process") or {}).get("process_score") for co in ("A", "B")}}
    return res


def write() -> dict:
    r = build()
    from tools.fb46.common import write_json
    write_json(OUT, r)
    return r
