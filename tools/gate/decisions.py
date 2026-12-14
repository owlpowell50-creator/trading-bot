"""Promotion, rejection and rollback: every one is a decision record with its reason.

  file(key)        a version whose shadow passed goes on the OWNER'S APPROVAL LIST (bot/approval_list.py, built by
                   the risk-lock work); the gate never approves anything itself
  sync()           reads the approval list: an approved proposal is promoted, a rejected one is recorded as rejected
                   with the owner's reason
  promote(key)     only with the owner's approval on that list. A version one of the bots can actually run is
                   switched in through bot.strategy_config.activate (the one sanctioned switch, with its own owner-grant
                   check); a version no bot can run yet is recorded "approved, waiting for engineering" (making it
                   runnable is code for Claude 3 and the Auditor to review), and nothing is switched
  reject(key)      with a reason (the pipeline's, the gate's, the shadow's or the owner's)
  rollback(bot, to)  one command back to ANY earlier version that was live, or to the cash / no-trade policy; the
                   frozen spec is still in the registry, the switch goes through bot.strategy_config.activate (moving
                   to cash never needs a grant; restoring a strategy needs the owner's grant there, unchanged)
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from . import registry as R

# What each bot's code can execute today. The long-term bot runs the rule named in "02 - Risk Limits" (CORE); the
# day trader runs the ORB pair and the skill pack. Anything else needs engineering before it can be switched in.
RUNNABLE = {"long-term": {"core@v1", R.cash_key("long-term")},
            "day-trader": {"orb-pair@v1", "skill-pack@v1", R.cash_key("day-trader")}}


# ------------------------------------------------------------------------------------------------ approval list
def _approval_list():
    try:
        from bot import approval_list
        return approval_list
    except Exception:  # noqa: BLE001 - not merged yet: nothing is filed, nothing is approved (fail closed)
        return None


def approval_status(approval_id: str) -> dict:
    """{"status": "approved"|"rejected"|"pending"|"unknown", "why"} from the owner's approval list."""
    AL = _approval_list()
    if AL is None:
        return {"status": "unknown", "why": "bot/approval_list.py is not available"}
    for name in ("status", "get", "lookup"):
        fn = getattr(AL, name, None)
        if fn:
            try:
                r = fn(approval_id) or {}
            except Exception as e:  # noqa: BLE001
                return {"status": "unknown", "why": f"approval list error: {type(e).__name__}: {e}"}
            st = str(r.get("status") or r.get("decision") or "unknown").lower()
            return {"status": st, "why": r.get("why") or r.get("reason"), "record": r}
    return {"status": "unknown", "why": "bot/approval_list.py has no status lookup"}


def file(key: str, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None, propose_fn: Optional[Callable] = None) -> dict:
    """Put a version that passed its shadow on the owner's approval list (once)."""
    st = R.stage(key, path, cfg_path)
    if st != "ready_for_approval":
        raise ValueError(f"{key} is {st}: only a version whose shadow passed goes on the approval list")
    sp = R.spec(key, path)
    g = [r["id"] for r in R.records("gate", path=path) if r["data"]["candidate"] == key and r["data"]["passed"]]
    sr = [r for r in R.records("shadow_result", path=path) if r["data"]["candidate"] == key][-1]
    summary = (f"{key} replaces {sr['data']['incumbent']} on the {sp['bot']} paper account: gate {g[-1]} passed; "
               f"shadow {sr['data']['summary']['days']} days, {sr['data']['summary']['candidate_return']:+.2%} vs "
               f"{sr['data']['summary']['incumbent_return']:+.2%} after costs")
    if propose_fn is None:
        AL = _approval_list()
        if AL is None or not hasattr(AL, "propose"):
            return {"status": "waiting", "why": "the approval list (bot/approval_list.py) is not available yet; "
                                                "the version stays ready for approval and is filed on the next run"}
        propose_fn = AL.propose
    res = propose_fn(sp["bot"], key, [g[-1], sr["id"]], summary, "tools/gate") or {}
    n = len(R.records("proposal", ref=key, path=path)) + 1
    R.event("proposal", f"PR-{key}-{n}", {"candidate": key, "incumbent": sr["data"]["incumbent"],
                                          "approval_id": res.get("id"), "status": res.get("status"),
                                          "why": res.get("why"), "summary": summary}, ref=key, path=path)
    return res


def _switch(bot: str, key: str, why: str, approval: str, evidence: Optional[str]) -> dict:
    """The one sanctioned switch (bot/strategy_config.py): paper only, owner grant checked there, previous config kept."""
    from bot import strategy_config as SC
    cur = SC.get(bot)
    if key == R.cash_key(bot):
        mode, act = ("cash" if bot == "long-term" else "no-trade"), []
    else:
        mode, act = "paper", [key]
    return SC.activate(bot, mode, act, shadow=cur.get("shadow") or [], why=why, approval=approval, evidence=evidence)


