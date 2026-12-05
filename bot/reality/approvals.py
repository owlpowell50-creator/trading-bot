"""
bot/reality/approvals.py - Financial Brain 61.0: the owner's approvals, enforced in code and recorded for audit.

Seven kinds of action need the owner's authorization first (PROJECT REALITY 61.0):

  START_FORWARD_EXPERIMENT     starting a new forward paper-trading experiment
  PROMOTE_STRATEGY_TO_PAPER    promoting a material strategy change to active paper execution
  INCREASE_RISK_LIMITS         increasing a paper account's risk limits
  CONNECT_EXTERNAL_SERVICE     connecting a new external service
  START_PAID_DATA              starting a paid data subscription
  ENABLE_RECURRING_INFERENCE   enabling expensive recurring inference
  DESTRUCTIVE_DB_CHANGE        performing a destructive database change

The registry is a hash-chained log (state/reality/approvals.jsonl): requests, grants, denials, revocations and uses
are records, never edits. `require()` refuses the action unless a grant matches it (same action, same scope, not
expired, not revoked, not already used when single-use) and records the use. Code that performs these actions calls
`require()` (bot/strategy_config.activate does for promotions); the checks in tools/check_done.py catch the actions
that are code changes (a raised limit, a new host, an inference API, a rewritten log).

What a grant must hold: the owner's own words, verbatim, and where they were written (chat and time, issue link,
...). A session records a grant only when the owner has written it; a grant without owner words is refused. This
makes every authorization attributable and tamper-evident. It cannot stop a session from forging a grant (the
sessions act with the owner's credentials): that would be a recorded, visible breach of the repository's rules,
which is exactly what the audit view shows.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT
from ..learn.core import Log

ACTIONS = {
    "START_FORWARD_EXPERIMENT": "Starting a new forward paper-trading experiment",
    "PROMOTE_STRATEGY_TO_PAPER": "Promoting a material strategy change to active paper execution",
    "INCREASE_RISK_LIMITS": "Increasing a paper account's risk limits",
    "CONNECT_EXTERNAL_SERVICE": "Connecting a new external service",
    "START_PAID_DATA": "Starting a paid data subscription",
    "ENABLE_RECURRING_INFERENCE": "Enabling expensive recurring inference",
    "DESTRUCTIVE_DB_CHANGE": "Performing a destructive database change",
}
FILE = ROOT / "state" / "reality" / "approvals.jsonl"


class NotApproved(PermissionError):
    def __init__(self, action, scope, request_id):
        self.action, self.scope, self.request_id = action, scope, request_id
        super().__init__(f"{ACTIONS.get(action, action)} needs the owner's approval first ({action} {json.dumps(scope, sort_keys=True)}); "
                         f"request {request_id} is pending. The owner grants it in writing; a session then records it with "
                         f"python -m bot.reality approvals grant {request_id} --owner-words \"...\" --where \"...\"")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(path: Path | None = None) -> Log:
    return Log(path or FILE)


def _scope_key(scope: dict) -> str:
    return json.dumps(scope or {}, sort_keys=True)


def _state(L: Log) -> dict:
    recs = L.load()
    st = {"requests": {}, "grants": {}, "denied": set(), "revoked": set(), "used": {}}
    for r in recs:
        k, d = r["kind"], r["data"]
        if k == "request":
            st["requests"][r["id"]] = r
        elif k == "grant":
            st["grants"][r["id"]] = r
        elif k == "deny":
            st["denied"].add(d["request_id"])
        elif k == "revoke":
            st["revoked"].add(d["grant_id"])
        elif k == "use":
            st["used"].setdefault(d["grant_id"], []).append(r)
    return st


def request(action: str, scope: dict, why: str, evidence: str = "", by: str = "system", path: Path | None = None) -> str:
    """Record a request (idempotent: the same action and scope while pending returns the pending request)."""
    if action not in ACTIONS:
        raise ValueError(f"unknown action {action!r}")
    L = log(path)
    st = _state(L)
    for rid, r in st["requests"].items():
        if r["data"]["action"] == action and _scope_key(r["data"]["scope"]) == _scope_key(scope) \
                and rid not in st["denied"] and not any(g["ref"] == rid for g in st["grants"].values()):
            return rid
    n = sum(1 for r in L.load() if r["kind"] == "request") + 1
    rid = f"REQ-{n:04d}"
    L.append("request", rid, {"action": action, "scope": scope, "why": why, "evidence": evidence, "requested_by": by,
                              "requested_at": now()}, "bot/reality/approvals.py")
    return rid


def grant(request_id: str, owner_words: str, where: str, by: str, expires_at: str | None = None, single_use: bool = True,
          path: Path | None = None) -> str:
    """Record the owner's written approval of a request. The owner's words are required verbatim."""
    if not owner_words or len(owner_words.strip()) < 8 or not where:
        raise ValueError("a grant needs the owner's own words (verbatim) and where they were written")
    L = log(path)
    st = _state(L)
    req = st["requests"].get(request_id)
    if not req:
        raise ValueError(f"no request {request_id}")
    if request_id in st["denied"]:
        raise ValueError(f"{request_id} was denied; a new request is needed")
    n = sum(1 for r in L.load() if r["kind"] == "grant") + 1
    gid = f"GRANT-{n:04d}"
    L.append("grant", gid, {"action": req["data"]["action"], "scope": req["data"]["scope"], "owner_words": owner_words.strip(),
                            "where": where, "recorded_by": by, "expires_at": expires_at, "single_use": single_use,
                            "granted_recorded_at": now()}, "bot/reality/approvals.py", ref=request_id)
    return gid


def deny(request_id: str, owner_words: str, where: str, by: str, path: Path | None = None) -> str:
    L = log(path)
    rid = f"DENY-{request_id}"
    L.append("deny", rid, {"request_id": request_id, "owner_words": owner_words, "where": where, "recorded_by": by}, "bot/reality/approvals.py",
             ref=request_id)
    return rid


def revoke(grant_id: str, owner_words: str, where: str, by: str, path: Path | None = None) -> str:
    L = log(path)
    rid = f"REVOKE-{grant_id}"
    L.append("revoke", rid, {"grant_id": grant_id, "owner_words": owner_words, "where": where, "recorded_by": by}, "bot/reality/approvals.py",
             ref=grant_id)
    return rid


def valid_grant(action: str, scope: dict, at: str | None = None, path: Path | None = None) -> dict | None:
    at = at or now()
    st = _state(log(path))
    for gid, g in st["grants"].items():
        d = g["data"]
        if d["action"] != action or _scope_key(d["scope"]) != _scope_key(scope):
            continue
        if gid in st["revoked"] or (d.get("expires_at") and d["expires_at"] < at):
            continue
        if d.get("single_use") and st["used"].get(gid):
            continue
        return g
    return None


def require(action: str, scope: dict, what: str = "", why: str = "", by: str = "system", path: Path | None = None) -> dict:
    """The gate. Returns the grant and records its use, or raises NotApproved after recording a request."""
    g = valid_grant(action, scope, path=path)
    if g is None:
        rid = request(action, scope, why or what or "requested by code that needs it", by=by, path=path)
        raise NotApproved(action, scope, rid)
    L = log(path)
    n = len(L.load()) + 1
    L.append("use", f"USE-{n:05d}", {"grant_id": g["id"], "what": what, "used_at": now()}, "bot/reality/approvals.py", ref=g["id"])
    return g


def pending(path: Path | None = None) -> list[dict]:
    st = _state(log(path))
    granted = {g["ref"] for g in st["grants"].values()}
    return [dict(r["data"], id=rid) for rid, r in st["requests"].items() if rid not in granted and rid not in st["denied"]]


def summary(path: Path | None = None) -> dict:
    L = log(path)
    ok, probs = L.verify() if L.path.exists() else (True, [])
    st = _state(L)
    return {"chain_intact": ok, "problems": probs[:3], "requests": len(st["requests"]), "grants": len(st["grants"]),
            "denied": len(st["denied"]), "revoked": len(st["revoked"]), "uses": sum(len(v) for v in st["used"].values()),
            "pending": pending(path)}


# ---------------------------------------------------------------------------------------------------- checks on code
LIMITS_FILE = ROOT / "state" / "reality" / "approved_limits.json"
SERVICES_FILE = ROOT / "state" / "reality" / "services.json"


def current_limits(root: Path | None = None) -> dict:
    """The kill switch's limits as the code has them now (bot/killswitch.py)."""
    txt = ((root or ROOT) / "bot" / "killswitch.py").read_text(encoding="utf-8")
    out = {}
    for name in ("MAX_DAILY_LOSS", "MAX_DRAWDOWN", "MAX_TRADE_RISK"):
        m = re.search(rf"^{name}\s*=\s*([0-9.]+)", txt, re.M)
        if m:
            out[name] = float(m.group(1))
    return out


