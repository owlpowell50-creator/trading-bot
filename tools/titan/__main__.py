"""Command line for PROJECT TITAN (Financial Brain 47.0-54.0). See tools/titan/__init__.py."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .common import STATE, chain_read, write_json


def _p(x):
    print(json.dumps(x, indent=1, default=str)[:20000])


def run_all(save=False, record=True):
    """Every module once, in dependency order; returns the bundle the dashboards and the checkpoint are built from."""
    from . import adversarial as AD, allocation as AL, inventory as INV, lab as LB, network as NW, perf as PF, pipeline as PL, regime as RG, release as RL, report as RP
    from . import security as SE
    base_reg = INV.registry()                                   # baseline: the Brain before Titan (Titan's own components and evidence left out)
    pre = [c for c in base_reg["components"] if not c["id"].startswith("titan.")]
    counts = {}
    for c in pre:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    baseline = {"counts_without_titan": counts, "requirements_unmet": sum(1 for c in pre for x in c["requirements"] if x["result"] == "FAIL"),
                "computed": base_reg["generated"], "note": "same moment, without Titan's security scan and performance audit as evidence"}
    sec = SE.run(save=save)
    perf = PF.run(save=save)
    reg = INV.registry(security=sec, perf=PF.component_status(perf))
    post = [c for c in reg["components"] if not c["id"].startswith("titan.")]
    baseline["after_titan_evidence"] = {"requirements_unmet": sum(1 for c in post for x in c["requirements"] if x["result"] == "FAIL")}
    rv = AD.run(record=record, perf=perf)
    g = NW.build(save=save)
    obs = NW.observed_development()
    holdings = list(json.loads((STATE.parent / "alpaca_snapshot.json").read_text()).get("positions", []))
    trace = NW.trace(g, "Semiconductors", observed=obs, holdings=[p["symbol"] for p in holdings])
    D = RG.Data()
    rg = RG.assess(D=D, with_sensitivity=True)
    lab = {"proposals": LB.proposals(rv, rg.get("strategy_sensitivity")), "experiments": []}
    for row in chain_read(LB.LOG):
        b = row["body"]
        if b.get("kind") == "result":
            prot = next(x["body"] for x in chain_read(LB.LOG) if x["body"].get("kind") == "protocol" and x["body"]["id"] == b["id"])
            lab["experiments"] = [e for e in lab["experiments"] if e["id"] != b["id"]] + [{"id": b["id"], "question": prot["spec"]["question"], "decision": b["decision"],
                                                                                         "interpretation": b["interpretation"], "results": b["results"]}]
    al = AL.evaluate()
    rr = AL.risk_review(al)
    wf = PL.semis_after_fall(D=D, g=g, record=record)
    with tempfile.TemporaryDirectory() as tmp:
        bad = RL.demo_failing_test(Path(tmp))
        rel = RL.gate("titan-demo-H", "0.0-demo", ["titan.readiness"], extra=[str(bad)], run_compat=False, record=record,
                      security=INV.security_by_component(sec), perf=PF.component_status(perf))
    bundle = {"readiness": reg, "perf": perf, "reviews": rv, "network": g, "trace": trace, "regime": rg, "lab": lab, "allocation": al, "risk_review": rr,
              "security": sec, "workflow": wf, "release_demo": rel}
    bundle["questions"] = PL.questions(bundle)
    bundle["before_after"] = PL.before_after(bundle["questions"], sec, perf, rel, rv)
    bundle["graph_metrics"] = RP.graph_metrics()
    bundle["demos"] = {
        "A adversarial": f"{len(rv['reviews'])} theses: " + ", ".join(f"{k} {v}" for k, v in rv["counts"].items()) + "; H-006 / H-008 contested by the FB46 lab and "
                         "multiple testing; the COST NO TRADE decision survives (SUPPORTED WITH LIMITATIONS)",
        "B network": f"NVDA {obs.get('fall_from_recent_swing_high')} from its {obs.get('swing_high_date')} high traced to {len(trace['directly_exposed'])} members, "
                     f"{len(trace['documented_links'])} documented links, two hops {[x['path'] for x in trace['two_hop']]}",
        "C experiment": "; ".join(f"{e['id']} {e['decision']}" for e in lab["experiments"]),
        "D regime": f"{rg['as_of']}: {rg['classification']['labels']}; sensitivity grouped by the previous month-end's regime",
        "E security": f"simulated malicious 8-K: passed {sec['injection_tests']['passed']}",
        "F performance audit": f"reproduced: {[(s['strategy'], s['status']) for s in perf['strategies']]}; planted errors caught {perf['demonstration']['caught_both']}",
        "G allocation": f"{len(al['candidates'])} candidates under 3 assumption sets; CRO dry run rejects under the cash policy",
        "H production control": f"failing integration test -> {rel['decision']}",
        "I workflow": f"{wf['question']} -> {wf['final']} ({len(wf['stages'])} stages, journaled)"}
    if save:
        write_json(STATE / "readiness.json", reg)
        write_json(STATE / "regime.json", rg)
        write_json(STATE / "allocation.json", {**al, "risk_review": rr})
        write_json(STATE / "questions.json", {"questions": bundle["questions"], "before_after": bundle["before_after"]})
        write_json(STATE / "lab.json", lab)
        RP.PR.write_text(RP.readiness_note(reg, chain_read(RL.LOG), sec, perf))
        RP.CC.write_text(RP.command_center(bundle))
        RP.checkpoint(bundle, baseline)
    return bundle


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.titan")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("all"); a.add_argument("--save", action="store_true"); a.add_argument("--no-record", action="store_true")
    sub.add_parser("audit"); r = sub.add_parser("readiness"); r.add_argument("--save", action="store_true")
    rl = sub.add_parser("release"); rl.add_argument("name"); rl.add_argument("--components", default=""); rl.add_argument("--base", default="origin/main")
    rl.add_argument("--extra-test", action="append", default=[]); rl.add_argument("--approval"); rl.add_argument("--trading", action="store_true")
    s = sub.add_parser("security"); s.add_argument("--save", action="store_true")
    p = sub.add_parser("perf"); p.add_argument("--save", action="store_true")
    sub.add_parser("review"); n = sub.add_parser("network"); n.add_argument("--shock", default="Semiconductors")
    g = sub.add_parser("regime"); g.add_argument("--as-of"); g.add_argument("--sensitivity", action="store_true")
    lb = sub.add_parser("lab"); lb.add_argument("action", nargs="?", default="proposals"); lb.add_argument("eid", nargs="?")
    sub.add_parser("allocate"); w = sub.add_parser("workflow"); w.add_argument("question", nargs="?", default="semis")
    sub.add_parser("questions"); sub.add_parser("dashboards"); sub.add_parser("verify"); sub.add_parser("data")
    a = ap.parse_args(argv)
    if a.cmd in ("all", "dashboards", "questions"):
        b = run_all(save=(a.cmd != "questions") and getattr(a, "save", True), record=not getattr(a, "no_record", False))
        if a.cmd == "questions":
            _p(b["questions"])
        else:
            _p(b["demos"])
        return 0
    if a.cmd in ("audit", "readiness"):
        from . import inventory as INV
        reg = INV.registry()
        _p({"counts": reg["counts"], "components": [(c["id"], c["status"], c["why"][:90]) for c in reg["components"]]})
        if getattr(a, "save", False):
            write_json(STATE / "readiness.json", reg)
        return 0
    if a.cmd == "release":
        from . import release as RL
        m = RL.gate(a.name, "manual", [c for c in a.components.split(",") if c], base=a.base, extra=a.extra_test, approval=a.approval, trading=a.trading)
        _p({k: m[k] for k in ("release", "commit", "base", "decision", "blocked_by", "rollback")})
        return 0 if m["decision"] == "PROMOTE" else 1
    if a.cmd == "security":
        from . import security as SE
        res = SE.run(save=a.save)
        _p({k: res[k] for k in ("ok", "write_scan", "workflow_audit", "injection_tests")})
        return 0 if res["ok"] else 1
    if a.cmd == "perf":
        from . import perf as PF
        res = PF.run(save=a.save)
        _p([{k: s[k] for k in ("strategy", "status", "matches", "discrepancies", "limitations")} for s in res["strategies"]])
        return 0
    if a.cmd == "review":
        from . import adversarial as AD
        _p(AD.for_cio(AD.run()))
        return 0
    if a.cmd == "network":
        from . import network as NW
        g = NW.build()
        _p(NW.trace(g, a.shock, observed=NW.observed_development()))
        return 0
    if a.cmd == "regime":
        from . import regime as RG
        _p(RG.assess(a.as_of, with_sensitivity=a.sensitivity))
        return 0
    if a.cmd == "lab":
        from . import lab as LB
        if a.action == "run" and a.eid:
            _p(LB.run(a.eid))
        elif a.action == "register" and a.eid:
            _p(LB.register(a.eid))
        else:
            _p(LB.proposals())
        return 0
    if a.cmd == "allocate":
        from . import allocation as AL
        res = AL.evaluate()
        _p({"candidates": [(c["name"], round(c["vol"], 4), round(c["stress_loss_A"], 4), c["expected_return_under_assumptions"]) for c in res["candidates"]],
            "risk_review": AL.risk_review(res)})
        return 0
    if a.cmd == "workflow":
        from . import pipeline as PL
        _p(PL.semis_after_fall())
        return 0
    if a.cmd == "data":
        from . import data as DT
        res = DT.run_all()
        _p(res)
        return 0 if all(p_.get("ok") for p_ in res["parts"].values()) else 1
    if a.cmd == "verify":
        from .common import chain_verify
        bad = 0
        for f in sorted(STATE.glob("*.jsonl")):
            ok, why = chain_verify(f)
            print(f"{f.name}: {len(chain_read(f))} records, {'intact' if ok else 'BROKEN: ' + why}")
            bad += not ok
        return 1 if bad else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
