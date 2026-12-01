"""
ledger.py - the hypothesis ledger: every trading idea ever tested, with its verdict.

Research reads it before proposing or testing anything, so a dead idea is not tested twice.
Each idea gets at most MAX_REWRITES rule changes ("rewrites") after its first test; past that it is
dead whatever the next backtest says - this stops endless tweaking until something fits the past.
File: state/hypotheses.json (committed, read by the vault dashboard).
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "state" / "hypotheses.json"
MAX_REWRITES = 5
STATUSES = ("alive", "testing", "dead")


def _key(text: str) -> str:
    return " ".join(sorted(set(re.findall(r"[a-z0-9]+", text.lower())) - {"the", "a", "of", "and", "on", "with", "x"}))


def load(path: Path = PATH) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return {"max_rewrites": MAX_REWRITES, "entries": []}


def save(d: dict, path: Path = PATH):
    path.write_text(json.dumps(d, indent=1))


def find(d: dict, idea: str):
    k = _key(idea)
    for e in d["entries"]:
        if e.get("key") == k or e["idea"].lower() == idea.lower():
            return e
    return None


def check(idea: str, path: Path = PATH):
    """Before testing: (may_test, entry). A dead idea, or one out of rewrites, may not be re-tested."""
    d = load(path); e = find(d, idea)
    if e is None:
        return True, None
    if e["status"] == "dead" or e.get("rewrites", 0) >= MAX_REWRITES:
        return False, e
    return True, e


def record(idea: str, area: str, status: str, why: str, evidence: str = "", path: Path = PATH, rewrite: bool = False):
    assert status in STATUSES
    d = load(path); e = find(d, idea)
    if e is None:
        e = {"id": f"H-{len(d['entries']) + 1:03d}", "idea": idea, "key": _key(idea), "area": area, "rewrites": 0,
             "created": date.today().isoformat()}
        d["entries"].append(e)
    if rewrite:
        e["rewrites"] = e.get("rewrites", 0) + 1
        if e["rewrites"] > MAX_REWRITES:
            status, why = "dead", f"rewrite budget used ({MAX_REWRITES}) - {why}"
    e.update(status=status, why=why, evidence=evidence or e.get("evidence", ""), updated=date.today().isoformat())
    save(d, path)
    return e
