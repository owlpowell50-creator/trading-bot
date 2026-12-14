"""
cro_gate.py - the Financial Brain 46.0 risk officer (tools/fb46/cro.py), called by both bots before every paper order.

Owner's written approval: chat, 5 Dec 2026 15:50 Rome ("do all of this", on "for the bots to actually call the new
gate before each order").

  - It only ADDS checks. bot/killswitch.py, bot/combined.py, the fresh-data rule, the strategy policy and the owner's
    off switch all run exactly as before; this runs after them, immediately before the order is sent.
  - It fails closed: if the gate cannot run, the order is not sent and the reason is logged.
  - It reads the same files the calling bot reads (strategy config, halt file, off switch), plus the CRO kill file
    state/fb46/kill.json. It never writes any of them.
  - Orders that only reduce risk (closing a position, selling into the cash fund) are never blocked by a stop.
  - Every decision is appended to a hash-chained log: state/fb46/gate_<bot>.jsonl.
  - A stop file that exists but cannot be read counts as a stop (owner's decision, 8 Dec 2026): see _stops_fail_closed.
  - Since 14 Dec 2026 (owner request: "strengthen the locked risk layer") the locked guard bot/risk_guard.pre_order runs
    first: locked limits intact, account not paused, loss limits, fixed exposure limits, owner-approved strategy. It only
    ADDS refusals, fails closed, and never blocks an order that only reduces risk.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent


def _cro():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.fb46 import cro
    return cro


# The stop files the risk officer reads through `paths`: (key in paths, place under the state folder, the flag that means "stopped").
STOP_FILES = (("kill", "fb46/kill.json", "tripped"), ("halt", "halt.json", "halted"))


class _Unreadable:
    """Stands in for a stop file that exists but cannot be read: it reads as a record that says the stop is on."""

    def __init__(self, flag: str, name: str):
        self._text = json.dumps({flag: True, "unreadable": True, "at": "time unknown",
                                 "reason": f"state/{name} exists but cannot be read - treated as {flag}"})

    def read_text(self, *a, **k) -> str:
        return self._text

    def exists(self) -> bool:
        return True


def _is_record(p: Path) -> bool:
    try:
        return isinstance(json.loads(p.read_text()), dict)
    except Exception:  # noqa: BLE001 - cut-off write, empty file, not JSON, a folder, no permission
        return False


def _stops_fail_closed(paths: Optional[dict], state_dir: Path) -> dict:
    """`paths`, with every stop file that exists but cannot be read as a record swapped for a stand-in that says the
    stop is on (owner's decision, 8 Dec 2026). No file still means no stop.

    The risk officer (tools/fb46/cro.py) reads a damaged stop file as "not tripped", and that file is frozen decision
    code under FB64-PROTOCOL-1, so the rule lives here, on the path every order takes. Handing the officer a stand-in
    makes its own check 10 refuse the order, so the refusal and its reason land in the same hash-chained log as every
    other decision, and an order that only reduces risk still goes. The file on disk is never touched."""
    out = dict(paths or {})
    for key, rel, flag in STOP_FILES:
        p = Path(out.get(key) or Path(state_dir) / rel)
        if p.exists() and not _is_record(p):
            out[key] = _Unreadable(flag, rel)
    return out


def check(order: dict, state_dir: Path, paths: dict, clock_open: Optional[bool], open_positions: Optional[List[dict]] = None,
          data_report: Optional[dict] = None, log: bool = True) -> Tuple[bool, str, Optional[dict]]:
    """(may the order go?, why not, the risk-review record). Any error inside the gate = (False, reason, None)."""
    try:
        from . import risk_guard
        ok, why = risk_guard.pre_order(order, open_positions, log=log, state=Path(state_dir),
                                       overrides={k: (paths or {}).get(k) for k in ("config", "halt")})
        if not ok:
            return False, "locked risk layer: " + why, None
    except Exception as e:  # noqa: BLE001 - the locked guard failing = no new risk
        if not _reduces_risk(order):
            return False, f"the locked risk guard could not run ({type(e).__name__}: {str(e)[:160]}), so the order was not sent", None
    try:
        cro = _cro()
        rec = cro.gate(order, state=Path(state_dir), root=ROOT, data_report=data_report, open_positions=open_positions,
                       paths=_stops_fail_closed(paths, Path(state_dir)), clock_open=clock_open,
                       log_path=(Path(state_dir) / "fb46" / f"gate_{order.get('bot', 'unknown')}.jsonl") if log else None)
        p = rec["payload"]
        if p["decision"].startswith("APPROVE"):
            return True, "", rec
        return False, "; ".join(f"{c['check']}: {c['detail']}" for c in p["checks"] if c["result"] == "FAIL"), rec
    except Exception as e:  # noqa: BLE001 - fail closed for new risk; never trap the account in a position
        why = f"the risk-officer gate could not run ({type(e).__name__}: {str(e)[:160]})"
        if _reduces_risk(order):
            print(f"cro_gate: {why}; the order only reduces risk, so it was sent anyway", file=sys.stderr)
            return True, "", None
        return False, why + ", so the order was not sent", None


def _reduces_risk(order: dict) -> bool:
    """Same rule as tools/fb46/cro.reduces_risk, kept here so it still works when the gate itself cannot load."""
    try:
        qty, held, side = float(order.get("qty") or 0), order.get("held_qty"), order.get("side")
        if order.get("cash_equivalent") and side == "buy":
            return True
        if held is None:
            return False
        held = float(held)
        if side == "sell" and held > 0:
            return qty <= held + 1e-9 if qty else bool(order.get("notional"))
        if side == "buy" and held < 0:
            return 0 < qty <= -held + 1e-9
    except Exception:  # noqa: BLE001
        return False
    return False


def data_quality(as_of=None) -> dict:
    """The daily-file data-quality report for the long-term bot's gate; {'error': ...} if it cannot run."""
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from tools.fb46 import dataq
        return dataq.run(as_of) if as_of else dataq.run()
    except Exception as e:  # noqa: BLE001
        return {"series": [], "error": f"{type(e).__name__}: {str(e)[:160]}"}