def check_limits(root: Path | None = None, path: Path | None = None) -> dict:
    """A limit above its approved value needs an INCREASE_RISK_LIMITS grant naming the new value."""
    root = root or ROOT
    try:
        base = json.loads((root / "state" / "reality" / "approved_limits.json").read_text(encoding="utf-8"))["limits"]
    except (OSError, ValueError, KeyError):
        return {"ok": False, "why": "no approved limits recorded (state/reality/approved_limits.json)", "raised": []}
    cur = current_limits(root)
    raised = [{"limit": k, "approved": base[k], "now": v} for k, v in cur.items() if k in base and v > base[k]]
    unapproved = [r for r in raised if not valid_grant("INCREASE_RISK_LIMITS", {"limit": r["limit"], "value": r["now"]}, path=path)]
    missing = [k for k in base if k not in cur]
    return {"ok": not unapproved and not missing, "current": cur, "approved": base, "raised_without_approval": unapproved,
            "missing": missing}


URL_RX = re.compile(r"https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")


def hosts_in_code(root: Path | None = None) -> dict:
    """Every host the code or the workflows reach, with the files that name it."""
    root = root or ROOT
    out = {}
    files = [p for d in ("bot", "tools", ".github/workflows") for p in (root / d).rglob("*")
             if p.is_file() and p.suffix in (".py", ".yml", ".yaml", ".sh") and "__pycache__" not in p.parts]
    for p in files:
        for h in set(URL_RX.findall(p.read_text(encoding="utf-8", errors="replace"))):
            out.setdefault(h.lower(), set()).add(p.relative_to(root).as_posix())
    return {h: sorted(v) for h, v in out.items()}


