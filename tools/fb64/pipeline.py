"""
The FB64 stages for one cohort (phases 6-7), in order, in one GitHub job:

  select + snapshot   tools/fb64/select.py (BOT 3's snapshot_case freezes each information set, with its no-future-data checks)
  decide              BOT 3's guarded decide (one process per case; an audit hook refuses any file outside the case snapshot)
  outcome             refused by BOT 3's code unless every decision record exists and matches its hash
  simulate            BOT 3's execution rule for approved buys and the counterfactual candidate order
  audits              BOT 3's audit (A1-A8) and BOT 2's independent audit (S1-S6); results never overwrite each other
  earnings check      the estimated next report date vs the first report EDGAR shows after the decision

BOT 3's modules read their data folder from FB631_DATA, which must point at data/fb64 before they are imported. Licensed
prices (Yahoo, Alpaca) are removed from the commit by strip_licensed() after the job has cached them.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import protocol as PR

ROOT = PR.ROOT
LICENSED = ("prices_*.csv",)


def env():
    want = str(PR.DATA)
    if os.environ.get("FB631_DATA") != want:
        os.environ["FB631_DATA"] = want
    from tools.fb631 import cohort as CO
    if str(CO.DATA) != want:
        raise SystemExit(f"tools.fb631 was imported before FB631_DATA was set: its data folder is {CO.DATA}, not {want}")
    return CO


def earnings_check(cid: str) -> dict:
    """Out-of-sample check of 63.1's report-date estimate: the first 10-Q / 10-K / 8-K item 2.02 accepted after the decision."""
    CO = env()
    from tools.fb63 import fetch as FX
    from tools.fb631.collect import full_submissions
    case = CO.CASES / cid
    dec = json.loads((case / "decision" / "decision.json").read_text())
    nr = dec["decision"].get("next_report") or {}
    at = datetime.fromisoformat(dec["decision_timestamp"])
    sub = full_submissions(dec["company"]["cik"])
    after = FX.filings_between(sub, at, at + timedelta(days=200))
    rep = [f for f in after if f["form"] in ("10-Q", "10-K", "10-KT") or (f["form"] == "8-K" and "2.02" in str(f.get("items") or ""))]
    first = rep[0] if rep else None
    out = {"case": cid, "estimate": nr.get("expected_around"), "estimate_method": nr.get("method"), "status_at_decision": nr.get("status"),
           "first_report_after": first and {"form": first["form"], "accepted": first["acceptanceDateTime"], "items": first.get("items")},
           "made": CO.now(), "note": "data after the decision, read only once the decision record was sealed"}
    if first and nr.get("expected_around"):
        out["error_days"] = (datetime.fromisoformat(first["acceptanceDateTime"].replace("Z", "+00:00")).date()
                             - datetime.fromisoformat(nr["expected_around"]).date()).days
    return out


def seal(message: str) -> str:
    """Amendment 2: commit and push what exists so far (raw prices are git-ignored), so git itself shows each case's snapshot
    committed no later than its decision and the decision before any outcome (BOT 3's A4). Only inside GitHub Actions."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return "not in GitHub Actions: nothing committed"
    import subprocess
    r = subprocess.run(["bash", "tools/save.sh", message, "data/fb64/cases", "state/fb64"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"could not seal ({message}): {r.stderr[-400:]}")
    return r.stdout.strip()[-200:]


def run(cohort: str) -> dict:
    CO = env()
    from tools.fb631 import collect as CL, audit as AU
    from tools.fb66 import audit631 as IA
    from . import select as SE
    c = PR.check()
    if not c["ok"]:
        raise SystemExit(f"FB64 protocol check failed: {json.dumps(c)}")
    CO.require_protocol()
    if cohort == "B":
        reg = PR.registry()
        if not any(r["body"].get("kind") == "evaluation_config_frozen" for r in reg):
            raise SystemExit("cohort B needs the evaluation configuration frozen after the pilot (python -m tools.fb64 freeze-eval)")
    PR.register("stage", {"cohort": cohort, "stage": "started", "protocol_check": c})
    log = {"cohort": cohort, "started": CO.now()}
    log["selection"] = SE.select_cohort(cohort)
    log["sealed_snapshots"] = seal(f"FB64 cohort {cohort}: snapshots sealed (no decision yet)")
    log["decide_rc"] = CO.decide_all()
    log["decisions_verified"] = CO.verify_decisions() or "all decision records exist and match their hashes"
    log["sealed_decisions"] = seal(f"FB64 cohort {cohort}: decisions sealed before any outcome is downloaded")
    log["outcome_rc"] = CL.outcome_all()
    log["simulate_rc"] = CL.simulate_all()
    log["bot3_audit_rc"] = AU.run_all(True)
    ia = IA.run(save=False, cases_dir=CO.CASES)
    from tools.fb46.common import write_json
    write_json(ROOT / "state" / "fb64" / "audit_independent.json", ia)
    log["bot2_audit"] = ia["summary"]
    ec = []
    for cid in CO.case_ids():
        p = CO.CASES / cid / "results" / "earnings_check.json"
        if (CO.CASES / cid / "decision" / "decision.json").exists() and not p.exists():
            try:
                CO.write_json(p, earnings_check(cid))
            except Exception as e:  # noqa: BLE001
                CO.write_json(p, {"case": cid, "error": f"{type(e).__name__}: {str(e)[:200]}"})
        if p.exists():
            ec.append(json.loads(p.read_text()))
    log["earnings_checks"] = len(ec)
    log["finished"] = CO.now()
    CO.write_json(PR.DATA / "results" / f"run_{cohort}.json", log)
    PR.register("stage", {"cohort": cohort, "stage": "completed", "cases": [s["case"] for s in log["selection"]["strata"]],
                          "selection": {r: sum(1 for s in log["selection"]["strata"] if s["result"] == r) for r in ("PICKED", "EMPTY", "INELIGIBLE")},
                          "decide_rc": log["decide_rc"], "bot3_audit_rc": log["bot3_audit_rc"], "bot2_audit": log["bot2_audit"]})
    return log


def strip_licensed(root: Path = None) -> list:
    """Remove raw price files (Yahoo, Alpaca-derived bars) from every case before the commit; their SHA-256 stay in the
    case manifests (snapshot MANIFEST.json, outcome OUTCOME.json), so a re-fetch can be verified."""
    base = (root or PR.DATA) / "cases"
    gone = []
    for pat in LICENSED:
        for p in sorted(base.glob(f"*/snapshot/{pat}")) + sorted(base.glob(f"*/outcome/{pat}")):
            gone.append(str(p.relative_to(PR.ROOT if root is None else root.parent.parent)))
            p.unlink()
    return gone
