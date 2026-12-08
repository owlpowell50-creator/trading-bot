"""
registry.py - the FB72 strategy registry: append-only JSONL, each record chained to the previous one by SHA-256.

A record is never edited. A change to a strategy is a NEW specification version; a correction is a new record that
names the one it corrects. verify() recomputes the chain, so an edit anywhere shows up as a broken link.

Record kinds: hypothesis, intake, critique, priority, selection, spec, preregistration, eligibility, dev_result,
eval_result, risk_review, execution_review, audit, decision, failure_analysis, lesson, lineage, challenger, amendment,
cycle, correction.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = Path(os.environ.get("FB72_REGISTRY") or ROOT / "state" / "fb72" / "registry.jsonl")
KINDS = {"hypothesis", "intake", "critique", "priority", "selection", "spec", "preregistration", "eligibility", "dev_result",
         "eval_result", "risk_review", "execution_review", "audit", "decision", "failure_analysis", "lesson", "lineage",
         "challenger", "amendment", "cycle", "correction", "diagnosis", "memory", "protocol", "recovery",
         "postmortem", "escalation", "agent", "elimination", "baseline", "package", "scorecard", "reply",
         "incident", "clarification", "reconciliation", "method", "design", "benchmark"}
GENESIS = "0" * 64


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), default=str)


def load(path: Path = None) -> list:
    p = Path(path or PATH)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def append(kind: str, body: dict, by: str = "claude-3", path: Path = None) -> dict:
    if kind not in KINDS:
        raise ValueError(f"unknown record kind {kind}")
    p = Path(path or PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    recs = load(p)
    prev = recs[-1]["hash"] if recs else GENESIS
    rec = {"seq": len(recs) + 1, "recorded_at": now(), "by": by, "kind": kind, "body": body, "prev": prev}
    rec["hash"] = hashlib.sha256((prev + canon({k: rec[k] for k in ("seq", "recorded_at", "by", "kind", "body")})).encode()).hexdigest()
    with p.open("a") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")
    return rec


def verify(path: Path = None) -> dict:
    prev, bad = GENESIS, []
    recs = load(path)
    for i, r in enumerate(recs):
        h = hashlib.sha256((prev + canon({k: r[k] for k in ("seq", "recorded_at", "by", "kind", "body")})).encode()).hexdigest()
        if r.get("prev") != prev or r.get("hash") != h or r.get("seq") != i + 1:
            bad.append(r.get("seq"))
        prev = r.get("hash")
    return {"records": len(recs), "chain_intact": not bad, "broken_at": bad[:5]}


def of(kind: str, path: Path = None) -> list:
    return [r for r in load(path) if r["kind"] == kind]


def latest(kind: str, key: str, value, path: Path = None):
    """The newest record of a kind whose body[key] == value (the current version; older ones stay)."""
    hit = [r for r in of(kind, path) if r["body"].get(key) == value]
    return hit[-1] if hit else None


def body_hash(body: dict) -> str:
    return hashlib.sha256(canon(body).encode()).hexdigest()
