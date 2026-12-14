"""The desk's ticket queue: one writer per file, hash-chained, append-only.

Each role writes ONLY its own outbox, state/desk/outbox/<role>.jsonl. Nobody writes a shared queue file: the queue
is the merge of the six outboxes, folded in time order. So two roles can never overwrite each other, and a changed or
deleted line breaks its outbox's chain (`python -m tools.tradedesk verify`).

Event: {seq, clock, at, role, actor, kind, ticket, type, to, subject, body, ref, prev, hash}

  OPEN    open a ticket to the next role; the route must be in roles.ROUTES (e.g. researcher -> quant: IDEA)
  TAKE    the assignee starts work on it
  DONE    the assignee closes it with a verdict (pass | fail | rejected | info) and its output
  RETURN  the assignee sends it back to the opener with the reason (ticket closed; the opener may open a new one)
  VETO    the risk manager blocks any open ticket; only the owner can overrule it (outside the queue)
  REPORT  a role's run output, no ticket (the dashboard's "last output")

Gates the queue enforces (post() refuses, verify() flags):
  * a route not in ROUTES; an event on someone else's ticket; any event on a closed ticket
  * AUDIT needs a RISK_REVIEW the risk manager passed; APPROVAL needs an AUDIT the auditor passed AND a Quant event by
    claude-3 on the chain (owner's standing rule: no strategy merges without Claude 3 and the Auditor)
  * an auditor verdict by an actor who already worked anywhere on the ticket's chain (a Claude session cannot audit
    its own work); "workflow" may audit only as a deterministic recompute
  * every auditor verdict states its independence (roles.INDEPENDENCE); only different-model or human is independent
  * text that looks like a key, token or email address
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

from . import roles as R

KINDS = ("OPEN", "TAKE", "DONE", "RETURN", "VETO", "REPORT")
VERDICTS = ("pass", "fail", "rejected", "info")
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bAK[A-Z0-9]{16,}\b|"
                    r"\bPK[A-Z0-9]{16,}\b|sk-[A-Za-z0-9]{20,}|[\w.+-]+@[\w-]+\.[A-Za-z]{2,})")


class Refused(Exception):
    """The queue refused an event (wrong route, wrong role, closed ticket, a gate not met)."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _h(ev: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in ev.items() if k != "hash"}, sort_keys=True).encode()).hexdigest()


def read(role: str, base: Path = R.OUTBOX) -> List[dict]:
    p = R.outbox(role, base)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def events(base: Path = R.OUTBOX) -> List[dict]:
    """All six outboxes merged in causal order. Each event carries `clock`: one more than the highest clock in the
    whole queue when it was written (under the queue lock), so a reply always sorts after what it answers, even in
    the same second. Ties (two checkouts writing in parallel) fall back to time, role order, then seq."""
    allev = [e for r in R.ORDER for e in read(r, base)]
    return sorted(allev, key=lambda e: (e.get("clock", 0), e["at"], R.ORDER.index(e["role"]) if e["role"] in R.ORDER else 9,
                                        e["seq"]))


# ------------------------------------------------------------------ the fold

def _empty() -> dict:
    return {"tickets": {}, "reports": {}, "last": {}}


def chain(state: dict, tid: Optional[str]) -> List[dict]:
    """The ticket and every ticket it refers back to (ref), newest first."""
    out, seen = [], set()
    while tid and tid in state["tickets"] and tid not in seen:
        seen.add(tid)
        t = state["tickets"][tid]
        out.append(t)
        tid = t.get("ref")
    return out


