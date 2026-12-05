"""
release.py - Financial Brain 54.0: release control.

A release is a RECORD and a decision (PROMOTE or BLOCKED), never a deployment: merging to main stays with claude-1 or the
owner, and a strategy is only ever activated by the owner through `python -m bot.strategy_config set` (the command is
printed, never run). Each release manifest holds: version, commit, base (the rollback point), the files changed since
the base, the components they belong to, dependencies, test evidence run now, the ten requirements per component,
integration ownership, compatibility checks (the playbook checks and an import of every module), and the approval.
Any failing requirement BLOCKS promotion. Manifests go to state/titan/releases.jsonl (hash-chained, never rewritten).
"""
from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

from . import inventory as INV
from .common import ROOT, STATE, chain_append, git, now

LOG = STATE / "releases.jsonl"


def changed_files(base: str, head: str = "HEAD") -> list:
    out = git("diff", "--name-only", f"{base}...{head}")
    return [x for x in out.splitlines() if x]


def components_for(files, comps=None):
    comps = comps or (INV.C + INV.titan_components())
    hit = {}
    for f in files:
        for c in comps:
            if any(f == p or f.startswith(p.rstrip("/") + "/") for p in c["code"] + c.get("tests", []) + c.get("outputs", [])):
                hit.setdefault(c["id"], c)
    return list(hit.values())


def compatibility(modules) -> dict:
    bad = []
    for m in modules:
        try:
            importlib.import_module(m)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{m}: {type(e).__name__}: {e}")
    r = subprocess.run([sys.executable, "tools/check_done.py", "all"], cwd=ROOT, capture_output=True, text=True, timeout=1500)
    tail = (r.stdout + r.stderr).strip().splitlines()[-1:] if (r.stdout + r.stderr).strip() else [""]
    return {"imports_failed": bad, "check_done": {"returncode": r.returncode, "summary": tail[0][:160]}, "ok": not bad and r.returncode == 0}


def extra_tests(paths) -> dict:
    """Integration tests named for this release (e.g. a new end-to-end check); run like any other test module."""
    out = {}
    for p in paths:
        p = Path(p)
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(p.parent), "-p", p.name, "-t", str(p.parent)],
                           cwd=ROOT, capture_output=True, text=True, timeout=900)
        txt = (r.stdout + r.stderr).strip()
        out[str(p)] = {"ok": r.returncode == 0, "detail": txt.splitlines()[-1][:120] if txt else ""}
    return out


def gate(name, version, comp_ids=None, base="origin/main", extra=None, approval=None, trading=False, run_compat=True, record=True,
         log_path=None, security=None, perf=None) -> dict:
    head = git("rev-parse", "--short", "HEAD")
    base_sha = git("rev-parse", "--short", base) or base
    files = changed_files(base)
    comps = [c for c in INV.C + INV.titan_components() if c["id"] in (comp_ids or [])] or components_for(files)
    jobs, health = INV._jobs(), INV._health()
    per = []
    for c in comps:
        ev = INV.evidence(c, jobs, health, security, perf)
        ev["risk_review"] = None
        req = INV.requirements(c, ev)
        if trading:
            req.append({"n": 11, "requirement": "independent risk review (trading change)", "result": "FAIL", "detail": "no independent risk review recorded for this release"})
        per.append({"id": c["id"], "owner": c["owner"], "requirements": req})
    xt = extra_tests(extra or [])
    compat = compatibility(["tools.titan.inventory", "tools.titan.security", "bot.technical.agent", "bot.opportunity.agent", "tools.fb46.cro"]) if run_compat else {"ok": None, "skipped": True}
    reasons = [f"{p['id']}: {r['requirement']} ({r['detail'][:80]})" for p in per for r in p["requirements"] if r["result"] == "FAIL"]
    reasons += [f"integration test {k} failed: {v['detail']}" for k, v in xt.items() if not v["ok"]]
    if compat.get("ok") is False:
        reasons.append(f"compatibility: {compat.get('imports_failed') or compat['check_done']['summary']}")
    if trading and not approval:
        reasons.append("trading-related change without the owner's written approval")
    m = {"release": name, "version": version, "created": now(), "commit": head, "base": base_sha, "rollback_point": base_sha,
         "rollback": f"git revert --no-edit {base_sha}..{head} (or redeploy {base_sha}); append-only journals are never rewritten",
         "changed_files": files, "components": [p["id"] for p in per], "owners": sorted({p["owner"] for p in per}),
         "dependencies": sorted({d for c in comps for d in c.get("deps", [])}), "requirements": per, "extra_tests": xt, "compatibility": compat,
         "approval": approval, "trading_related": trading, "decision": "PROMOTE" if not reasons else "BLOCKED", "blocked_by": reasons,
         "activation": "none: promotion records readiness; merging is claude-1's or the owner's, strategy activation only via "
                       "`python -m bot.strategy_config set` with the owner's written approval"}
    if record:
        chain_append(log_path or LOG, m)
    return m


def demo_failing_test(tmpdir: Path) -> Path:
    """Demonstration H fixture: an integration test that fails on purpose (an expected stance that the analyst does not give)."""
    p = Path(tmpdir) / "test_titan_release_demo.py"
    p.write_text('''import unittest
from datetime import datetime, timezone
from bot.technical import agent as AG, synthetic as TS


class DeliberatelyFailing(unittest.TestCase):
    def test_downtrend_is_called_supportive(self):          # wrong on purpose: a held downtrend is NEGATIVE
        s = AG.stance("DOWN", TS.downtrend(n=380), datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc))
        self.assertEqual(s["stance"], "SUPPORTIVE")


if __name__ == "__main__":
    unittest.main()
''')
    return p
