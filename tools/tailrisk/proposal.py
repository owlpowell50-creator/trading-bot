"""What the dashboard shows as a proposal, and why nothing here can change a live allocation.

The proposal is the weights the frozen rules give on the latest close (main universe only, long only, inside the
locked limits, checked again with bot.risk_lock.clip_weights). It is a PROPOSAL: the path to the paper account is
  1. a strategy version of the rule in tools/gate (version gate, PR 60) that passes the evidence pipeline and the gate
     against the live version core@v1,
  2. engineering and review by Claude 3 and the Auditor (no strategy merges without both),
  3. the owner's approval on the approval list (bot/approval_list.py, PR 63), through his own Owner decision workflow.
This module only reports which of those exist; it files nothing and changes nothing. When the gate or the approval
list is not importable the path is reported as blocked (fail closed), never as open.
"""
from __future__ import annotations

import importlib.util
from typing import Dict


def _has(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def path_status() -> dict:
    gate, approvals = _has("tools.gate"), _has("bot.approval_list")
    steps = [
        {"step": "version gate (tools/gate, PR 60)", "available": gate},
        {"step": "approval list (bot/approval_list.py, PR 63)", "available": approvals},
        {"step": "Claude 3 and the Auditor build and review the strategy version", "available": None},
        {"step": "owner approves on the approval list", "available": None},
    ]
    if not (gate and approvals):
        why = "Blocked: " + " and ".join(s["step"] for s in steps[:2] if not s["available"]) + " not merged"
    else:
        why = "Open in principle, but no version of this rule has passing evidence, so nothing is filed"
    return {"live_change_possible": False, "why": why, "steps": steps}


def check_limits(w: Dict[str, float]) -> list:
    """[] when the weights are already inside the locked limits (clip_weights would change nothing)."""
    from bot import risk_lock as RL
    gross = sum(w.values())
    if abs(gross - 1.0) > 1e-3:
        return [f"not fully invested: weights sum to {gross:.4f}"]
    w = {k: v / gross for k, v in w.items()}            # only the 4-decimal rounding of the saved weights is undone
    clipped, why = RL.clip_weights(w)
    if any(abs(clipped.get(k, 0.0) - v) > 1e-6 for k, v in w.items()):
        why.append("clip_weights would change these weights")
    return why