def _check(state: dict, ev: dict) -> None:
    role, kind = ev["role"], ev["kind"]
    if role not in R.ROLES:
        raise Refused(f"unknown role {role!r}")
    if kind not in KINDS:
        raise Refused(f"unknown kind {kind!r}")
    if not ev.get("actor"):
        raise Refused("every event names its actor (workflow, claude-1, ...)")
    blob = json.dumps({k: ev.get(k) for k in ("subject", "body", "actor")})
    if SECRET.search(blob):
        raise Refused("refused: the text looks like a key, token or email address")
    T = state["tickets"]
    if kind == "REPORT":
        return
    if kind == "OPEN":
        rt = R.ROUTES.get(ev.get("type"))
        if not rt:
            raise Refused(f"unknown ticket type {ev.get('type')!r}")
        if role not in rt["from"]:
            raise Refused(f"{role} may not open {ev['type']} (opened by {', '.join(rt['from'])})")
        if ev.get("to") != rt["to"]:
            raise Refused(f"{ev['type']} goes to {rt['to']}, not {ev.get('to')}")
        if ev["ticket"] in T:
            raise Refused(f"ticket {ev['ticket']} already exists")
        ref = ev.get("ref")
        if ref and ref not in T:
            raise Refused(f"ref {ref} is not a ticket")
        need = {"RISK_REVIEW": ("IDEA", "quant"), "AUDIT": ("RISK_REVIEW", "risk"), "APPROVAL": ("AUDIT", "auditor")}
        if ev["type"] in need:
            typ, closer = need[ev["type"]]
            r = T.get(ref) if ref else None
            if not r or r["type"] != typ or r["status"] != "done" or r.get("verdict") != "pass" or r.get("closed_by") != closer:
                raise Refused(f"{ev['type']} needs a {typ} ticket that {closer} closed with verdict pass (ref)")
        if ev["type"] == "APPROVAL":
            ch = chain(state, ref)
            if not any(x["role"] == "quant" and x["actor"] == "claude-3" for t in ch for x in t["events"]):
                raise Refused("APPROVAL needs Claude 3's sign-off: a Quant event by claude-3 on the ticket's chain")
        return
    tid = ev.get("ticket")
    t = T.get(tid)
    if not t:
        raise Refused(f"no ticket {tid}")
    if t["status"] not in ("open", "taken"):
        raise Refused(f"ticket {tid} is closed ({t['status']})")
    if kind == "VETO":
        if role != "risk":
            raise Refused("only the risk manager vetoes")
        if not (ev.get("body") or {}).get("reason"):
            raise Refused("a veto states its reason")
        return
    if t["to"] != role:
        raise Refused(f"ticket {tid} is assigned to {t['to']}, not {role}")
    if kind == "DONE":
        v = (ev.get("body") or {}).get("verdict")
        if v not in VERDICTS:
            raise Refused(f"DONE needs a verdict in {VERDICTS}")
        if role == "auditor":
            ind = (ev.get("body") or {}).get("independence")
            if ind not in R.INDEPENDENCE:
                raise Refused(f"an auditor verdict states its independence: one of {sorted(R.INDEPENDENCE)}")
            earlier = {x["actor"] for c in chain(state, tid) for x in c["events"] if x["role"] != "auditor"}
            if ev["actor"] == "workflow":
                if ind != "recompute":
                    raise Refused("the workflow audits only as a deterministic recompute")
            elif ev["actor"] in earlier:
                raise Refused(f"{ev['actor']} worked on this chain and cannot audit it")
            if ev["actor"] != "workflow" and ind == "recompute":
                raise Refused("a session's review is same-model, different-model or human, not a recompute")
    if kind == "RETURN" and not (ev.get("body") or {}).get("reason"):
        raise Refused("a return states its reason")


def _apply(state: dict, ev: dict) -> None:
    kind = ev["kind"]
    if kind == "REPORT":
        state["reports"][ev["role"]] = ev
        state["last"][ev["role"]] = ev
        return
    if kind == "OPEN":
        state["tickets"][ev["ticket"]] = {
            "id": ev["ticket"], "type": ev["type"], "from": ev["role"], "to": ev["to"], "subject": ev["subject"],
            "body": ev.get("body") or {}, "ref": ev.get("ref"), "opened_at": ev["at"], "status": "open",
            "events": [ev], "verdict": None, "closed_by": None, "closed_at": None, "taken_by": None}
        state["last"][ev["role"]] = ev
        return
    t = state["tickets"][ev["ticket"]]
    t["events"].append(ev)
    if kind == "TAKE":
        t["status"], t["taken_by"] = "taken", ev["actor"]
    elif kind in ("DONE", "RETURN", "VETO"):
        t["status"] = {"DONE": "done", "RETURN": "returned", "VETO": "vetoed"}[kind]
        t["verdict"] = (ev.get("body") or {}).get("verdict") if kind == "DONE" else kind.lower()
        t["closed_by"], t["closed_at"] = ev["role"], ev["at"]
        t["result"] = ev.get("body") or {}
    state["last"][ev["role"]] = ev


