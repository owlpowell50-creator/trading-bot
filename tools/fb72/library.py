"""
library.py - the strategy failure library, the independent-review evidence packages, the research scorecard and the
prioritised next cycle. Generated from the registry and the recorded results; nothing here computes a return.

  failure library   one entry per rejected, failed, inconclusive or untestable idea: the hypothesis, code and data versions,
                    registered parameters, results, the reason, supported lessons, untested explanations, whether more work is
                    justified, and whether a follow-up would be a REVISION (same hypothesis, changed rule: needs unseen data)
                    or a NEW EXPERIMENT (a different hypothesis)
  check(idea)       before a new idea is registered: the library entries it resembles (keyword overlap), so failed research
                    is not repeated by accident
  packages          data/fb72/packages/<id>/manifest.json + README.md: what to check, file hashes, registry records, GitHub
                    runs, reproduction commands; verify_package() recomputes the hashes, the chain and key statistics
  scorecard         how many hypotheses were proposed, rejected before testing, tested and supported; engineering tests
                    counted separately from financial experiments
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from . import critique as CR, ideas as I, memory as MM, registry as RG, stats as ST

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72"
RUNS = {"eligibility": 47890242164, "develop": 47893138404, "evaluate": 47893598243}


def _j(p):
    p = OUT / p
    return json.loads(p.read_text()) if p.exists() else None


def _h(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def protocol_hashes() -> dict:
    out = {}
    for r in RG.of("protocol"):
        b = r["body"]
        out[b.get("id")] = {"lab_hash": b.get("lab_hash"), "eco_hash": b.get("eco_hash"), "seq": r["seq"], "files": b.get("files")}
    return out


# ------------------------------------------------------------------------------------------------ failure library
def cycle1_entries() -> list:
    dev, ev = _j("dev/results.json") or {}, _j("eval/results.json") or {}
    ddec, edec = _j("dev/decisions.json") or {}, _j("eval/decisions.json") or {}
    sel = _j("selection.json") or {}
    fails = {r["body"]["hypothesis"]: r["body"] for r in RG.of("failure_analysis")}
    ph = protocol_hashes().get("FB72-PROTOCOL-1") or {}
    out = []
    for c in I.CARDS:
        cid = c["id"]
        rv = CR.review(cid)["committee"]
        e = {"id": cid, "cycle": 1, "hypothesis": c["title"], "mechanism": c["mechanism"], "family": c["family"],
             "code_version": {"protocol": "FB72-PROTOCOL-1", "lab_hash": ph.get("lab_hash"), "spec": f"{cid}.spec-1"},
             "data_version": "FB40 universe + FB63.1 SEC and daily caches (GitHub runs " + ", ".join(f"{k} {v}" for k, v in RUNS.items()) + ")"}
        if cid in (ddec.get("gates") or {}):
            g = ddec["gates"][cid]
            s = dev["strategies"][f"{cid}:base"]
            e.update({"stage": "development", "verdict": g["verdict"], "parameters": s.get("id") and None,
                      "results": {"net_excess_per_month": s["net_excess"]["mean"], "t": s["net_excess"]["t"], "months": s["months"],
                                  "factor_alpha": s["factor_regression"]["coef"]["alpha"], "max_drawdown": s["max_drawdown_net"]},
                      "reason": "; ".join(x["check"] for x in g["checks"] if not x["ok"]),
                      "supported_lessons": (fails.get(cid) or {}).get("supported_causes", []),
                      "untested_explanations": (fails.get(cid) or {}).get("hypotheses_not_tested", [])})
        elif cid in (edec.get("gates") or {}):
            g = edec["gates"][cid]
            s = ev["strategies"][cid]
            e.update({"stage": "evaluation", "verdict": g["verdict"],
                      "results": {"net_excess_per_month": s["net_excess"]["mean"], "t": s["net_excess"]["t"], "months": s["months"],
                                  "deflated_sharpe": s["deflated_sharpe"]["dsr"], "max_drawdown": s["max_drawdown_net"]},
                      "reason": "; ".join(x["check"] for x in g["checks"] if not x["ok"]),
                      "supported_lessons": (fails.get(cid) or {}).get("supported_causes", []),
                      "untested_explanations": (fails.get(cid) or {}).get("hypotheses_not_tested", [])})
        elif rv["verdict"] in ("NEEDS DATA", "REJECT", "MERGE"):
            e.update({"stage": "before testing", "verdict": rv["verdict"], "reason": rv["why"], "results": None,
                      "supported_lessons": [], "untested_explanations": []})
        elif cid in (sel.get("not_selected") or []) and cid not in (sel.get("children") or []):
            row = next((x for x in (RG.of("priority")[-1]["body"].get("rows") or []) if x["hypothesis"] == cid), {})
            e.update({"stage": "before testing", "verdict": "NOT TESTABLE" if row.get("gates_failed") else "NOT SELECTED",
                      "reason": "; ".join(row.get("gates_failed") or []) or f"priority score {row.get('total')} below the five selected",
                      "results": None, "supported_lessons": [], "untested_explanations": []})
        else:
            continue
        e["parameters"] = (_j("protocol.json") or {}).get("params", {}).get(cid)
        e["further_investigation"] = justify(e)
        out.append(e)
    return out


def justify(e: dict) -> dict:
    v = e.get("verdict", "")
    if v in ("DEV INCONCLUSIVE", "EVAL INCONCLUSIVE"):
        return {"justified": True, "how": "REVISION only on unseen data (both FB72 windows are spent for this family)",
                "why": "right sign in every window, too little power to decide"}
    if v == "DEV FAILED":
        return {"justified": False, "how": "a NEW EXPERIMENT only if a different mechanism is stated; a rule change is a revision "
                "and would need unseen data", "why": "failed its preregistered gate"}
    if v == "NEEDS DATA":
        return {"justified": True, "how": "after the data exist (request sent to BOT 1)", "why": "never tested"}
    if v in ("NOT SELECTED", "NOT TESTABLE"):
        return {"justified": True, "how": "tested in cycle 2 if specified there; otherwise a later cycle", "why": "never tested"}
    return {"justified": False, "how": "-", "why": v}


def cycle2_entries() -> list:
    res = _j("eco/results.json")
    if not res:
        return []
    sens = _j("eco/sensitivity_flat10.json") or {"agents": {}}
    ph = protocol_hashes().get("FB72-PROTOCOL-2") or {}
    from . import eco as E
    out = []
    for aid, x in res["agents"].items():
        if x.get("survived") and not x.get("supported"):
            verdict = "SURVIVED THE PILOT, NOT SUPPORTED"
        elif x.get("supported"):
            verdict = "STATISTICALLY SUPPORTED IN DEVELOPMENT"
        else:
            verdict = "ELIMINATED"
        a = E.AGENTS.get(aid) or {"name": "combination of " + ", ".join(x.get("members") or []), "mechanism": "rank average", "family": "combination"}
        s = x.get("survival") or {}
        e = {"id": aid, "cycle": 2, "hypothesis": a["name"], "mechanism": a["mechanism"], "family": a["family"],
             "code_version": {"protocol": "FB72-PROTOCOL-2", "eco_hash": ph.get("eco_hash")}, "data_version": "development window, bars after 2021-01-08 masked",
             "parameters": {"chosen": x.get("chosen"), "params": (a.get("variants") or {}).get(x.get("chosen"))}, "stage": "ecosystem pilot",
             "verdict": verdict, "reason": "; ".join(f"{k}: {E.ELIM.get(k, k)}" for k in x.get("eliminated_by") or []) or "-",
             "results": {"survival_gross_excess": s.get("gross_excess"), "survival_ic": s.get("ic"), "max_drawdown": s.get("max_drawdown_net"),
                         "placebo_percentile": s.get("placebo_percentile"), "deflated_sharpe": x.get("deflated_sharpe")},
             "supported_lessons": supported_from(s, x), "untested_explanations": [
                 "the effect may be smaller than the pilot can see in 24 months (power), NOT TESTED",
                 "the mechanism may be priced or crowded, NOT TESTED"]}
        ps = (sens["agents"].get(aid) or {})
        e["post_hoc_flat_cost"] = {"would_be_eliminated_by": ps.get("eliminated_by"), "net_excess": ((ps.get("survival") or {}).get("net_excess")),
                                   "label": "POST-HOC (amendment 1): not a survival"} if ps else None
        if x.get("survived"):
            e["further_investigation"] = {"justified": True, "how": "independent review, then unseen data", "why": "survived every criterion"}
        elif ps and not ps.get("eliminated_by") and (ps.get("survival") or {}).get("empty_months", 0) <= 6:
            e["further_investigation"] = {"justified": True, "how": "a preregistered test on UNSEEN data only (it was eliminated by the "
                                          "defective cost model; the flat-cost pass is post hoc)", "why": "post-hoc candidate"}
        else:
            e["further_investigation"] = {"justified": False, "how": "a new experiment needs a new mechanism; a tuned rule would be a "
                                          "revision needing unseen data", "why": "eliminated"}
        out.append(e)
    for n in E.ARCHIVED_BEFORE_TESTING:
        out.append({"id": n["id"], "cycle": 2, "hypothesis": n["idea"], "stage": "before testing", "verdict": n["status"], "reason": n["why"],
                    "results": None, "supported_lessons": [], "untested_explanations": [],
                    "further_investigation": {"justified": n["status"] in ("NEEDS DATA", "INSUFFICIENT HISTORY"), "how": n["why"], "why": n["status"]}})
    h = res.get("h71_0005")
    if h:
        out.append({"id": "H71-0005", "cycle": 2, "hypothesis": "accrual reversal (BOT 2, FB71)", "stage": "formal development test",
                    "verdict": h["return_verdict"] + ("; fundamental mechanism replicated" if h["fundamental_mechanism_replicated"] else
                                                      "; fundamental mechanism NOT replicated"),
                    "results": {"long_short": h["long_short_sector_relative_net"], "long_only": h["long_only_low_accrual_sector_relative_net"],
                                "mechanism": h["mechanism_next_year_change_in_roa_median_by_quintile"]},
                    "reason": h["rules"], "supported_lessons": [], "untested_explanations": [h["contamination"]],
                    "further_investigation": {"justified": True, "how": h["confirmatory_look"], "why": "BOT 2's request"}})
    return out


def supported_from(s: dict, x: dict) -> list:
    out = []
    ge, ic = s.get("gross_excess") or {}, s.get("ic") or {}
    if ge.get("mean") is not None:
        out.append(f"survival-period gross excess {ge['mean'] * 100:+.2f}%/month (t {ge.get('t') if ge.get('t') is None else round(ge['t'], 2)})")
    if ic.get("mean") is not None:
        out.append(f"mean rank correlation {ic['mean']:+.3f} (t {ic.get('t') if ic.get('t') is None else round(ic['t'], 2)})")
    if s.get("empty_months"):
        out.append(f"{s['empty_months']} of {s.get('months')} months had fewer than 20 eligible stocks")
    fr = ((s.get("factor_regression") or {}).get("coef") or {})
    big = [f"{k} {v['b']:+.2f} (t {v['t']:+.1f})" for k, v in fr.items() if k != "alpha" and abs(v.get("t") or 0) >= 2]
    if big:
        out.append("factor exposures: " + ", ".join(big))
    return out


def failure_library() -> dict:
    entries = cycle1_entries() + cycle2_entries()
    for e in entries:
        e["kind"] = ("REVISION" if e["id"].startswith("C72") or e["id"] == "H72-14" else "NEW EXPERIMENT")
    return {"entries": entries, "rule": "a REVISION changes the rule of an existing hypothesis and cannot use the data it was "
            "developed on as evidence; a NEW EXPERIMENT states a different mechanism", "count": len(entries)}


def check(idea: str, k: int = 3) -> list:
    """Library entries an idea resembles (keyword overlap), so failed research is not repeated by accident."""
    lib = failure_library()["entries"]
    q = MM.words(idea)
    hits = []
    for e in lib:
        sc = MM._score(q, MM.words(f"{e['hypothesis']} {e.get('mechanism', '')}"))
        if sc > 0.2:
            hits.append((round(sc, 3), e["id"], e["hypothesis"], e.get("verdict")))
    return sorted(hits, reverse=True)[:k]


# ------------------------------------------------------------------------------------------------ evidence packages
PACKAGE_FILES = {
    "PKG-FB72-C1": ["state/fb72/registry.jsonl", "data/fb72/protocol.json", "data/fb72/eligibility.json", "data/fb72/selection.json",
                    "data/fb72/dev/results.json", "data/fb72/dev/decisions.json", "data/fb72/dev/results_holdings.json.gz",
                    "data/fb72/eval_prereg.json", "data/fb72/eval/results.json", "data/fb72/eval/decisions.json",
                    "data/fb72/eval/results_holdings.json.gz", "data/fb72/postmortem.json", "data/fb72/diagnosis.json",
                    "data/fb72/frozen_manifest.json", "tools/fb72/lab.py", "tools/fb72/specs.py", "tools/fb72/stats.py",
                    "tools/fb72/decide.py", "tools/fb72/risk.py", "tools/fb72/postmortem.py"],
    "PKG-FB72-C2": ["state/fb72/registry.jsonl", "data/fb72/eco/protocol.json", "data/fb72/eco/results.json", "data/fb72/eco/holdings.json.gz",
                    "data/fb72/failure_library.json", "tools/fb72/eco.py", "tools/fb72/execution2.py", "tools/fb72/lab.py", "tools/fb72/stats.py"],
}
CHECKS = {
    "PKG-FB72-C1": ["the registry chain is intact and each stage's input hash appears in a record dated before the stage's output",
                    "no bar after 2024-06-28 was used (lab.HARD; Data masks it) and FB64 cohort B/C outcomes are not evidence",
                    "recompute H72-14's t-statistic from data/fb72/eval/results.json series (verify_package does)",
                    "the trial reconciliation in data/fb72/postmortem.json (17 counted, 16 Sharpe ratios) and its effect on the verdict",
                    "every development decision follows the gate in specs.PROTOCOL (decide.dev_gate)",
                    "the 8% kill-switch escalations: drawdowns of 27-37%"],
    "PKG-FB72-C2": ["PROTOCOL-2 (eco_hash) was recorded before data/fb72/eco/results.json was produced",
                    "no bar after 2021-01-08 entered the pilot (eco.restrict)",
                    "random agents went through the same adaptation and elimination as economic agents",
                    "survival and support follow eco.ELIM and eco.SUPPORT exactly; nothing was advanced",
                    "BOT 2's H71-0005 formal test follows its handoff's controls"],
}


def package(pid: str) -> dict:
    d = OUT / "packages" / pid
    d.mkdir(parents=True, exist_ok=True)
    files = {f: _h(ROOT / f) for f in PACKAGE_FILES[pid]}
    recs = RG.load()
    man = {"id": pid, "commit": _commit(), "branch": "claude-3/fb72", "files": files,
           "registry": {"records": len(recs), "head_hash": recs[-1]["hash"] if recs else None},
           "protocols": protocol_hashes(), "github_runs": RUNS if pid.endswith("C1") else {"eco": "see data/fb72/eco/results.json 'generated'"},
           "what_to_check": CHECKS[pid],
           "reproduce": ["git fetch origin claude-3/fb72 && git checkout claude-3/fb72",
                         "python -m tools.fb72 verify", "python -m unittest tests.test_fb72",
                         f"python -c \"from tools.fb72 import library as L; print(L.verify_package('{pid}'))\"",
                         "full lab stages run in GitHub (Actions -> FB72 strategy evolution lab); a re-run needs an amendment record"],
           "addressed_to": ["BOT 2 (claude-2): independent statistical review", "the independent Vault Auditor: no session or note holds "
                            "this role yet; the package is ready for whoever is assigned", "the CEO (the owner): final authorization"],
           "authority": "research evidence only; nothing in it approves a trade, paper trading or a strategy change"}
    (d / "manifest.json").write_text(json.dumps(man, indent=1))
    (d / "README.md").write_text(f"# {pid}\n\nIndependent-review evidence package for Financial Brain 72.0 ({'cycle 1 and its postmortem' if pid.endswith('C1') else 'the cycle 2 strategy-agent pilot'}).\n\n"
                                 "## What to check\n\n" + "\n".join(f"- {c}" for c in CHECKS[pid]) +
                                 "\n\n## Reproduce\n\n```bash\n" + "\n".join(man["reproduce"]) + "\n```\n\n"
                                 "Files and their SHA-256 hashes are in manifest.json. Research only: nothing here trades.\n")
    return man


def verify_package(pid: str) -> dict:
    man = json.loads((OUT / "packages" / pid / "manifest.json").read_text())
    bad = [f for f, h in man["files"].items() if h and _h(ROOT / f) != h and f != "state/fb72/registry.jsonl"]
    out = {"files_checked": len(man["files"]), "changed_since_package": bad, "registry": RG.verify()}
    if pid.endswith("C1"):
        s = (_j("eval/results.json") or {}).get("strategies", {}).get("H72-14")
        if s:
            x = ST.nw_t([r["net"] - r["bench"] for r in s["series"]])
            out["H72-14_t_recomputed"] = x["t"]
            out["H72-14_t_recorded"] = s["net_excess"]["t"]
            out["t_matches"] = abs(x["t"] - s["net_excess"]["t"]) < 1e-9
    else:
        res = _j("eco/results.json")
        if res:
            out["eco_protocol_matches"] = res.get("eco_hash") == (protocol_hashes().get("FB72-PROTOCOL-2") or {}).get("eco_hash")
            out["nothing_advanced"] = not any((x.get("advancement") or {}).get("advanced") for x in res["agents"].values())
    return out


# ------------------------------------------------------------------------------------------------ scorecard and next cycle
def scorecard() -> dict:
    lib = failure_library()["entries"]
    c1 = [e for e in lib if e["cycle"] == 1]
    res = _j("eco/results.json") or {}
    pop = res.get("population") or {}
    tests_file = (ROOT / "tests" / "test_fb72.py").read_text()
    n_unit = tests_file.count("    def test_")
    c2_agents = [e for e in lib if e["cycle"] == 2 and e["stage"] == "ecosystem pilot"]
    return {
        "hypotheses": {
            "cycle_1_cards": len(I.CARDS), "cycle_1_challengers_proposed": len(RG.of("challenger")),
            "cycle_2_economic_agents": len([e for e in c2_agents if e["id"] != "COMBO"]), "cycle_2_combination_agents": 1,
            "cycle_2_archived_before_testing": len([e for e in lib if e["cycle"] == 2 and e["stage"] == "before testing"]),
            "external_formal_tests": 1 if res.get("h71_0005") else 0,
            "received_not_tested": "FD-70: 9 families (2 used as inspiration for E06, E07; 4 overlap cycle 1; 3 queued)"},
        "rejected_before_testing": {"cycle_1": len([e for e in c1 if e["stage"] == "before testing"]),
                                    "cycle_2": len([e for e in lib if e["cycle"] == 2 and e["stage"] == "before testing"])},
        "financial_experiments": {
            "cycle_1": {"hypotheses_tested": 7, "signal_definitions_development": 16, "evaluation_tests": 1},
            "cycle_2": {"economic_agents": pop.get("economic_agents"), "variant_trials": 33, "combination": 1,
                        "random_control_agents": pop.get("random_agents"), "baselines": 6, "formal_test_h71_0005": 1,
                        "trials_counted_on_the_development_window": pop.get("trials_counted_on_this_window")}},
        "outcomes": {
            "cycle_1": {"dev_failed": 4, "dev_inconclusive": 1, "eval_inconclusive": 1, "supported": 0},
            "cycle_2": {"economic_survivors": pop.get("economic_survivors"), "random_survivors": pop.get("random_survivors"),
                        "economic_survival_rate": pop.get("economic_survival_rate"), "random_survival_rate": pop.get("random_survival_rate"),
                        "statistically_supported": pop.get("supported"), "advanced": 0,
                        "h71_0005": (res.get("h71_0005") or {}).get("return_verdict")}},
        "engineering_tests": {"unit_tests_in_tests/test_fb72.py": n_unit,
                              "what_they_are": "synthetic-world tests of code paths (invented prices and filings): they show the "
                                               "machinery works, never that a strategy works"},
        "post_hoc_sensitivity_flat_cost": {k: v for k, v in ((_j("eco/sensitivity_flat10.json") or {}).get("population") or {}).items()
                                           if k in ("economic_survivors", "random_survivors", "economic_survival_rate", "random_survival_rate", "supported")},
        "approved_for_trading": 0, "approved_for_additional_research": 0,
        "definitions": {"tested": "a return was computed on market data under a frozen protocol",
                        "supported": "passed the preregistered statistical criteria (Holm and deflated Sharpe across all trials)",
                        "engineering test": "a test of code on synthetic data"}}


def next_cycle() -> list:
    res = _j("eco/results.json") or {}
    surv = [k for k, x in (res.get("agents") or {}).items() if x.get("survived")]
    items = [
        {"priority": 1, "item": "An evaluation window the owner authorizes", "why": "both FB72 windows are spent; without unseen data no "
         "result can become evidence", "options": ["a single preregistered look at 2025-01..2026-11 bars, coordinated with BOT 2 because "
         "FB64 cohort C's outcomes run to 2025-12 (owner's written approval needed)", "forward accumulation through FB67's shadow-forecast "
         "gate (owner's grant needed; no orders)", "survivorship-free history before 2016 (paid: not requested)"], "needs": "the owner"},
        {"priority": 2, "item": "Power before testing", "why": "cycle 1 could detect only about 1.2%/month; the postmortem shows the "
         "minimum detectable effect must be stated and accepted before a window is spent", "needs": "nothing (method change)"},
        {"priority": 3, "item": "Independent review of the packages", "why": "no inventor approves its own research",
         "needs": "BOT 2 (queued as Q71-0042) and a Vault Auditor assignment by the owner"},
        {"priority": 4, "item": "Kill-switch-compatible designs", "why": "every long-only strategy so far carried the market's 27-37% "
         "drawdown; an exposure-capped design is a new strategy that must be specified and tested on unseen data; the 8% limit is not "
         "changed", "needs": "the owner's decision whether long-only stock strategies are in scope under the 8% limit"},
        {"priority": 5, "item": "Data for archived ideas", "why": "N01 (supplier links), N02 (accounting-change concepts: a free "
         "re-download), cycle 1's H72-16 (Form 4)", "needs": "BOT 1 (requests sent) and a cache rebuild"},
    ]
    sens = _j("eco/sensitivity_flat10.json") or {}
    cand = [k for k, x in (sens.get("agents") or {}).items() if x.get("survived") and ((x.get("survival") or {}).get("empty_months") or 0) <= 6]
    if cand:
        items.insert(1, {"priority": 2, "item": "Preregister " + ", ".join(cand) + " for a test on unseen data",
                         "why": "would have passed every elimination criterion under cycle 1's flat costs (post hoc, amendment 1); "
                         "eliminated in the preregistered pilot by the defective cost model; not statistically supported",
                         "needs": "the evaluation window of item 1"})
        for i, x in enumerate(items):
            x["priority"] = i + 1
    if surv:
        items.insert(0, {"priority": 0, "item": "Independent review of the pilot survivors " + ", ".join(surv),
                         "why": "they passed every elimination criterion on development data only", "needs": "BOT 2 / auditor, then unseen data"})
    return items


def write_all() -> dict:
    lib = failure_library()
    (OUT / "failure_library.json").write_text(json.dumps(lib, indent=1, default=float))
    sc = scorecard()
    (OUT / "scorecard.json").write_text(json.dumps(sc, indent=1, default=float))
    nx = next_cycle()
    (OUT / "next_cycle.json").write_text(json.dumps(nx, indent=1))
    pk = {pid: package(pid) for pid in PACKAGE_FILES}
    return {"library": lib["count"], "scorecard": sc, "next": len(nx), "packages": list(pk)}
