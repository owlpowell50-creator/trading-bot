"""Shared research interface (the record envelope), atomic writes and a hash-chained append-only journal."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state"
OUT = STATE / "fb46"

VALIDATION = ("VERIFIED FACT", "VALIDATED CALCULATION", "RESEARCH HYPOTHESIS", "UNRESOLVED ISSUE", "IMPLEMENTATION CHANGE",
              "UNVERIFIED")
KINDS = ("research_request", "company_identity", "market_observation", "financial_statement", "news_event",
         "analytical_finding", "forecast", "trading_candidate", "portfolio_risk", "strategy_validation",
         "investment_decision", "trade_journal", "research_lesson", "risk_review", "health_check")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record(kind: str, producer: str, payload: dict, sources: List[str], evidence: List[str], version: str,
           validation: str, limitations: List[str], consumers: List[str], rid: Optional[str] = None) -> dict:
    """The one envelope every FB46 output uses. Unverified conclusions must say so in `validation`."""
    r = {"id": rid or f"{kind[:3].upper()}-{datetime.now(timezone.utc):%Y%m%d%H%M%S}-{uuid.uuid4().hex[:6]}", "kind": kind,
         "producer": producer, "timestamp": now(), "sources": sources, "evidence": evidence, "version": version,
         "validation": validation, "limitations": limitations, "consumers": consumers, "payload": payload}
    errs = check(r)
    if errs:
        raise ValueError("invalid record: " + "; ".join(errs))
    return r


def check(r: dict) -> List[str]:
    errs = []
    for k in ("id", "kind", "producer", "timestamp", "sources", "evidence", "version", "validation", "limitations",
              "consumers", "payload"):
        if k not in r:
            errs.append(f"missing {k}")
    if r.get("kind") not in KINDS:
        errs.append(f"unknown kind {r.get('kind')}")
    if r.get("validation") not in VALIDATION:
        errs.append(f"validation must be one of {VALIDATION}")
    if not r.get("sources"):
        errs.append("no sources: an output must name where its data came from")
    return errs


def write_json(path: Path, data) -> None:
    """Atomic: write a temporary file, then rename over the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str))
    os.replace(tmp, path)


def _h(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True, ensure_ascii=False, default=str)).encode()).hexdigest()


def chain_append(path: Path, body: dict) -> dict:
    """Append to a hash-chained JSONL file. Entries are never rewritten; corrections are new entries."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = chain_read(path)
    prev = rows[-1]["hash"] if rows else "GENESIS"
    entry = {"seq": len(rows) + 1, "recorded_at": now(), "body": body, "prev": prev}
    entry["hash"] = _h(prev, {"seq": entry["seq"], "recorded_at": entry["recorded_at"], "body": body})
    with path.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
    return entry


def chain_read(path: Path) -> List[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def chain_verify(path: Path) -> (bool, str):
    prev = "GENESIS"
    for i, e in enumerate(chain_read(path), 1):
        if e["seq"] != i or e["prev"] != prev:
            return False, f"entry {i}: sequence or link broken"
        if _h(prev, {"seq": e["seq"], "recorded_at": e["recorded_at"], "body": e["body"]}) != e["hash"]:
            return False, f"entry {i}: content changed after it was written"
        prev = e["hash"]
    return True, "intact"
