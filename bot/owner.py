"""owner.py - who may resume a paused account, decide the approval list or change a locked risk limit: the owner only.

The owner acts through ONE GitHub workflow, Actions -> "Owner decision" (.github/workflows/owner_decision.yml), run by
hand from the GitHub app or website. The code that records an owner's decision (bot/pause.py resume,
bot/approval_list.py decide, bot/risk_lock.py change) first calls `context()`, which refuses unless it is running inside
that workflow, started by hand (workflow_dispatch) from the main branch by the repository's owner. Every owner record
keeps the run's id; `verify_runs()` (run by the Checks workflow on every push and pull request) asks GitHub whether each
recorded run really is that workflow, on main, started by the owner. A record without such a run fails the checks.

What this cannot do (said plainly): agents act with the owner's GitHub credentials, so an agent could start the
workflow itself. CLAUDE.md forbids it, and the workflow's job runs in the GitHub environment "owner": when the owner adds
himself as a required reviewer of that environment (Settings -> Environments -> owner), GitHub waits for his click in
the GitHub app before the job runs at all.
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Callable, Dict, List, Optional

WORKFLOW_FILE = ".github/workflows/owner_decision.yml"
WORKFLOW_NAME = "Owner decision"
ENVIRONMENT = "owner"


class NotOwner(PermissionError):
    """Raised when owner-only code runs anywhere but the owner's own workflow run."""


def context(env: Optional[Dict[str, str]] = None) -> dict:
    """The owner's workflow run, or NotOwner. Every condition must hold; nothing is inferred."""
    e = os.environ if env is None else env
    owner = e.get("GITHUB_REPOSITORY_OWNER", "")
    why = []
    if e.get("GITHUB_ACTIONS") != "true":
        why.append("not running in GitHub Actions")
    if e.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        why.append(f"event is {e.get('GITHUB_EVENT_NAME')!r}, not a run started by hand (workflow_dispatch)")
    ref = e.get("GITHUB_WORKFLOW_REF", "")
    if not ref.endswith(f"/{WORKFLOW_FILE}@refs/heads/main"):
        why.append(f"workflow is {ref or '?'}, not {WORKFLOW_FILE} on main")
    if not owner:
        why.append("repository owner unknown")
    for k in ("GITHUB_ACTOR", "GITHUB_TRIGGERING_ACTOR"):
        if e.get(k) != owner:
            why.append(f"{k} is {e.get(k)!r}, not the repository owner")
    if not e.get("GITHUB_RUN_ID", "").isdigit():
        why.append("no run id")
    if why:
        raise NotOwner("only the owner can do this, from Actions -> Owner decision: " + "; ".join(why))
    return {"run_id": e["GITHUB_RUN_ID"], "run_attempt": e.get("GITHUB_RUN_ATTEMPT", "1"), "actor": e["GITHUB_ACTOR"],
            "triggering_actor": e["GITHUB_TRIGGERING_ACTOR"], "repository": e.get("GITHUB_REPOSITORY", ""),
            "workflow_ref": ref, "sha": e.get("GITHUB_SHA", ""), "workflow": WORKFLOW_NAME}


def _gh(path: str) -> dict:
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[:300])
    return json.loads(p.stdout)


def check_run(run: dict, owner: str, fetch: Callable[[str], dict] = _gh) -> List[str]:
    """Problems with one recorded owner run ([] = GitHub confirms it). `fetch` is injectable for tests."""
    if not run or not str(run.get("run_id", "")).isdigit():
        return ["the record carries no workflow run"]
    try:
        r = fetch(f"repos/{run.get('repository')}/actions/runs/{run['run_id']}")
    except Exception as e:  # noqa: BLE001 - unverifiable counts as a problem
        return [f"run {run['run_id']} could not be read from GitHub: {e}"]
    p = []
    if r.get("path") != WORKFLOW_FILE:
        p.append(f"run {run['run_id']} is {r.get('path')!r}, not {WORKFLOW_FILE}")
    if r.get("event") != "workflow_dispatch":
        p.append(f"run {run['run_id']} was started by {r.get('event')!r}, not by hand")
    if r.get("head_branch") != "main":
        p.append(f"run {run['run_id']} ran on {r.get('head_branch')!r}, not main")
    for k in ("actor", "triggering_actor"):
        if ((r.get(k) or {}).get("login")) != owner:
            p.append(f"run {run['run_id']}: {k} is {(r.get(k) or {}).get('login')!r}, not the owner")
    return p


def verify_runs(records: List[dict], owner: str, fetch: Callable[[str], dict] = _gh) -> dict:
    """Ask GitHub about every owner record's run. {"ok", "checked", "problems"}."""
    probs, seen = [], {}
    for rec in records:
        run = (rec.get("data") or {}).get("run") or {}
        key = run.get("run_id")
        if key not in seen:
            seen[key] = check_run(run, owner, fetch)
        probs += [f"{rec.get('id')}: {x}" for x in seen[key]]
    return {"ok": not probs, "checked": len(records), "problems": probs}
