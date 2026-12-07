"""
cycle.py - the bounded research cycle. FB72 runs ONE cycle at a time, started and finished by a person's request in a
chat session; there is no persistent service, no schedule and no automatic restart. The budget and stop conditions
below are recorded in the registry when a cycle starts; status() reports how much of it was used.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import registry as RG

ROOT = Path(__file__).resolve().parents[2]
BUDGET = {
    "max_hypotheses": 20,
    "max_selected_for_development": 5,
    "max_signal_definitions_per_strategy": 4,       # base + two preregistered variants + one control arm
    "github_stages": ["eligibility", "develop", "evaluate"],
    "evaluation_opens_per_strategy": 1,
    "paid_services": 0,
    "orders": 0,
}
STOP = [
    "every selected strategy has a recorded development decision, and every preregistered evaluation has run once",
    "the budget above is used",
    "a guard refuses a stage (lab changed after a freeze, missing registry record, data after the cutoff): stop and record why",
    "the owner says stop",
]
STATE = "BOUNDED CYCLE: runs only while a chat session works on it; NOT a continuously running service"


def status() -> dict:
    recs = RG.load()
    kinds = {}
    for r in recs:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    files = {n: (ROOT / "data" / "fb72" / n).exists() for n in ("eligibility.json", "selection.json", "dev/results.json",
                                                                  "eval_prereg.json", "eval/results.json")}
    started = [r for r in recs if r["kind"] == "cycle" and r["body"].get("event") == "start"]
    ended = [r for r in recs if r["kind"] == "cycle" and r["body"].get("event") == "end"]
    sel = ROOT / "data" / "fb72" / "selection.json"
    n_sel = len(json.loads(sel.read_text()).get("development", [])) if sel.exists() else 0
    return {"state": STATE, "started": started[-1]["recorded_at"] if started else None, "ended": ended[-1]["recorded_at"] if ended else None,
            "records": len(recs), "by_kind": kinds, "stage_files": files, "hypotheses": kinds.get("hypothesis", 0),
            "selected": n_sel, "budget": BUDGET, "stop_conditions": STOP}
