"""
FB64 reports (phases 8-9, the H-FB64-1 test, decision quality, report dates, the independent audit).

Reads only what the stages wrote (data/fb64/cases/*, state/fb64/audit_independent.json) and never fetches data. Every
figure is derived; no raw price is read or written. The analysis code itself is hashed into the registry when the
evaluation configuration is frozen (python -m tools.fb64 freeze-eval), before cohort B is selected, so the H-FB64-1 test
below is the one that runs on B, not one chosen after seeing it.

Valid observation (phase 9): a case whose candidate order was simulated, reproduced by BOT 3's independent check (A8)
and by BOT 2 (S5), and whose event ledger reconciles (S6). Anything else is counted in the reliability report and left
out of every performance figure.

Overlap: cases on the same decision day share their one-year window, and consecutive cohort B days overlap by six months.
Nothing is summed across cases; pooled means are means of per-case excess returns, and their intervals are bootstrap
intervals that resample decision days (clusters), not cases.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import protocol as PR

ROOT = PR.ROOT
CASES = PR.DATA / "cases"
OUT = ROOT / "state" / "fb64" / "report.json"
INDEP = ROOT / "state" / "fb64" / "audit_independent.json"
VERSION = "fb64-report-1"
# pre-registered (FB64-PROTOCOL-1 pre_registered.H-FB64-1); the generator is numpy.random.default_rng
PERM_SEED, BOOT_SEED, N_PERM, N_BOOT, ALPHA, MIN_GROUP = 6400, 6401, 10_000, 10_000, 0.05, 5
# descriptive intervals only (not pre-registered)
DESC_SEED = 6402
COSTLY = 0.10


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _parse(cid: str) -> dict:
    # FB64-<cohort>-<yyyy-mm-dd>-<sector>
    parts = cid.split("-")
    return {"cohort": parts[1], "date": "-".join(parts[2:5]), "sector": parts[5]}


def load_cases(cohort: str = None) -> list:
    indep = {a["subject"]: a for a in (_j(INDEP) or {}).get("cases", [])}
    out = []
    if not CASES.exists():
        return out
    for d in sorted(p for p in CASES.iterdir() if p.is_dir() and p.name.startswith("FB64-")):
        meta = _parse(d.name)
        if cohort and meta["cohort"] != cohort:
            continue
        c = {"case": d.name, **meta}
        if (d / "INELIGIBLE.json").exists():
            c["status"] = "INELIGIBLE"
            c["why"] = _j(d / "INELIGIBLE.json").get("why")
        elif (d / "EMPTY.json").exists():
            c["status"] = "EMPTY"
        elif not (d / "snapshot" / "MANIFEST.json").exists():
            c["status"] = "BLOCKED"
            c["why"] = "no sealed snapshot"
        else:
            dec = _j(d / "decision" / "decision.json")
            sim = _j(d / "results" / "simulation.json")
            c["symbol"] = ((_j(d / "snapshot" / "selection.json") or {}).get("picked") or {}).get("symbol") or (dec or {}).get("company", {}).get("symbol")
            c["funnel"] = (_j(d / "funnel.json") or {}).get("funnel")
            c["decision"] = dec
            c["simulation"] = sim
            c["audit3"] = _j(d / "results" / "audit.json")
            c["audit2"] = indep.get(d.name)
            c["earnings"] = _j(d / "results" / "earnings_check.json")
            c["shares_recheck"] = _j(d / "results" / "shares_recheck.json")
            if not dec:
                c["status"] = "BLOCKED"
                c["why"] = "no decision record"
            elif dec["decision"].get("final_engine_decision") == "ERROR":
                c["status"] = "BLOCKED"
                c["why"] = "engine ERROR: " + str(dec["decision"].get("why"))[:200]
            elif not sim:
                c["status"] = "BLOCKED"
                c["why"] = "no simulation"
            else:
                c["status"] = "COMPLETED"
        out.append(c)
    return out


def _check(audit: dict, n: str):
    """Result of check n: BOT 3's records carry n ("A8"); BOT 2's carry it at the start of the check name ("S5 execution")."""
    for x in (audit or {}).get("checks", []):
        if x.get("n") == n or str(x.get("check", "")).split(" ")[0] == n:
            return x.get("result")
    return None


def _order(c: dict):
    s = c.get("simulation") or {}
    if s.get("trade"):
        return "trade", s["trade"]
    if s.get("counterfactual_candidate_order"):
        return "counterfactual_candidate_order", s["counterfactual_candidate_order"]
    return None, None


def valid(c: dict) -> bool:
    if c.get("status") != "COMPLETED":
        return False
    key, o = _order(c)
    if not o or o.get("excess") is None:
        return False
    return _check(c["audit3"], "A8") == "PASS" and _check(c["audit2"], "S5") == "PASS" and _check(c["audit2"], "S6") == "PASS"


def _stances(c: dict) -> dict:
    return ((c.get("decision") or {}).get("decision") or {}).get("stances") or {}


# ------------------------------------------------------------------------------------------------ phase 8
def reliability(cases: list) -> dict:
    picked = [c for c in cases if c["status"] not in ("EMPTY", "INELIGIBLE")]
    done = [c for c in cases if c["status"] == "COMPLETED"]
    dec = [c for c in picked if c.get("decision")]

    def fails(cs, auditor, n):
        key = "audit3" if auditor == 3 else "audit2"
        bad = []
        for c in cs:
            r = _check(c.get(key), n)
            if r == "FAIL":
                bad.append(c["case"])
        return bad

    data_bad = []
    risk_veto = []
    for c in dec:
        rr = c["decision"]["decision"].get("risk_review") or {}
        series = (rr.get("data_report") or {}).get("series") or []
        if any(s.get("status") not in ("PASS", None) for s in series) or any(
                x.get("n") in (2, 9) and x.get("result") == "FAIL" for x in rr.get("checks", [])):
            data_bad.append(c["case"])
        if rr.get("decision") and not str(rr["decision"]).startswith("APPROVE"):
            risk_veto.append({"case": c["case"], "decision": rr["decision"], "failed": rr.get("failed")})
    a3 = Counter(c["audit3"].get("process") for c in done if c.get("audit3"))
    a2 = Counter(c["audit2"].get("verdict") for c in done if c.get("audit2"))
    missing = [c["case"] for c in dec if c["decision"]["decision"].get("final_engine_decision") == "INSUFFICIENT EVIDENCE"
               or _check(c.get("audit2"), "S3") == "NOT APPLICABLE"]
    shares = [{"case": c["case"], "status": c["shares_recheck"].get("status"), "why": str(c["shares_recheck"].get("why"))[:160]}
              for c in picked if c.get("shares_recheck") and c["shares_recheck"].get("status") != "RECONCILED"]
    return {
        "strata": len(cases),
        "selected": len(picked),
        "empty_strata": [c["case"] for c in cases if c["status"] == "EMPTY"],
        "ineligible_strata": [c["case"] for c in cases if c["status"] == "INELIGIBLE"],
        "completed": len(done),
        "blocked": [{"case": c["case"], "why": c.get("why")} for c in cases if c["status"] == "BLOCKED"],
        "invalid_source_data": data_bad,
        "look_ahead_violations": sorted(set(fails(dec, 3, "A2") + fails(dec, 2, "S2"))),
        "audits": {"bot3_process": dict(a3), "bot2_verdict": dict(a2),
                   "bot3_failed_checks": [{"case": c["case"], "failed": c["audit3"].get("defects")} for c in done
                                          if c.get("audit3") and c["audit3"].get("process") != "GOOD"],
                   "bot2_failed_checks": [{"case": c["case"], "failed": [x["check"] + ": " + str(x["detail"])[:160] for x in c["audit2"]["checks"]
                                                                          if x["result"] == "FAIL"]}
                                          for c in done if c.get("audit2") and c["audit2"].get("verdict") == "FAIL"],
                   "agree": sum(1 for c in done if c.get("audit3") and c.get("audit2")
                                and (c["audit3"].get("process") == "GOOD") == (c["audit2"].get("verdict") != "FAIL"))},
        "accounting_failures": fails(done, 2, "S6"),
        "decisions": dict(Counter(c["decision"].get("protocol_decision") for c in dec)),
        "engine_decisions": dict(Counter(c["decision"]["decision"].get("final_engine_decision") for c in dec)),
        "decisions_cio_630": dict(Counter((c["decision"].get("comparison_cio_630") or {}).get("final_engine_decision") for c in dec)),
        "risk_vetoes": risk_veto,
        "rule_violations": sorted(set(fails(dec, 3, "A7") + fails(dec, 3, "A3") + fails(dec, 3, "A5"))),
        "provenance_failures": sorted(set(fails(dec, 3, "A1") + fails(dec, 2, "S1") + fails(dec, 2, "S3"))),
        "seal_order_not_proven": fails(dec, 3, "A4"),
        "corporate_action_or_execution_errors": sorted(set(fails(done, 3, "A8") + fails(done, 2, "S5"))),
        "share_count_flags": shares,
        "missing_data": missing,
        "repeatable": {"pass": sum(1 for c in dec if _check(c.get("audit3"), "A6") == "PASS"), "of": len(dec),
                       "check": "BOT 3's A6: a fresh guarded process reproduces the decision, stances, risk review, challenges and order"},
        "valid_observations": sum(1 for c in cases if valid(c)),
    }


# ------------------------------------------------------------------------------------------------ statistics
def _boot_mean(x, rng, n):
    import numpy as np
    x = np.asarray(x, float)
    m = x[rng.integers(0, len(x), size=(n, len(x)))].mean(axis=1)
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def _cluster_boot(rows, rng, n):
    """rows: (cluster, value); resample clusters with replacement, mean of all values in the drawn clusters."""
    import numpy as np
    by = {}
    for k, v in rows:
        by.setdefault(k, []).append(v)
    keys = sorted(by)
    if len(keys) < 2:
        return None
    sums = np.array([sum(by[k]) for k in keys])
    cnts = np.array([len(by[k]) for k in keys])
    idx = rng.integers(0, len(keys), size=(n, len(keys)))
    m = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def describe(cases: list) -> dict:
    import numpy as np
    v = [c for c in cases if valid(c)]
    if not v:
        return {"n": 0}
    ex = [_order(c)[1]["excess"] for c in v]
    rng = np.random.default_rng(DESC_SEED)
    by_day = {}
    for c in v:
        by_day.setdefault(c["date"], []).append(_order(c)[1]["excess"])
    return {"n": len(v), "decision_days": len(by_day),
            "mean_excess_vs_spy": float(np.mean(ex)), "median_excess_vs_spy": float(np.median(ex)),
            "beat_spy": sum(1 for e in ex if e > 0), "beat_spy_by_more_than_10_points": sum(1 for e in ex if e > COSTLY),
            "trailed_spy_by_more_than_10_points": sum(1 for e in ex if e < -COSTLY),
            "mean_95ci_resampling_decision_days": _cluster_boot([(c["date"], _order(c)[1]["excess"]) for c in v], rng, N_BOOT),
            "per_decision_day": {d: {"n": len(x), "mean_excess": float(np.mean(x))} for d, x in sorted(by_day.items())},
            "note": "candidate orders under the frozen execution rule; descriptive, seed 6402; overlapping windows are never summed"}


def h_fb64_1(cases: list) -> dict:
    """Pre-registered: cohort B, research view SUPPORTIVE (fundamental AND technical) vs the other completed cases."""
    import numpy as np
    v = [c for c in cases if c["cohort"] == "B" and valid(c)]
    g1 = [_order(c)[1]["excess"] for c in v if _stances(c).get("fundamental") == "SUPPORTIVE" and _stances(c).get("technical") == "SUPPORTIVE"]
    g0 = [_order(c)[1]["excess"] for c in v if not (_stances(c).get("fundamental") == "SUPPORTIVE" and _stances(c).get("technical") == "SUPPORTIVE")]
    res = {"hypothesis": "H-FB64-1", "cohort": "B", "valid_cases": len(v), "supportive": len(g1), "others": len(g0),
           "test": f"two-sided permutation test of the difference in means, {N_PERM} permutations, numpy default_rng({PERM_SEED}); "
                   f"bootstrap 95% percentile intervals per group, {N_BOOT} resamples, default_rng({BOOT_SEED}); alpha {ALPHA}; "
                   f"fewer than {MIN_GROUP} cases in a group = INCONCLUSIVE",
           "evidence_kind": "about the research view (candidate orders nobody placed), not a return anyone earned"}
    if not v:
        res["verdict"] = "NOT RUN (no valid cohort B case yet)"
        return res
    res["mean_supportive"] = float(np.mean(g1)) if g1 else None
    res["mean_others"] = float(np.mean(g0)) if g0 else None
    if len(g1) < MIN_GROUP or len(g0) < MIN_GROUP:
        res["verdict"] = "INCONCLUSIVE"
        res["why"] = f"groups of {len(g1)} and {len(g0)}; the pre-registered minimum is {MIN_GROUP}"
        return res
    obs = float(np.mean(g1) - np.mean(g0))
    allx = np.array(g1 + g0, float)
    rng = np.random.default_rng(PERM_SEED)
    k = len(g1)
    hits = 0
    for _ in range(N_PERM):
        p = rng.permutation(allx)
        if abs(p[:k].mean() - p[k:].mean()) >= abs(obs) - 1e-15:
            hits += 1
    pval = (hits + 1) / (N_PERM + 1)
    brng = np.random.default_rng(BOOT_SEED)
    res.update({"difference": obs, "p_value": pval, "ci95_supportive": _boot_mean(g1, brng, N_BOOT), "ci95_others": _boot_mean(g0, brng, N_BOOT)})
    if pval < ALPHA:
        res["verdict"] = "SUPPORTED (higher)" if obs > 0 else "REJECTED (the supportive view did worse)"
    else:
        res["verdict"] = "NOT SUPPORTED"
    res["caveat"] = ("cases on the same day share a market; the permutation test treats cases as exchangeable, so its p-value is optimistic "
                     "when returns cluster by day; read it with the per-day table")
    return res


# ------------------------------------------------------------------------------------------------ quality, dates, audit
def decision_quality(cases: list) -> dict:
    done = [c for c in cases if c["status"] == "COMPLETED" and c.get("audit3")]
    q = Counter(c["audit3"].get("quality") for c in done)
    costly = [{"case": c["case"], "symbol": c.get("symbol"), "decision": c["decision"].get("protocol_decision"),
               "candidate_excess": _order(c)[1]["excess"]} for c in done if valid(c) and _order(c)[1]["excess"] > COSTLY]
    approved = [c for c in done if (c.get("simulation") or {}).get("trade")]
    return {"by_quality": dict(q), "costly_no_trades": costly,
            "rule": "a NO TRADE is costly when the candidate order beat SPY by more than 10 points (FB63.1); process = BOT 3's audit",
            "approved_trades": [{"case": c["case"], "symbol": c.get("symbol"), "return": c["simulation"]["trade"].get("return"),
                                 "excess": c["simulation"]["trade"].get("excess")} for c in approved]}


def earnings_dates(cases: list) -> dict:
    import numpy as np
    rows = [c["earnings"] for c in cases if c.get("earnings")]
    err = [r["error_days"] for r in rows if r.get("error_days") is not None]
    out = {"checked": len(rows), "with_estimate_and_report": len(err),
           "no_estimate": sum(1 for r in rows if not r.get("estimate")), "errors": sum(1 for r in rows if r.get("error")),
           "no_report_within_200_days": sum(1 for r in rows if r.get("estimate") and not r.get("first_report_after") and not r.get("error"))}
    if err:
        a = np.abs(np.array(err))
        out.update({"median_abs_error_days": float(np.median(a)), "within_7_days": int((a <= 7).sum()), "within_14_days": int((a <= 14).sum()),
                    "worst": int(a.max()), "early": sum(1 for e in err if e < 0), "late": sum(1 for e in err if e > 0),
                    "by_method": {m: {"n": n, "median_abs_error_days": float(np.median([abs(r["error_days"]) for r in rows
                                                                                       if r.get("estimate_method") == m and r.get("error_days") is not None]))}
                                  for m, n in Counter(r.get("estimate_method") for r in rows if r.get("error_days") is not None).items()}})
    out["note"] = "error = first 10-Q/10-K/8-K item 2.02 accepted after the decision minus the estimated date (EDGAR), positive = later than estimated"
    return out


def independent_audit() -> dict:
    a = _j(INDEP)
    if not a:
        return {"status": "NOT RUN"}
    return {"auditor": a.get("auditor"), "ran_at": a.get("ran_at"), "summary": a.get("summary"),
            "scope": "S1 seals, S2 no leaks, S3 SEC values, S4 risk officer rerun, S5 execution rule reimplemented, S6 event ledger (tools/fb66/audit631.py)"}


def code_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def build() -> dict:
    allc = load_cases()
    res = {"version": VERSION, "made": now(), "protocol": PR.ID, "analysis_code_sha256": code_sha(),
           "protocol_check": PR.check() if PR.PROTO.exists() else None}
    for co in ("A", "B"):
        cs = [c for c in allc if c["cohort"] == co]
        res[f"cohort_{co}"] = {"role": PR.COHORTS[co]["role"], "reliability": reliability(cs), "candidate_orders": describe(cs),
                               "decision_quality": decision_quality(cs), "earnings_dates": earnings_dates(cs)} if cs else {"status": "NOT RUN"}
    res["cohort_C"] = {"status": "RESERVED: not selected, decided or revealed", "dates": PR.COHORTS["C"]["dates"]}
    res["H-FB64-1"] = h_fb64_1(allc)
    res["independent_audit"] = independent_audit()
    approved = sum(len(res[f"cohort_{c}"].get("decision_quality", {}).get("approved_trades", [])) for c in ("A", "B") if isinstance(res[f"cohort_{c}"], dict))
    res["strategy_performance"] = ("no approved buy in any case: there is no strategy return to report (pre-registered expectation: the quant record "
                                   "validates no edge at these dates)") if approved == 0 else f"{approved} approved buys: see decision_quality.approved_trades"
    res["summary"] = {
        "cases": {co: {"selected": res[f"cohort_{co}"]["reliability"]["selected"], "completed": res[f"cohort_{co}"]["reliability"]["completed"],
                       "valid": res[f"cohort_{co}"]["reliability"]["valid_observations"], "decisions": res[f"cohort_{co}"]["reliability"]["decisions"]}
                  for co in ("A", "B") if "reliability" in res[f"cohort_{co}"]},
        "H-FB64-1": res["H-FB64-1"].get("verdict"), "strategy_performance": res["strategy_performance"],
        "independent_audit": (res["independent_audit"].get("summary") or {}).get("fail"),
    }
    return res


def write() -> dict:
    r = build()
    from tools.fb46.common import write_json
    write_json(OUT, r)
    return r
