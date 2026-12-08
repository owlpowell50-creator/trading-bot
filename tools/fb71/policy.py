"""
Safe autonomy (Phase 19): what the research loop may and may not do, which sources it may read, its budgets and its
stopping rules. Every loop step calls guard() or Budget; a forbidden action raises PermissionError and is recorded.

The loop runs only when someone runs it (a command or a workflow run). Nothing here schedules itself: there is no
unattended service, and the Command Center says so.
"""
from __future__ import annotations

import fnmatch
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "fb71-policy-1"
GRANT = "the owner's FB71 specification, Phase 19 (7 Dec 2026): bounded research autonomy, research only"

MAY = ["select approved research questions", "retrieve allowed sources", "investigate anomalies", "generate hypotheses",
       "challenge conclusions", "write research notes", "propose experiments", "identify missing evidence", "suggest improvements"]
MAY_NOT = ["execute real-money trades", "place paper trades", "subscribe to paid services", "change external permissions",
           "modify frozen historical decisions", "alter strategy approval standards after seeing results", "access reserved evaluation data",
           "promote a trading strategy without independent validation", "ignore cost or execution limits",
           "claim an unattended service is running without a verified scheduler"]

# read access: local, already-licensed or public-domain material only (no network inside the loop)
SOURCES = {
    "state/fb71/panel.json.gz": "SEC 10-K fundamentals of the S&P 500 members, first-filed and latest (public domain; derived)",
    "data/fb68/sec/*": "raw SEC companyfacts and filing lists for 44 research companies (public domain)",
    "data/fb64/cases/FB64-A-*/*": "FB64 cohort A sealed records (development cohort)",
    "data/fb64/cases/FB64-B-*/decision/*": "FB64 cohort B decisions (frozen evaluation records: read, never changed, outcomes never used to generate ideas)",
    "data/fb64/cases/FB64-B-*/snapshot/*": "FB64 cohort B point-in-time SEC snapshots",
    "data/fb631/cases/*/snapshot/*": "FB63.1 point-in-time SEC snapshots",
    "state/macro.json": "FRED macro series (public)",
    "state/titan/credit_history.json": "FRED Baa/Aaa spreads, monthly (public)",
    "state/titan/stock_stats.json": "derived return statistics only (Alpaca SIP bars are not stored)",
    "state/titan/valuation.json": "P/E and earnings yield from FB41 fundamentals and the latest close (derived)",
    "state/titan/network.json": "PROJECT TITAN economic network (observed sensitivities, documented links)",
    "state/fb691/*": "BOT 1 contract FD-691 (repaired fundamentals, SPAC identities)",
    "state/fb70/*": "BOT 1 contract FD-70 (FB70 discovery ideas, their evidence and registry)",
    "state/reality/consensus_*": "BOT 1's FB57 consensus interface (derived surprise numbers, source, time stamp, point-in-time flag)",
    "state/fb68/*": "FB68 research state (defects, contradictions, verdicts, lessons)",
    "state/fb71/*": "FB71's own registry, memory and results",
    "git:refs/remotes/origin/claude-3/fb72": "BOT 3's FB72 evidence packages, read as git objects of the fetched branch (read only; the review BOT 3 asked for in M-0102 and M-0115)",
    "state/hypotheses.json": "the owner's hypothesis ledger (read only)",
    "Research/*": "research notes", "Wiki/*": "evergreen lessons", "Company/*": "command centers and learning notes",
}
FORBIDDEN_SOURCES = {
    "data/fb64/cases/FB64-C-*": "cohort C: reserved evaluation data, never read",
    "data/fb64/cases/FB64-B-*/outcome/*": "cohort B outcomes: the frozen evaluation; never used to generate or tune ideas",
    "state/fb64/registry.jsonl": "frozen FB64 registry: read by the FB64 tools only",
}
WRITE = ["state/fb71/*", "Research/Cognition/*", "Company/00 - Financial Brain 71.0 Autonomous Research Command Center.md",
         "Company/_registry/expansion_checkpoint_71.json"]

BUDGETS = {"max_investigations_per_run": 12, "max_steps_per_investigation": 14, "max_hypotheses_created_per_run": 16,
           "max_queue_items": 40, "max_redteam_rounds": 1, "max_debate_rounds": 1, "max_runtime_seconds_per_run": 900,
           "network_calls": 0, "model_calls": 0, "paid_services": 0, "orders": 0}

STOPPING_RULES = [
    "an investigation stops after its step budget, or earlier when its question is answered",
    "it stops at EVIDENCE INCOMPLETE when the evidence it needs is not in an allowed source, and files a data request instead of guessing",
    "it stops when the next step would need a forbidden action or source",
    "a debate and a red team run one round each; objections still open after the response leave the hypothesis CHALLENGED",
    "a run stops when the queue has no approved item, or at the investigation or time budget",
    "a hypothesis is never marked VALIDATED FOR A SPECIFIC CONTEXT without a BOT 3 validation record",
]


def allowed_read(path: str) -> bool:
    p = str(Path(path)).replace(str(ROOT) + "/", "")
    if any(fnmatch.fnmatch(p, f) for f in FORBIDDEN_SOURCES):
        return False
    return any(fnmatch.fnmatch(p, f) for f in SOURCES)


def guard(action: str, path: str = None):
    """Raise PermissionError for anything outside the grant."""
    a = action.lower()
    if any(x in a for x in ("order", "trade", "subscribe", "permission", "promote", "approve strategy")):
        raise PermissionError(f"not allowed: {action}")
    if path and action.startswith("read") and not allowed_read(path):
        raise PermissionError(f"source not allowed: {path}")
    if path and action.startswith("write") and not any(fnmatch.fnmatch(str(Path(path)).replace(str(ROOT) + "/", ""), w) for w in WRITE):
        raise PermissionError(f"write not allowed: {path}")
    return True


class Budget:
    def __init__(self, **over):
        self.limits = {**BUDGETS, **over}
        self.used = {"investigations": 0, "hypotheses": 0, "steps": 0}
        self.t0 = time.time()
        self.stopped = None

    def take(self, kind: str, n: int = 1) -> bool:
        lim = {"investigations": "max_investigations_per_run", "hypotheses": "max_hypotheses_created_per_run"}.get(kind)
        if time.time() - self.t0 > self.limits["max_runtime_seconds_per_run"]:
            self.stopped = "time budget"
            return False
        if lim and self.used[kind] + n > self.limits[lim]:
            self.stopped = f"{kind} budget ({self.limits[lim]})"
            return False
        self.used[kind] = self.used.get(kind, 0) + n
        return True


def describe() -> dict:
    return {"version": VERSION, "grant": GRANT, "may": MAY, "may_not": MAY_NOT, "sources": SOURCES, "forbidden_sources": FORBIDDEN_SOURCES,
            "write": WRITE, "budgets": BUDGETS, "stopping_rules": STOPPING_RULES,
            "scheduler": "none: the loop runs only when started by a command or a manually triggered workflow; no unattended service is claimed"}
