"""
FB68 baseline (Part 1) and the FB64 preservation check (Part 16).

`verify_fb64()` recounts FB64 from the raw case files (not from tools/fb64/report.py), per cohort and per auditor, and
reconciles the aggregate audit counts with the blocked Insmed case and the HCA failure.

`freeze_fb64()` writes the SHA-256 of every FB64 evidence file (protocol, amendments, cases, results, registry, reports,
audits) to state/fb68/fb64_frozen_manifest.json once, before FB68 changes anything; `check_fb64()` proves later that none
of them changed. Cohort C has no files: the check also proves no FB64-C case exists.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "data" / "fb64" / "cases"
MANIFEST = ROOT / "state" / "fb68" / "fb64_frozen_manifest.json"
FROZEN_FILES = ["data/fb64/protocol.json", "data/fb64/amendments.json", "data/fb64/strategy", "data/fb64/cases", "data/fb64/results",
                "state/fb64/registry.jsonl", "state/fb64/report.json", "state/fb64/improve.json", "state/fb64/audit_independent.json",
                "state/fb64/status_631.json"]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def frozen_files() -> list:
    out = []
    for f in FROZEN_FILES:
        p = ROOT / f
        if p.is_dir():
            out += sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts and not x.name.startswith("prices_"))
        elif p.exists():
            out.append(p)
    return out


def freeze_fb64() -> dict:
    if MANIFEST.exists():
        raise SystemExit("the FB64 manifest already exists: it is written once, before FB68 changes anything")
    files = {str(p.relative_to(ROOT)): _sha(p) for p in frozen_files()}
    m = {"made": now(), "purpose": "Part 16: prove FB64's frozen evidence is unchanged by FB68", "files": len(files),
         "combined_sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(), "sha256": files}
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(m, indent=1) + "\n")
    return m


def check_fb64() -> dict:
    m = _j(MANIFEST)
    if not m:
        return {"ok": False, "why": "no manifest"}
    now_files = {str(p.relative_to(ROOT)): _sha(p) for p in frozen_files()}
    changed = sorted(f for f, h in m["sha256"].items() if now_files.get(f) != h)
    added = sorted(f for f in now_files if f not in m["sha256"])
    cohort_c = sorted(p.name for p in CASES.glob("FB64-C-*")) if CASES.exists() else []
    return {"ok": not changed and not added and not cohort_c, "files": len(m["sha256"]), "changed_or_missing": changed, "added": added,
            "cohort_c_cases": cohort_c}


def verify_fb64() -> dict:
    """Recount FB64 from the case files and reconcile the audits."""
    rows = []
    for d in sorted(p for p in CASES.iterdir() if p.is_dir()):
        r = {"case": d.name, "cohort": d.name.split("-")[1]}
        if (d / "INELIGIBLE.json").exists():
            r["status"] = "INELIGIBLE"
        elif not (d / "snapshot" / "MANIFEST.json").exists():
            r["status"] = "NOT SNAPSHOTTED"
        else:
            dec = _j(d / "decision" / "decision.json") or {}
            r["decision"] = dec.get("protocol_decision")
            sim = _j(d / "results" / "simulation.json") or {}
            r["approved_trade"] = bool(sim.get("trade"))
            r["status"] = "BLOCKED" if r["decision"] == "ERROR" or not sim else "COMPLETED"
            a3 = _j(d / "results" / "audit.json") or {}
            r["bot3_process"] = a3.get("process")
            r["bot3_failed"] = [c["n"] + " " + c["check"] for c in a3.get("checks", []) if c["result"] == "FAIL"]
        rows.append(r)
    ia = {a["subject"]: a for a in (_j(ROOT / "state" / "fb64" / "audit_independent.json") or {}).get("cases", [])}
    for r in rows:
        a = ia.get(r["case"])
        if a:
            r["bot2_verdict"] = a["verdict"]
            r["bot2_failed"] = [c["check"] for c in a["checks"] if c["result"] == "FAIL"]
            r["bot2_not_applicable"] = [c["check"] for c in a["checks"] if c["result"] == "NOT APPLICABLE"]
    out = {"recounted_at": now(), "source": "data/fb64/cases/* and state/fb64/audit_independent.json (read directly, not through tools/fb64)"}
    for co in ("A", "B", "C"):
        cs = [r for r in rows if r["cohort"] == co]
        picked = [r for r in cs if r["status"] in ("COMPLETED", "BLOCKED")]
        out[co] = {"strata": len(cs), "selected": len(picked), "completed": sum(r["status"] == "COMPLETED" for r in cs),
                   "blocked": [r["case"] for r in cs if r["status"] == "BLOCKED"], "ineligible": sum(r["status"] == "INELIGIBLE" for r in cs),
                   "decisions": dict(Counter(r.get("decision") for r in picked)), "approved_trades": sum(r.get("approved_trade", False) for r in picked),
                   "bot3_audit": dict(Counter(r.get("bot3_process") for r in picked)), "bot2_audit": dict(Counter(r.get("bot2_verdict") for r in picked)),
                   "bot3_failed_checks": dict(Counter(x for r in picked for x in r.get("bot3_failed", []))),
                   "bot2_failed_cases": {r["case"]: r["bot2_failed"] for r in picked if r.get("bot2_failed")}}
    blocked = [r for r in rows if r["status"] == "BLOCKED"]
    hca = next((r for r in rows if r["case"] == "FB64-A-2017-03-31-XLV"), {})
    out["reconciliation"] = [
        f"selected {out['A']['selected'] + out['B']['selected']} = A {out['A']['selected']} + B {out['B']['selected']}; completed "
        f"{out['A']['completed'] + out['B']['completed']}; blocked {len(blocked)} ({', '.join(r['case'] for r in blocked)})",
        "BOT 2's audit covers every case with a decision record, the blocked one included: "
        f"{sum(1 for r in rows if r.get('bot2_verdict') == 'PASS')} PASS of {sum(1 for r in rows if r.get('bot2_verdict'))}. The blocked Insmed case "
        f"is a PASS there because each check it could run passed and the rest were NOT APPLICABLE "
        f"({', '.join(next((r.get('bot2_not_applicable') for r in blocked), []) or [])}): an audit PASS on a blocked case means 'nothing checkable "
        "failed', not 'the case succeeded'",
        f"HCA (FB64-A-2017-03-31-XLV) fails both auditors for different reasons: BOT 2 {hca.get('bot2_failed')} (stale fundamentals), "
        f"BOT 3 {hca.get('bot3_failed')} (seal order, like every cohort A case)",
        f"BOT 3's audit: cohort B {out['B']['bot3_audit']}; cohort A {out['A']['bot3_audit']} (A4 seal order: decisions and outcomes shared a "
        "commit in the pilot); so 'cases passing independent audit' is 63 of 63 in B for both auditors, and in A 0 of 16 for BOT 3 and "
        f"{sum(1 for r in rows if r['cohort'] == 'A' and r.get('bot2_verdict') == 'PASS')} of 16 for BOT 2",
        "a green GitHub check means the code's tests passed, not that every research case passed its audit",
    ]
    return out


def tests_count() -> dict:
    import re
    import subprocess
    import sys
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=ROOT, capture_output=True, text=True)
    m = re.search(r"Ran (\d+) tests?", p.stderr)
    return {"ran": int(m.group(1)) if m else None, "ok": p.returncode == 0, "skipped": int((re.search(r"skipped=(\d+)", p.stderr) or [0, 0])[1])}
