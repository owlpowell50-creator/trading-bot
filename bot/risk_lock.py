"""risk_lock.py - one read-only view of every hard risk limit, for the research loop and anything else that must
respect them. It SETS NOTHING: every value is read from the place the bots already apply it, at import, and frozen.

Where the hard limits live today (12 Dec 2026):

  limit                                  value   applied by                     defined in
  MAX_DAILY_LOSS (day trader)            2%      bot/killswitch.py guard()      bot/killswitch.py
  MAX_DRAWDOWN (day trader)              8%      bot/killswitch.py guard()      bot/killswitch.py
  MAX_TRADE_RISK (risk per order)        1%      killswitch + FB46 risk officer bot/killswitch.py (cro.py repeats it)
  TRADE_RISK_USD (day trader, per order) $500    FB46 risk officer              tools/fb46/cro.py
  max_single_asset (long-term, per ETF)  80%     long-term bot + risk officer   "02 - Risk Limits.md" (a note)
  max_drawdown_halt (long-term)          25%     long-term bot                  "02 - Risk Limits.md" (a note)
  no leverage (weights sum <= 100%)      100%    long-term bot                  bot/strategies.py (by construction)
  kill switch (stops all orders)         -       killswitch.halted(), FB46      state/halt.json, state/fb46/kill.json
  mode / live_trading_confirmed          paper   both bots, safety checks       "02 - Risk Limits.md"
  DAY_RISK_USD (day trader, total a day) $5,000  bot/daytrade_live.py           bot/daytrade_live.py
  COMBINED_MAX_DRAWDOWN (both accounts)  10%     bot/combined.py                bot/combined.py

THE LOCK (owner request 14 Dec 2026, "strategies can change but risk rules can't"): every value above is also sealed in
the hash-chained state/risklock/limits_lock.jsonl. verify() fails when a source differs from the lock, when the lock's
chain is broken, or when a change record was not made by the owner's own workflow run (bot/owner.py). The pre-order
guard (bot/risk_guard.py, called by both bots before every order) refuses every order that adds risk while verify()
reports a problem. Only the owner changes a locked value: Actions -> Owner decision -> set-limit (plus the code change).

So the limits are NOT in one frozen module yet: three Python files and one editable note. This module is the single
place a strategy or the research loop reads them from, and it cannot be changed at run time (assignment raises), but
the bots themselves still read their own sources. Moving the bots onto this module is a change to bot/killswitch.py
and tools/fb46/cro.py (Claude 3's) and is left to the owner's decision. No value here may differ from the approved
record state/reality/approved_limits.json; verify() fails closed when anything drifted.

  from bot import risk_lock as RL
  RL.LIMITS["MAX_DRAWDOWN"]          0.08 (a read-only mapping)
  RL.clip_weights({"SPY": 1.4})      {"SPY": 0.8}: what any research weight is cut to, with the reasons
  RL.verify()                        [] when every limit equals its source and the approved record, else problems
"""
from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path
from types import MappingProxyType
from typing import Dict, List, Tuple

from bot import killswitch as _ks

ROOT = Path(__file__).resolve().parent.parent
NOTE = ROOT / "02 - Risk Limits.md"
APPROVED = ROOT / "state" / "reality" / "approved_limits.json"
CRO = ROOT / "tools" / "fb46" / "cro.py"


def _note_value(key: str, text: str):
    m = re.search(rf"^{key}:\s*([^\s#]+)", text, re.M)
    return None if not m else m.group(1)


