"""Append-only, hash-chained ticket ledger: state/backlog/tickets.jsonl.

One writer: the backlog bookkeeping thread (actor "backlog-thread"). A changed or deleted line breaks the chain.
Corrections are AMEND events, never edits.

Event: {seq, at, actor, kind, ticket, data, prev, hash}
  FILE    the ticket enters the queue (must be filed in the owner's order)
  START   work began; starting before the previous ticket reported needs `out_of_order` (the honest reason)
  REPORT  finished and tested: pr, built, tests, decisions (list), evidence {passed: bool, detail}, open
  STATE   a later state: MERGED | CLOSED | NOTE, with `note`
  AMEND   a correction to an earlier event (`of` = its seq, `note`)
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from .tickets import IDS, TITLE

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "state" / "backlog" / "tickets.jsonl"
ACTOR = "backlog-thread"
KINDS = ("FILE", "START", "REPORT", "STATE", "AMEND")
STATES = ("MERGED", "CLOSED", "NOTE")
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bAK[A-Z0-9]{16,}\b|"
                    r"\bPK[A-Z0-9]{16,}\b|sk-[A-Za-z0-9]{20,}|[\w.+-]+@[\w-]+\.[A-Za-z]{2,})")
GENESIS = "0" * 64


class Refused(Exception):
    """The ledger refused an event."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _h(ev: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in ev.items() if k != "hash"}, sort_keys=True).encode()).hexdigest()


def read(path: Path = LEDGER) -> List[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def fold(evs: List[dict]) -> Dict[str, dict]:
    """Ticket id -> current view. Raises Refused on the first event that breaks a rule."""
    t: Dict[str, dict] = {}
    for ev in evs:
        _check(t, ev)
        _apply(t, ev)
    return t


def _check(t: Dict[str, dict], ev: dict) -> None:
    kind, tid, d = ev["kind"], ev.get("ticket"), ev.get("data") or {}
    if kind not in KINDS:
        raise Refused(f"unknown kind {kind}")
    if SECRET.search(json.dumps(ev)):
        raise Refused("text that looks like a key, token or email address")
    if kind == "AMEND":
        if not d.get("note") or not isinstance(d.get("of"), int):
            raise Refused("AMEND needs `of` (a seq) and `note`")
        return
    if tid not in IDS:
        raise Refused(f"unknown ticket {tid}")
    i = IDS.index(tid)
    if kind == "FILE":
        if tid in t:
            raise Refused(f"{tid} already filed")
        if i > 0 and IDS[i - 1] not in t:
            raise Refused(f"{tid} filed before {IDS[i - 1]}: tickets enter the queue in the owner's order")
        if d.get("title") != TITLE[tid]:
            raise Refused(f"{tid} title must be the owner's: {TITLE[tid]!r}")
        return
    if tid not in t:
        raise Refused(f"{tid} not filed")
    cur = t[tid]
    if kind == "START":
        if cur["status"] != "QUEUED":
            raise Refused(f"{tid} already started")
        if i > 0 and t.get(IDS[i - 1], {}).get("status") not in ("REPORTED", "MERGED", "CLOSED") and not d.get("out_of_order"):
            raise Refused(f"{tid} starts before {IDS[i - 1]} reported: state the reason in `out_of_order`")
    elif kind == "REPORT":
        if cur["status"] != "RUNNING":
            raise Refused(f"{tid} is {cur['status']}, not RUNNING")
        miss = [k for k in ("built", "tests", "decisions", "evidence") if not d.get(k) and d.get(k) != []]
        if miss:
            raise Refused(f"REPORT needs {miss}")
        if not isinstance(d["decisions"], list) or not isinstance(d["evidence"].get("passed"), bool):
            raise Refused("decisions must be a list; evidence.passed must be true or false")
    elif kind == "STATE":
        if d.get("state") not in STATES or not d.get("note"):
            raise Refused(f"STATE needs state in {STATES} and a note")
        if d["state"] == "MERGED" and cur["status"] != "REPORTED":
            raise Refused(f"{tid} can only be MERGED after its REPORT")


def _apply(t: Dict[str, dict], ev: dict) -> None:
    kind, tid, d = ev["kind"], ev.get("ticket"), ev.get("data") or {}
    if kind == "AMEND":
        if tid in t:
            t[tid]["amendments"].append({"of": d["of"], "note": d["note"], "at": ev["at"]})
        return
    if kind == "FILE":
        t[tid] = {"id": tid, "title": d["title"], "order": IDS.index(tid) + 1, "status": "QUEUED", "filed": ev["at"],
                  "scope": d.get("scope", ""), "started": None, "out_of_order": None, "report": None,
                  "reported": None, "notes": [], "amendments": []}
    elif kind == "START":
        t[tid].update(status="RUNNING", started=d["started"] if "started" in d else ev["at"], out_of_order=d.get("out_of_order"))
    elif kind == "REPORT":
        t[tid].update(status="REPORTED", report=d, reported=d.get("finished") or ev["at"])
    elif kind == "STATE":
        if d["state"] != "NOTE":
            t[tid]["status"] = d["state"]
        t[tid]["notes"].append({"at": ev["at"], "state": d["state"], "note": d["note"]})


def verify(path: Path = LEDGER) -> List[str]:
    """Problems found (empty = intact): chain, sequence, one writer, every rule replayed."""
    evs, out, prev = read(path), [], GENESIS
    for n, ev in enumerate(evs, 1):
        if ev.get("seq") != n:
            out.append(f"line {n}: seq {ev.get('seq')} out of sequence")
        if ev.get("prev") != prev:
            out.append(f"line {n}: chain broken (prev does not match)")
        if ev.get("hash") != _h(ev):
            out.append(f"line {n}: hash does not match its content (edited?)")
        if ev.get("actor") != ACTOR:
            out.append(f"line {n}: written by {ev.get('actor')!r}, not the ledger's one writer")
        prev = ev.get("hash")
    try:
        fold(evs)
    except Refused as e:
        out.append(f"rule broken on replay: {e}")
    return out


@contextmanager
def _lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix(".lock"), "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def post(kind: str, ticket: Optional[str], data: dict, path: Path = LEDGER, at: Optional[str] = None) -> dict:
    with _lock(path):
        evs = read(path)
        probs = verify(path)
        if probs:
            raise Refused("ledger not intact: " + "; ".join(probs[:3]))
        ev = {"seq": len(evs) + 1, "at": at or _now(), "actor": ACTOR, "kind": kind, "ticket": ticket,
              "data": data, "prev": evs[-1]["hash"] if evs else GENESIS}
        t = fold(evs)
        _check(t, ev)
        ev["hash"] = _h(ev)
        with open(path, "a") as fh:
            fh.write(json.dumps(ev, sort_keys=True) + "\n")
        return ev


def tickets(path: Path = LEDGER) -> List[dict]:
    t = fold(read(path))
    return [t[i] for i in IDS if i in t]
