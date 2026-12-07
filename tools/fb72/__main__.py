"""
python -m tools.fb72 <command>   (Financial Brain 72.0 PROJECT EVOLUTION; research only, never trades)

  status        the cycle's progress, registry and stage files
  verify        registry chain + the frozen FB63.1 / FB64 decision files unchanged since the recovery record
  init          record recovery, diagnosis, intake, cards, memory, critiques, lineage, protocol, specs, rubric (once)
  select        after the eligibility stage: score, select at most five, freeze data/fb72/selection.json
  decide-dev    after the develop stage: gates, risk and execution reviews, failure analyses, evaluation preregistration
  decide-eval   after the evaluate stage: gates, Holm, reviews, failure analyses, ledger verdicts (dead/testing only)
  report <dir>  command center note and checkpoint (default: Company/ in this repo)
  diagnose      print the zero-trade diagnosis
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from . import (VERSION, critique as CR, cycle as CY, decide as DC, diagnose as DG, ideas as I, lab as LB, memory as MM,
               priority as PR, recovery as RC, registry as RG, specs as SP)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72"


def _fh(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _w(p: Path, obj) -> str:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, sort_keys=True, default=str))
    return _fh(p)


def _has(kind, key=None, value=None) -> bool:
    return any(r["kind"] == kind and (key is None or r["body"].get(key) == value) for r in RG.load())


def init() -> None:
    if _has("protocol"):
        print("already initialised: the protocol is frozen (a change needs an amendment record)")
        return
    rec = RC.run()
    man = RC.frozen_manifest()
    mh = _w(OUT / "frozen_manifest.json", man)
    RG.append("recovery", {**rec, "frozen_manifest_file": "data/fb72/frozen_manifest.json", "file_hash": mh})
    dg = DG.run()
    dh = _w(OUT / "diagnosis.json", dg)
    RG.append("diagnosis", {k: v for k, v in dg.items() if k != "cases"} | {"file": "data/fb72/diagnosis.json", "file_hash": dh})
    RG.append("intake", I.intake())
    for c in I.CARDS:
        RG.append("hypothesis", {**c, "body_hash": RG.body_hash(c), "status": "IDEA"})
    for m in MM.all_lookups():
        RG.append("memory", m)
    for r in CR.all_reviews():
        RG.append("critique", r)
    for parent, child, kind, why in [
            ("H72-01", "H72-14", "child (pre-results revision)", "answers the working-capital objection; written before H72-01 was tested"),
            ("H72-05", "H72-12", "merged", "same mechanism; would double the trials"),
            ("H72-01", "H72-18", "control arm", "the low-cash-conversion mirror of H72-01, measured beside it"),
            ("H-040 (ledger, dead)", "H72-08", "rejected duplicate", "a within-industry version of a dead, already-seen factor family")]:
        RG.append("lineage", {"parent": parent, "child": child, "relation": kind, "why": why})
    proto = {"protocol": SP.PROTOCOL, "params": LB.PARAMS, "variants": LB.VARIANTS, "controls": LB.CONTROLS, "lab_hash": LB.lab_hash(),
             "version": VERSION}
    ph = _w(OUT / "protocol.json", proto)
    RG.append("protocol", {"id": SP.PROTOCOL["id"], "lab_hash": LB.lab_hash(), "file": "data/fb72/protocol.json", "file_hash": ph,
                           "files": {f: _fh(Path(LB.__file__).parent / f) for f in ("lab.py", "specs.py", "stats.py", "decide.py", "risk.py", "priority.py")}})
    for sid, s in sorted(SP.SPECS.items()):
        RG.append("spec", {**s, "body_hash": RG.body_hash(s)})
    RG.append("priority", {"stage": "rubric frozen before the eligibility counts", "rubric": PR.__doc__, "judgment": PR.JUDGMENT,
                           "no_free_parameter": sorted(PR.NO_FREE_PARAMETER), "max_selected": PR.MAX_SELECTED})
    RG.append("cycle", {"event": "start", "budget": CY.BUDGET, "stop": CY.STOP, "state": CY.STATE})
    print(f"initialised: {len(RG.load())} records; FB64 report recount matches: {rec['FB64']['all_match']}")


def select() -> None:
    el = OUT / "eligibility.json"
    if not el.exists():
        raise SystemExit("run the eligibility stage first (GitHub)")
    e = json.loads(el.read_text())
    proto = RG.of("protocol")[-1]["body"]
    if e.get("lab_hash") != proto["lab_hash"]:
        raise SystemExit("refused: the eligibility counts come from a different lab version")
    if _has("selection"):
        raise SystemExit("refused: a selection is already recorded")
    RG.append("eligibility", {"file": "data/fb72/eligibility.json", "file_hash": _fh(el), "counts": e["counts"], "coverage": e["coverage"]})
    rows = PR.score(e["counts"])
    picked = PR.select(rows)
    dev = [r["hypothesis"] for r in rows if r["hypothesis"] in picked and r["path"] == "DEVELOPMENT"]
    conf = [r["hypothesis"] for r in rows if r["hypothesis"] in picked and r["path"] == "CONFIRMATORY"]
    RG.append("priority", {"stage": "scores", "rows": rows})
    body = {"development": dev, "confirmatory": conf, "children": ["H72-14"] if "H72-01" in dev else [], "lab_hash": proto["lab_hash"],
            "scores": {r["hypothesis"]: r["total"] for r in rows}, "not_selected": [r["hypothesis"] for r in rows if r["hypothesis"] not in picked],
            "rule": "at most five, highest total first, ties by id; gates: committee TEST, data available, sample"}
    sh = _w(OUT / "selection.json", body)
    RG.append("selection", {**body, "file": "data/fb72/selection.json", "file_hash": sh})
    print(json.dumps({"development": dev, "confirmatory": conf}, indent=1))


def decide_dev() -> None:
    res = json.loads((OUT / "dev" / "results.json").read_text())
    sel = json.loads((OUT / "selection.json").read_text())
    if res.get("selection_hash") != _fh(OUT / "selection.json"):
        raise SystemExit("refused: the development results were not produced from the recorded selection")
    if _has("preregistration"):
        raise SystemExit("refused: the evaluation is already preregistered")
    dd = DC.decide_dev(res, sel)
    _w(OUT / "dev" / "decisions.json", dd)
    for sid in sel["development"]:
        s = res["strategies"][f"{sid}:base"]
        RG.append("dev_result", {"hypothesis": sid, "net_excess": s["net_excess"], "gross_excess": s["gross_excess"], "months": s["months"],
                                 "placebo": s.get("placebo"), "factor_alpha": ((s.get("factor_regression") or {}).get("coef") or {}).get("alpha"),
                                 "results_file_hash": _fh(OUT / "dev" / "results.json")})
        RG.append("decision", {"hypothesis": sid, "stage": "development", **dd["gates"][sid]})
        RG.append("risk_review", {"hypothesis": sid, "stage": "development", **dd["risk"][sid]})
        RG.append("execution_review", {"hypothesis": sid, "stage": "development", **dd["execution"][sid]})
        RG.append("audit", {"hypothesis": sid, "stage": "development", "second_path": s.get("audit_second_path"),
                            "label": "same-model recomputation on a separate code path; not an independent party"})
        if sid in dd["failures"]:
            RG.append("failure_analysis", {"hypothesis": sid, "title": I.by_id()[sid]["title"], **dd["failures"][sid]})
    plan = DC.eval_plan(sel, dd, res)
    plan["lab_hash"] = res["lab_hash"]
    ph = _w(OUT / "eval_prereg.json", plan)
    RG.append("preregistration", {"stage": "evaluation", **plan, "file": "data/fb72/eval_prereg.json", "file_hash": ph})
    print(json.dumps({k: v["verdict"] for k, v in dd["gates"].items()}, indent=1))
    print("evaluation plan:", plan["strategies"])


def decide_eval() -> None:
    res = json.loads((OUT / "eval" / "results.json").read_text())
    if res.get("prereg_hash") != _fh(OUT / "eval_prereg.json"):
        raise SystemExit("refused: the evaluation results were not produced from the recorded preregistration")
    if _has("eval_result"):
        raise SystemExit("refused: evaluation decisions already recorded")
    de = DC.decide_eval(res)
    _w(OUT / "eval" / "decisions.json", de)
    for sid, s in res["strategies"].items():
        RG.append("eval_result", {"hypothesis": sid, "net_excess": s["net_excess"], "months": s["months"], "placebo": s.get("placebo"),
                                  "deflated_sharpe": s.get("deflated_sharpe"), "holm": de["holm"].get(sid),
                                  "results_file_hash": _fh(OUT / "eval" / "results.json")})
        RG.append("decision", {"hypothesis": sid, "stage": "evaluation", **de["gates"][sid]})
        RG.append("risk_review", {"hypothesis": sid, "stage": "evaluation", **de["risk"][sid]})
        RG.append("execution_review", {"hypothesis": sid, "stage": "evaluation", **de["execution"][sid]})
        RG.append("audit", {"hypothesis": sid, "stage": "evaluation", "second_path": s.get("audit_second_path"),
                            "label": "same-model recomputation on a separate code path; not an independent party"})
        if sid in de["failures"]:
            RG.append("failure_analysis", {"hypothesis": sid, "title": I.by_id()[sid]["title"], **de["failures"][sid]})
    print(json.dumps({k: v["verdict"] for k, v in de["gates"].items()}, indent=1))


def verify() -> int:
    v = RG.verify()
    rec = [r for r in RG.load() if r["kind"] == "recovery"]
    same = None
    if rec:
        old = json.loads((OUT / "frozen_manifest.json").read_text())
        now = RC.frozen_manifest()
        changed = sorted(k for k in old if old[k] != now.get(k))
        same = {"files": len(old), "changed": changed, "missing": sorted(set(old) - set(now))}
    print(json.dumps({"registry": v, "frozen_decisions": same}, indent=1))
    return 0 if v["chain_intact"] and (same is None or (not same["changed"] and not same["missing"])) else 1


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        print(json.dumps(CY.status(), indent=1))
    elif cmd == "verify":
        return verify()
    elif cmd == "init":
        init()
    elif cmd == "select":
        select()
    elif cmd == "decide-dev":
        decide_dev()
    elif cmd == "decide-eval":
        decide_eval()
    elif cmd == "report":
        from . import report
        report.write(Path(argv[1]) if len(argv) > 1 else ROOT / "Company")
    elif cmd == "diagnose":
        d = DG.run()
        print(json.dumps({k: v for k, v in d.items() if k != "cases"}, indent=1, default=str))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
