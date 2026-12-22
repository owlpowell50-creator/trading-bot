"""approvals.py - the owner's approval list, seen from the go-live check.

The approval list is built by the risk-lock thread (bot/approval_list.py, log state/risklock/approvals.jsonl, note
"Risk Lock/Approval List.md"). This module is the small interface the go-live check uses; it never writes that
list's files itself, only calls its functions:

  propose_item(kind, title, detail, evidence, by) -> {"id": "SA-00n", "status": "pending"}
  decision(id) -> {"status": "pending" | "approved" | "rejected" | "refused", ...}
  is_approved(bot, strategy) -> dict | None              (strategies; read if the list offers it)

Until that module is on main, every threshold reads "proposed, approval list not available yet" and NO strategy
counts as approved, so the quarter clock cannot start by accident. Our own file (state/golive/proposals.json) maps
each threshold to its approval-list id and the fingerprint of the value the owner was shown: a threshold whose value
changed after approval needs approving again.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import core as C


def _list():
    try:
        from bot import approval_list as AL   # noqa: WPS433 - optional until the risk-lock PR is merged
        return AL
    except Exception:  # noqa: BLE001
        return None


def available() -> bool:
    return _list() is not None


def proposals() -> dict:
    return C.j(C.PROPOSALS, {}) or {}


def _detail(t: dict) -> str:
    return f"{json.dumps(t['value'], sort_keys=True)} ({t['unit']}). Why: {t['why']} Fingerprint {C.fingerprint(t)}."


def propose(by: str = "go-live readiness (Claude)") -> list:
    """Put every threshold that is not yet on the list (or whose value changed) on the owner's approval list."""
    AL = _list()
    out, cur = [], proposals()
    for t in C.THRESHOLDS:
        fp = C.fingerprint(t)
        have = cur.get(t["id"])
        if have and have.get("fingerprint") == fp:
            out.append({"id": t["id"], "approval_id": have.get("approval_id"), "action": "already proposed"})
            continue
        if AL is None:
            out.append({"id": t["id"], "approval_id": None, "action": "waiting: the approval list (bot/approval_list.py) is not on main yet"})
            continue
        r = AL.propose_item("golive-threshold", f"{t['id']} {t['title']}", _detail(t),
                            ["tools/golive/core.py", "Go-Live/00 - Go-Live Check.md"], by)
        cur[t["id"]] = {"approval_id": r.get("id"), "fingerprint": fp, "title": t["title"],
                        "proposed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        out.append({"id": t["id"], "approval_id": r.get("id"), "action": "proposed"})
    if AL is not None:
        C.G.mkdir(parents=True, exist_ok=True)
        C.PROPOSALS.write_text(json.dumps(cur, indent=1, sort_keys=True) + "\n")
    return out


def threshold_status(t: dict, props: dict | None = None, AL=None) -> dict:
    """{'state': approved | pending | rejected | changed | not proposed | list unavailable, 'approval_id', 'text'}"""
    props = proposals() if props is None else props
    AL = _list() if AL is None else AL
    p = props.get(t["id"])
    if not p:
        st = "list unavailable" if AL is None else "not proposed"
        return {"state": st, "approval_id": None, "text": "proposed here; not yet on the owner's approval list" if AL is None
                else "not yet put on the approval list"}
    if p.get("fingerprint") != C.fingerprint(t):
        return {"state": "changed", "approval_id": p.get("approval_id"), "text": "value changed since it was proposed: needs approving again"}
    if AL is None:
        return {"state": "list unavailable", "approval_id": p.get("approval_id"), "text": "approval list not readable"}
    try:
        d = AL.decision(p["approval_id"]) or {}
    except Exception as e:  # noqa: BLE001
        return {"state": "pending", "approval_id": p.get("approval_id"), "text": f"decision unreadable: {e}"}
    s = d.get("status", "pending")
    return {"state": s, "approval_id": p.get("approval_id"),
            "text": {"approved": "approved by the owner", "rejected": "rejected by the owner", "refused": "refused by the list"}
            .get(s, "waiting for the owner's decision")}


# The eight pass marks the owner was asked about in one question on 22 Dec 2026: list item -> the value he was shown.
# The one-run approval in the Owner decision workflow covers exactly these. A mark whose value changes, or is filed
# again under a new number, is not covered and needs its own approval.
PASS_MARKS = {"SA-0001": "ba189d3b6f916e43", "SA-0002": "b63383a26c6dc116", "SA-0003": "a6633577e8ab1cb9", "SA-0004": "b6ca51ef688da226",
              "SA-0005": "8f2677175827d78f", "SA-0006": "cf0a1627345e8f9c", "SA-0007": "ae8ebead3b23e166", "SA-0008": "3e0f8a9eb9e53447"}


def pass_marks_left(props: dict | None = None, AL=None) -> list:
    """The pass marks still waiting, [] when all eight are approved. Raises when any of them is not what the owner was
    shown, so that a run approves all of them or none. Reads only; the decision is recorded by the owner's own run."""
    props = proposals() if props is None else props
    now = {(props.get(t["id"]) or {}).get("approval_id"): C.fingerprint(t) for t in C.THRESHOLDS}
    if now != PASS_MARKS:
        raise ValueError("the pass marks are not the eight the owner was asked about (22 Dec 2026): nothing is approved")
    st = {s["approval_id"]: s["state"] for s in (threshold_status(t, props, AL) for t in C.THRESHOLDS)}
    odd = {k: v for k, v in st.items() if v not in ("pending", "approved")}
    if odd:
        raise ValueError(f"not waiting for a decision: {odd}: nothing is approved")
    return [k for k in sorted(st) if st[k] == "pending"]


def strategy_approved(bot: str, version: str, AL=None) -> dict:
    """{'approved': bool, 'why': str, 'at': date|None}. Strict: only the owner's approval list can say yes."""
    AL = _list() if AL is None else AL
    if AL is None:
        return {"approved": False, "at": None,
                "why": "the owner's approval list is not on main yet, so no strategy counts as approved"}
    fn = getattr(AL, "is_approved", None)
    if fn is None:
        return {"approved": False, "at": None, "why": "the approval list cannot answer for strategies yet (no is_approved)"}
    try:
        r = fn(bot, version)
    except Exception as e:  # noqa: BLE001
        return {"approved": False, "at": None, "why": f"approval list error: {e}"}
    if r and r.get("status", "approved") != "approved":
        # e.g. "grandfathered": core@v1 runs on paper under the owner's 9 Dec 2026 grant from before the list existed,
        # without passing the evidence pipeline (validated: false). That is paper trading, not an approved strategy.
        return {"approved": False, "at": None,
                "why": f"{version} is on the approval list as {r.get('status')!r}, not approved through the evidence pipeline"}
    if r:
        return {"approved": True, "at": (r.get("decided_at") or r.get("at") or "")[:10] or None,
                "why": f"approved on the owner's approval list ({r.get('id', '?')})"}
    return {"approved": False, "at": None, "why": f"{version} is not approved on the owner's approval list"}
