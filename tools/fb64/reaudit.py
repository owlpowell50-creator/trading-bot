"""
Re-audit (stage "reaudit"): BOT 3's audit (A1-A8) and BOT 2's independent audit run again over every stored case, after
the outcome records are committed.

Why it exists: BOT 3's check A4 proves the seal order from git (snapshot committed no later than the decision, the
decision before any outcome file). Inside the evaluation job the outcome files are not committed until the job ends, so
A4 reads "NOT CHECKABLE" there. Running the audits again in a later job, with the full history checked out and the raw
prices restored from the run cache, lets A4 give a real answer. Nothing is decided, revealed or simulated again; the first
audit records stay in git history (the evaluation commit), and this run is a new registry entry.
"""
from __future__ import annotations

from . import pipeline as PL
from . import protocol as PR


def run() -> dict:
    CO = PL.env()
    from tools.fb631 import audit as AU
    from tools.fb66 import audit631 as IA
    from tools.fb46.common import write_json
    c = PR.check()
    if not c["ok"]:
        raise SystemExit(f"FB64 protocol check failed: {c}")
    CO.require_protocol()
    PR.register("stage", {"cohort": "A+B", "stage": "re-audit started", "why": "A4 needs the outcome commits, made after the first audit ran"})
    rc = AU.run_all(True)
    ia = IA.run(save=False, cases_dir=CO.CASES)
    write_json(PR.ROOT / "state" / "fb64" / "audit_independent.json", ia)
    import json
    a4 = {}
    for cid in CO.case_ids():
        p = CO.CASES / cid / "results" / "audit.json"
        if p.exists():
            r = [x["result"] for x in json.loads(p.read_text())["checks"] if x["n"] == "A4"]
            a4[r[0] if r else "missing"] = a4.get(r[0] if r else "missing", 0) + 1
    out = {"bot3_audit_rc": rc, "bot3_A4": a4, "bot2_audit": ia["summary"]}
    PR.register("stage", {"cohort": "A+B", "stage": "re-audit completed", **out})
    return out