def _cro_literal(name: str):
    import ast
    tree = ast.parse(CRO.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise ImportError(f"{name} is no longer defined in tools/fb46/cro.py: fix risk_lock, do not guess the value")


def _literal(path: Path, name: str):
    import ast
    tree = ast.parse(path.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise ImportError(f"{name} is no longer defined in {path.name}: fix risk_lock, do not guess the value")


def _read() -> Dict[str, object]:
    note = NOTE.read_text() if NOTE.exists() else ""
    f = lambda k: (lambda v: None if v is None else float(v))(_note_value(k, note))
    return {
        "MAX_DAILY_LOSS": float(_ks.MAX_DAILY_LOSS),
        "MAX_DRAWDOWN": float(_ks.MAX_DRAWDOWN),
        "MAX_TRADE_RISK": float(_ks.MAX_TRADE_RISK),
        "TRADE_RISK_USD": float(_cro_literal("TRADE_RISK_USD")),
        "MAX_SINGLE_ASSET": f("max_single_asset"),
        "MAX_DRAWDOWN_HALT_LONG_TERM": f("max_drawdown_halt"),
        "MAX_GROSS_EXPOSURE": 1.0,
        "LONG_ONLY": True,
        "MODE": _note_value("mode", note),
        "LIVE_TRADING_CONFIRMED": _note_value("live_trading_confirmed", note),
        "DAY_RISK_USD": float(_literal(ROOT / "bot" / "daytrade_live.py", "DAY_RISK_USD")),
        "COMBINED_MAX_DRAWDOWN": float(_literal(ROOT / "bot" / "combined.py", "COMBINED_MAX_DRAWDOWN")),
    }


SOURCES = MappingProxyType({
    "MAX_DAILY_LOSS": "bot/killswitch.py", "MAX_DRAWDOWN": "bot/killswitch.py", "MAX_TRADE_RISK": "bot/killswitch.py",
    "TRADE_RISK_USD": "tools/fb46/cro.py", "MAX_SINGLE_ASSET": "02 - Risk Limits.md (max_single_asset)",
    "MAX_DRAWDOWN_HALT_LONG_TERM": "02 - Risk Limits.md (max_drawdown_halt)",
    "MAX_GROSS_EXPOSURE": "no leverage: 02 - Risk Limits.md and bot/strategies.py", "LONG_ONLY": "both bots trade long only",
    "MODE": "02 - Risk Limits.md (mode)", "LIVE_TRADING_CONFIRMED": "02 - Risk Limits.md (live_trading_confirmed)",
    "DAY_RISK_USD": "bot/daytrade_live.py", "COMBINED_MAX_DRAWDOWN": "bot/combined.py"})
LOCK = ROOT / "state" / "risklock" / "limits_lock.jsonl"
LIMITS = MappingProxyType(_read())


def clip_weights(w: Dict[str, float]) -> Tuple[Dict[str, float], List[str]]:
    """Cut research weights to the limits: no short, no single ETF above MAX_SINGLE_ASSET, no leverage.
    Returns (weights, what was cut). Nothing is ever scaled UP."""
    why, out = [], {}
    cap = LIMITS["MAX_SINGLE_ASSET"] if LIMITS["MAX_SINGLE_ASSET"] is not None else 0.6
    for s, x in (w or {}).items():
        x = float(x)
        if x != x or x in (float("inf"), float("-inf")):
            why.append(f"{s}: weight {x} is not a number, set to 0")
            continue
        if x < 0:
            why.append(f"{s}: short {x:.2f} not allowed (long only), set to 0")
            continue
        if x > cap:
            why.append(f"{s}: {x:.2f} above the per-ETF limit {cap:.2f}")
            x = cap
        if x > 0:
            out[s] = x
    g = sum(out.values())
    if g > LIMITS["MAX_GROSS_EXPOSURE"] + 1e-12:
        why.append(f"gross {g:.2f} above {LIMITS['MAX_GROSS_EXPOSURE']:.0%} (no leverage): scaled down")
        out = {s: x / g * LIMITS["MAX_GROSS_EXPOSURE"] for s, x in out.items()}
    return out, why


def _lock_log(path: Path = None):
    from bot.learn.core import Log
    return Log(path or LOCK)


def locked(path: Path = None) -> dict:
    """The sealed values with every owner change applied: {"values", "problems", "sealed_at", "changes"}.
    A missing lock, a broken chain or a change without the owner's workflow run is a problem (fail closed)."""
    L = _lock_log(path)
    try:
        recs = L.load()
        ok, probs = L.verify()
    except Exception as e:  # noqa: BLE001
        return {"values": {}, "problems": [f"limits lock unreadable: {type(e).__name__}: {e}"], "sealed_at": None, "changes": []}
    probs = list(probs)
    if not recs or recs[0]["kind"] != "seal":
        return {"values": {}, "problems": probs + ["no sealed limits (state/risklock/limits_lock.jsonl)"], "sealed_at": None,
                "changes": []}
    vals, changes = dict(recs[0]["data"]["values"]), []
    for r in recs[1:]:
        d = r["data"]
        run = d.get("run") or {}
        if r["kind"] != "change" or not str(run.get("run_id", "")).isdigit() or run.get("workflow") != "Owner decision":
            probs.append(f"{r['id']}: not an owner change made by the Owner decision workflow")
            continue
        vals[d["limit"]] = d["new"]
        changes.append({"id": r["id"], "limit": d["limit"], "old": d["old"], "new": d["new"], "at": r["recorded_at"],
                        "reason": d.get("reason")})
    return {"values": vals, "problems": probs, "sealed_at": recs[0]["recorded_at"], "changes": changes}


def seal(path: Path = None, by: str = "risk lock") -> dict:
    """Seal today's values once (the genesis record). Refused when a seal exists: changes go through change()."""
    L = _lock_log(path)
    if L.load():
        raise PermissionError("the limits are already sealed; only the owner changes a value (Owner decision -> set-limit)")
    p = verify(lock_path=path, _skip_lock=True)
    if p:
        raise ValueError(f"cannot seal limits that do not match their sources: {p}")
    rec, _ = L.append("seal", "LOCK-0001", {"values": dict(LIMITS), "sources": dict(SOURCES), "by": by,
                                             "rule": "no value changes without the owner's own workflow run (bot/owner.py)"},
                      "bot/risk_lock.py")
    return rec


def change(limit: str, new, reason: str, path: Path = None, env=None) -> dict:
    """The owner's change of one locked value, from his Owner decision run only. The code change (the value in its
    source file) is a separate reviewed commit; until both agree, verify() fails and orders that add risk are refused."""
    from bot import owner
    run = owner.context(env)
    if limit not in SOURCES:
        raise KeyError(f"{limit} is not a locked limit ({', '.join(SOURCES)})")
    if not reason.strip():
        raise ValueError("a reason is required")
    cur = locked(path)
    if cur["problems"]:
        raise ValueError(f"the lock has problems, fix them first: {cur['problems']}")
    old = cur["values"].get(limit)
    if isinstance(old, bool):
        new = str(new).lower() in ("true", "1", "yes")
    elif isinstance(old, (int, float)):
        new = float(new)
    L = _lock_log(path)
    n = len(L.load()) + 1
    rec, _ = L.append("change", f"LOCK-{n:04d}", {"limit": limit, "old": old, "new": new, "reason": reason, "run": run},
                      "bot/risk_lock.py (Owner decision)")
    return rec


def verify(lock_path: Path = None, _skip_lock: bool = False) -> List[str]:
    """[] when every limit is as its source says now (nothing changed it at run time), equals the approved record and
    the sealed lock, and the mode is paper. Anything else is a problem: the caller must stop (fail closed)."""
    problems = []
    now = _read()
    for k, v in LIMITS.items():
        if now.get(k) != v:
            problems.append(f"{k} changed at run time: {v} at import, {now.get(k)} now ({SOURCES[k]})")
    try:
        ap = json.loads(APPROVED.read_text())["limits"]
        for k, v in ap.items():
            if float(LIMITS.get(k, -1)) != float(v):
                problems.append(f"{k} = {LIMITS.get(k)} differs from the approved record {v} ({APPROVED.name})")
    except Exception as e:  # noqa: BLE001
        problems.append(f"approved limits unreadable: {type(e).__name__}: {e}")
    if str(LIMITS["MODE"]).endswith("-live") or LIMITS["MODE"] in (None, ""):
        problems.append(f"mode is {LIMITS['MODE']!r}: the research loop runs only while the bots are on paper")
    if str(LIMITS["LIVE_TRADING_CONFIRMED"]).lower() != "false":
        problems.append(f"live_trading_confirmed is {LIMITS['LIVE_TRADING_CONFIRMED']!r}, not false")
    if LIMITS["MAX_SINGLE_ASSET"] is None or LIMITS["MAX_DRAWDOWN_HALT_LONG_TERM"] is None:
        problems.append("a long-term limit could not be read from 02 - Risk Limits.md")
    if not _skip_lock:
        lk = locked(lock_path)
        problems += lk["problems"]
        for k in SOURCES:
            if lk["values"] and k not in lk["values"]:
                problems.append(f"{k} is not in the limits lock")
            elif lk["values"] and now.get(k) != lk["values"][k]:
                problems.append(f"{k} = {now.get(k)} in {SOURCES[k]} differs from the locked value {lk['values'][k]} "
                                "(only the owner changes it: Actions -> Owner decision -> set-limit)")
    return problems


def stops() -> dict:
    """Every stop that applies now, from the FB46 risk officer's own reader (kill switch, CRO stop, off switch, mode).
    The research loop keeps researching while a bot is stopped (it places no order); the dashboard shows the stops."""
    try:
        from tools.fb46 import cro
        return cro.kill_status()
    except Exception as e:  # noqa: BLE001 - unreadable counts as stopped
        return {"stopped": True, "reasons": [f"stops unreadable: {type(e).__name__}: {e}"], "sources": {}}


class _Locked(types.ModuleType):
    def __setattr__(self, name, value):
        raise AttributeError(f"bot.risk_lock is read-only: {name} cannot be set at run time (owner-only, by reviewed PR)")

    def __delattr__(self, name):
        raise AttributeError(f"bot.risk_lock is read-only: {name} cannot be deleted")


sys.modules[__name__].__class__ = _Locked