def fold(evs: List[dict]) -> dict:
    s = _empty()
    for e in evs:
        _apply(s, e)
    return s


def state(base: Path = R.OUTBOX) -> dict:
    return fold(events(base))


# ------------------------------------------------------------------ writing

@contextmanager
def _locked(base: Path):
    base.mkdir(parents=True, exist_ok=True)
    with open(base / ".lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def post(role: str, kind: str, *, actor: str = "workflow", ticket: Optional[str] = None, type: Optional[str] = None,
         subject: str = "", body: Optional[dict] = None, ref: Optional[str] = None, base: Path = R.OUTBOX,
         at: Optional[str] = None) -> dict:
    """Append one event to ROLE's own outbox (the only file this call can write). Raises Refused."""
    with _locked(base):
        own = read(role, base)
        allev = events(base)
        st = fold(allev)
        ev = {"seq": len(own) + 1, "clock": max((e.get("clock", 0) for e in allev), default=0) + 1, "at": at or _now(), "role": role, "actor": actor, "kind": kind,
              "ticket": ticket, "type": type, "to": None, "subject": subject, "body": body or {}, "ref": ref,
              "prev": own[-1]["hash"] if own else "0" * 64}
        if kind == "OPEN":
            n = sum(1 for e in own if e["kind"] == "OPEN") + 1
            ev["ticket"] = f"{R.ROLES[role]['prefix']}-{n:04d}" if role in R.ROLES else None
            ev["to"] = (R.ROUTES.get(type) or {}).get("to")
        _check(st, ev)
        ev["hash"] = _h(ev)
        p = R.outbox(role, base)
        with p.open("a") as f:
            f.write(json.dumps(ev, sort_keys=True) + "\n")
        return ev


def verify(base: Path = R.OUTBOX) -> List[str]:
    """Each outbox's chain is intact, holds only its own role's events (one writer per file), and every event was
    legal when it was written (the whole queue is replayed through the gates)."""
    problems: List[str] = []
    if base.exists():
        for f in sorted(base.glob("*.jsonl")):
            if f.stem not in R.ROLES:
                problems.append(f"{f.name}: not a role's outbox")
    for r in R.ORDER:
        prev = "0" * 64
        for i, e in enumerate(read(r, base), 1):
            if e.get("role") != r:
                problems.append(f"{r}.jsonl line {i}: written as {e.get('role')} (one writer per file)")
            if e.get("prev") != prev:
                problems.append(f"{r}.jsonl line {i}: chain broken")
            if _h(e) != e.get("hash"):
                problems.append(f"{r}.jsonl line {i}: content changed")
            if e.get("seq") != i:
                problems.append(f"{r}.jsonl line {i}: sequence number {e.get('seq')}")
            prev = e.get("hash")
    s = _empty()
    for e in events(base):
        try:
            _check(s, e)
        except Refused as x:
            problems.append(f"{e['role']} #{e['seq']} ({e['kind']} {e.get('ticket') or ''}): {x}")
            continue
        _apply(s, e)
    return problems


def open_tickets(st: dict) -> List[dict]:
    return [t for t in st["tickets"].values() if t["status"] in ("open", "taken")]


def assigned(st: dict, role: str, status=("open", "taken")) -> List[dict]:
    return [t for t in st["tickets"].values() if t["to"] == role and t["status"] in status]