def check_services(root: Path | None = None, path: Path | None = None) -> dict:
    """A host that is not in the approved services list needs a CONNECT_EXTERNAL_SERVICE grant; a paid service needs
    START_PAID_DATA; an inference API reached from a scheduled workflow needs ENABLE_RECURRING_INFERENCE."""
    root = root or ROOT
    try:
        reg = json.loads((root / "state" / "reality" / "services.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"ok": False, "why": "no services list (state/reality/services.json)", "new_hosts": []}
    known = {s["host"]: s for s in reg.get("services", [])}
    ignore = set(reg.get("not_services", []))
    hosts = hosts_in_code(root)
    new = []
    for h, files in hosts.items():
        if h in known or h in ignore or any(h.endswith("." + k) for k in known):
            continue
        if valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": h}, path=path):
            continue
        new.append({"host": h, "files": files[:4]})
    inference = []
    for f in (root / ".github" / "workflows").glob("*.y*ml"):
        t = f.read_text(encoding="utf-8", errors="replace")
        if "schedule:" in t and any(h in t for h in reg.get("inference_hosts", [])) \
                and not valid_grant("ENABLE_RECURRING_INFERENCE", {"workflow": f.name}, path=path):
            inference.append(f.name)
    paid = [s["host"] for s in known.values() if s.get("paid") and not s.get("approved_by_owner_before")
            and not valid_grant("START_PAID_DATA", {"host": s["host"]}, path=path)]
    return {"ok": not new and not inference and not paid, "new_hosts": new, "scheduled_inference": inference,
            "unapproved_paid": paid, "hosts_seen": len(hosts)}


# ---------------------------------------------------------------------------------------------------- decision journal
JOURNAL = ROOT / "state" / "reality" / "owner_journal.jsonl"
JOURNAL_KINDS = ("accepted recommendation", "rejected proposal", "decision reason", "investment objective", "risk preference",
                 "research priority", "note on an analytical mistake")


def journal_add(kind: str, owner_words: str, where: str, by: str, about: str | None = None, path: Path | None = None,
                verbatim: bool = True) -> str:
    """The owner's own decisions and preferences with their source. Verbatim by default; a relayed paraphrase must
    say so (verbatim=False and `where` naming who relayed it). Nothing is inferred."""
    if kind not in JOURNAL_KINDS:
        raise ValueError(f"kind must be one of {JOURNAL_KINDS}")
    if not owner_words or not where:
        raise ValueError("the owner's words (verbatim) and where they were written are required")
    L = Log(path or JOURNAL)
    import hashlib
    rid = "OJ-" + hashlib.sha1(f"{kind}|{owner_words}|{where}".encode()).hexdigest()[:10]
    L.append(kind, rid, {"owner_words": owner_words, "verbatim": verbatim, "where": where, "recorded_by": by, "about": about},
             "bot/reality/approvals.py")
    return rid


def journal(path: Path | None = None) -> list[dict]:
    L = Log(path or JOURNAL)
    return [dict(r["data"], id=r["id"], kind=r["kind"], recorded_at=r["recorded_at"]) for r in L.load()]
