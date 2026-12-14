"""The firm's message protocol.

Every agent speaks only by appending a message to state/firm/bus.jsonl. Each line carries the hash of the line
before it, so a changed or deleted line is detectable (`python -m firm verify`).

Message: {n, ts, from, to, type, subject, body, ref, prev, hash}

Types and who may send them:
  REPORT    any agent -> its manager: what it found, with numbers
  REQUEST   manager -> agent: do a piece of work
  PROPOSAL  CIO -> OWNER only: a change only the owner can make (strategy, rule, limit, real money)
  VETO      RISK -> anyone: blocks a proposal or flags a breach; only the owner can overrule a veto
  ALERT     any agent -> OWNER: something needs eyes today (guard failure, kill switch, missed run)
  DECISION  OWNER only (recorded by a human-run command, never by an agent)

Chain of command: OWNER > CIO > RISK (independent; reports to the owner too) > RESEARCH, EXECUTION, REVIEW.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .paths import FIRM_STATE

BUS = FIRM_STATE / "bus.jsonl"
AGENTS = ("OWNER", "CIO", "RISK", "RESEARCH", "EXECUTION", "REVIEW", "GUARD", "SKEPTIC", "DATA", "THEMES")  # REVIEW: old messages only
ALLOWED = {
    "REPORT": {"CIO", "RISK", "RESEARCH", "EXECUTION", "REVIEW", "GUARD", "SKEPTIC", "DATA", "THEMES"},
    "REQUEST": {"CIO", "OWNER"},
    "PROPOSAL": {"CIO"},
    "VETO": {"RISK", "GUARD", "SKEPTIC"},
    "ALERT": {"CIO", "RISK", "RESEARCH", "EXECUTION", "REVIEW", "GUARD", "SKEPTIC", "DATA", "THEMES"},
    "DECISION": {"OWNER"},
}


def _h(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def read(path: Path = BUS) -> List[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def send(sender: str, to: str, mtype: str, subject: str, body: dict, ref: Optional[int] = None,
         path: Path = BUS, now: Optional[str] = None) -> dict:
    if sender not in AGENTS or to not in AGENTS:
        raise ValueError(f"unknown agent {sender} -> {to}")
    if sender not in ALLOWED.get(mtype, set()):
        raise PermissionError(f"{sender} may not send {mtype}")
    if mtype == "PROPOSAL" and to != "OWNER":
        raise PermissionError("proposals go to the owner only")
    old = read(path)
    rec = {"n": len(old) + 1, "ts": now or datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "from": sender, "to": to, "type": mtype, "subject": subject, "body": body, "ref": ref,
           "prev": old[-1]["hash"] if old else "0" * 64}
    rec["hash"] = _h(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def verify(path: Path = BUS) -> List[str]:
    problems, prev = [], "0" * 64
    for i, r in enumerate(read(path), 1):
        if r.get("prev") != prev:
            problems.append(f"line {i}: chain broken")
        if _h(r) != r.get("hash"):
            problems.append(f"line {i}: content changed")
        prev = r.get("hash")
    return problems