def promote(key: str, approval_id: str, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None,
            status_fn: Callable = approval_status, switch_fn: Callable = _switch) -> dict:
    st = R.stage(key, path, cfg_path)
    if st != "proposed":
        raise ValueError(f"{key} is {st}: only a version on the approval list can be promoted")
    a = status_fn(approval_id)
    if a.get("status") != "approved":
        raise PermissionError(f"{key}: approval {approval_id} is {a.get('status')!r}, not approved by the owner ({a.get('why')})")
    sp = R.spec(key, path)
    prop = R.records("proposal", ref=key, path=path)[-1]["data"]
    replaced = prop["incumbent"]
    why = f"owner approved {approval_id} on the approval list: {prop['summary']}"
    if key not in RUNNABLE[sp["bot"]]:
        return R.event("decision", R.next_decision_id(path), {
            "key": key, "outcome": "approved_waiting_engineering", "replaced": None, "bot": sp["bot"], "approval": approval_id,
            "why": why + f". The {sp['bot']} bot cannot run {key} yet: its code needs to be built and reviewed by "
                         "Claude 3 and the Auditor before it can be switched in; nothing was switched"}, ref=key, path=path)
    act = switch_fn(sp["bot"], key, why, f"approval list {approval_id}", key)
    return R.event("decision", R.next_decision_id(path), {
        "key": key, "outcome": "promoted", "replaced": replaced, "bot": sp["bot"], "approval": approval_id, "why": why,
        "activation_record": (act or {}).get("activation_record")}, ref=key, path=path)


def reject(key: str, why: str, by: str, *, approval: Optional[str] = None, path: Optional[Path] = None) -> dict:
    if not why:
        raise ValueError("a rejection needs its reason")
    if R.spec(key, path) is None:
        raise KeyError(key)
    return R.event("decision", R.next_decision_id(path), {"key": key, "outcome": "rejected", "replaced": None,
                                                          "by": by, "approval": approval, "why": why}, ref=key, path=path)


def was_live(key: str, path: Optional[Path] = None) -> bool:
    """A version may be restored by rollback only if it was live on paper before (seeded live or promoted)."""
    sp = R.spec(key, path)
    if not sp:
        return False
    if sp.get("live_at_registration") or key.startswith("cash-policy-"):
        return True
    return any(r["data"].get("key") == key and r["data"].get("outcome") in ("promoted", "rolled_back")
               for r in R.records("decision", path=path))


def rollback(bot: str, to: str, why: str, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None,
             switch_fn: Callable = _switch) -> dict:
    """One step back to an earlier live version (or the cash policy)."""
    if not why:
        raise ValueError("a rollback needs its reason")
    sp = R.spec(to, path)
    if sp is None:
        raise KeyError(f"{to} has no frozen spec in the registry")
    if sp["bot"] != bot:
        raise ValueError(f"{to} belongs to the {sp['bot']} bot")
    if not was_live(to, path):
        raise ValueError(f"{to} was never live on paper; a new version goes through the gate, not a rollback")
    if to not in RUNNABLE[bot]:
        raise ValueError(f"the {bot} bot cannot run {to}")
    live = R.live_keys(bot, cfg_path)
    replaced = live[0] if len(live) == 1 else (R.cash_key(bot) if not live else ",".join(live))
    act = switch_fn(bot, to, f"rollback to {to}: {why}", f"rollback by the gate: {why}", to)
    return R.event("decision", R.next_decision_id(path), {
        "key": to, "outcome": "rolled_back", "replaced": replaced, "bot": bot, "approval": None,
        "why": why, "activation_record": (act or {}).get("activation_record")}, ref=to, path=path)


def sync(*, path: Optional[Path] = None, cfg_path: Optional[Path] = None, status_fn: Callable = approval_status,
         switch_fn: Callable = _switch, propose_fn: Optional[Callable] = None) -> dict:
    """File versions ready for approval; act on the owner's decisions on the approval list."""
    out = {"filed": [], "promoted": [], "rejected": [], "waiting": []}
    for v in R.versions(path=path):
        k = v["key"]
        st = R.stage(k, path, cfg_path)
        if st == "ready_for_approval":
            res = file(k, path=path, cfg_path=cfg_path, propose_fn=propose_fn)
            if res.get("status") == "refused":
                reject(k, f"the approval list refused the proposal: {res.get('why')}", "bot/approval_list.py", path=path)
                out["rejected"].append(k)
            else:
                (out["filed"] if res.get("id") else out["waiting"]).append(k)
        elif st == "shadow_failed":
            sr = [r for r in R.records("shadow_result", path=path) if r["data"]["candidate"] == k][-1]
            reject(k, f"shadow run: {sr['data']['why']}", "tools/gate shadow", path=path)
            out["rejected"].append(k)
        elif st == "proposed":
            aid = R.records("proposal", ref=k, path=path)[-1]["data"]["approval_id"]
            a = status_fn(aid)
            if a["status"] == "approved":
                promote(k, aid, path=path, cfg_path=cfg_path, status_fn=status_fn, switch_fn=switch_fn)
                out["promoted"].append(k)
            elif a["status"] in ("rejected", "refused"):
                reject(k, f"owner rejected {aid} on the approval list: {a.get('why') or 'no reason given'}", "owner",
                       approval=aid, path=path)
                out["rejected"].append(k)
    return out
