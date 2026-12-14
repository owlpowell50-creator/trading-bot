"""pause.py - the account pause: when an account's losses hit its limit, trading pauses for that account, and only
the owner resumes it (owner request 14 Dec 2026).

One hash-chained log, state/risklock/pauses.jsonl, holds every pause and every resume, per account:

  pause    written by the pre-order guard (bot/risk_guard.py) or mirrored from the bots' own halts
           (state/halt.json for the day trader, state/runs.json "halted" for the long-term bot). No owner needed.
  resume   written ONLY inside the owner's own workflow run (Actions -> Owner decision -> resume-<account>, see
           bot/owner.py). It also clears the bot's own halt (halt.json / runs.json) in that same run.

Deleting state/halt.json, flipping runs.json, or editing or truncating this log does not resume anything: the guard reads
this log, a damaged chain counts as PAUSED for both accounts, and the guard re-measures the loss from the account's own
history before every order. Orders that only reduce risk (closing a position, moving to the cash fund) always go.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .data import ROOT

ACCOUNTS = ("day-trader", "long-term")
FILE = ROOT / "state" / "risklock" / "pauses.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log(path: Optional[Path] = None):
    from .learn.core import Log
    return Log(path or FILE)


def status(account: str, path: Optional[Path] = None) -> dict:
    """{"paused", "since", "reason", "record", "baseline_date", "problems"}. Fails closed: a damaged log = paused."""
    if account not in ACCOUNTS:
        raise ValueError(f"unknown account {account}")
    L = _log(path)
    try:
        recs = L.load()
        ok, probs = L.verify()
    except Exception as e:  # noqa: BLE001
        return {"paused": True, "since": None, "reason": f"pause log unreadable ({type(e).__name__}): treated as paused",
                "record": None, "baseline_date": None, "problems": [str(e)]}
    if not ok:
        return {"paused": True, "since": None, "reason": "pause log damaged (hash chain broken): treated as paused",
                "record": None, "baseline_date": None, "problems": probs}
    st = {"paused": False, "since": None, "reason": None, "record": None, "baseline_date": None, "problems": []}
    for r in recs:
        d = r["data"]
        if d.get("account") != account:
            continue
        if r["kind"] == "pause":
            if not st["paused"]:
                st.update(paused=True, since=r["recorded_at"], reason=d.get("reason"), record=r["id"])
        elif r["kind"] == "resume":
            run = d.get("run") or {}
            if not str(run.get("run_id", "")).isdigit() or run.get("workflow") != "Owner decision":
                st["problems"].append(f"{r['id']}: a resume without the owner's workflow run is ignored")
                continue
            st.update(paused=False, since=None, reason=None, record=r["id"], baseline_date=r["recorded_at"][:10])
    return st


def history(path: Optional[Path] = None) -> list:
    try:
        return _log(path).load()
    except Exception:  # noqa: BLE001
        return []


def pause(account: str, reason: str, by: str, path: Optional[Path] = None, **detail) -> Optional[dict]:
    """Pause an account (anyone may tighten). Returns the new record, or None when it is already paused."""
    st = status(account, path)
    if st["paused"] and st["record"]:
        return None
    L = _log(path)
    n = len(L.load()) + 1
    rec, _ = L.append("pause", f"PAUSE-{n:05d}", {"account": account, "reason": reason, "by": by, **detail}, "bot/pause.py")
    return rec


def resume(account: str, reason: str, path: Optional[Path] = None, env=None, root: Path = ROOT) -> dict:
    """The owner's resume, from his Owner decision run only (bot/owner.context raises otherwise). Also clears the bot's
    own halt in the same run, so both agree. Drawdown is measured from today on afterwards."""
    from . import owner
    run = owner.context(env)
    if not reason.strip():
        raise ValueError("a reason is required")
    st = status(account, path)
    if not st["paused"]:
        raise ValueError(f"{account} is not paused")
    if st["problems"] and not st["record"]:
        raise ValueError(f"the pause log is damaged, it must be repaired by a reviewed commit first: {st['problems'][:3]}")
    cleared = _clear_bot_halt(account, root, run, reason)
    L = _log(path)
    n = len(L.load()) + 1
    rec, _ = L.append("resume", f"RESUME-{n:05d}", {"account": account, "reason": reason, "run": run,
                                                   "paused_by": st["record"], "cleared": cleared}, "bot/pause.py (Owner decision)")
    return rec


def _clear_bot_halt(account: str, root: Path, run: dict, reason: str) -> str:
    """Inside the owner's run only: the bot's own halt is cleared exactly as the owner used to by hand."""
    if account == "day-trader":
        p = root / "state" / "halt.json"
        try:
            old = json.loads(p.read_text())
        except Exception:  # noqa: BLE001
            old = None
        if old and old.get("halted"):
            p.write_text(json.dumps({"halted": False, "cleared_at": _now(), "cleared_by": "owner (Owner decision run "
                                     f"{run['run_id']})", "reason": reason, "previous": old}, indent=1))
            return "state/halt.json cleared"
        return "state/halt.json was not halted"
    p = root / "state" / "runs.json"
    try:
        st = json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return "state/runs.json unreadable: not changed"
    if not st.get("halted"):
        return "state/runs.json was not halted"
    st["halted"] = False
    eq = root / "state" / "equity.csv"
    last = None
    try:
        rows = [x.split(",") for x in eq.read_text().splitlines()[1:] if x.strip()]
        last = rows[-1][0] if rows else None
    except OSError:
        pass
    st["halt_baseline_date"] = last or _now()[:10]
    p.write_text(json.dumps(st, indent=1))
    return f"state/runs.json halt cleared; drawdown measured from {st['halt_baseline_date']}"
