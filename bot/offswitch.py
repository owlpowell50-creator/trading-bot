"""
The owner's off switch for both bots (the "execution lock" from the video checklist in the vault).

While state/off_switch.json says off, neither bot opens or changes a position:
  * long-term bot: a due rebalance is skipped and you get an alert; equity and notes are still recorded;
  * day trader: no new entries; anything already open is still closed at the 15:55 flatten and the report is written.

Flip it with `python run.py off "why"` / `python run.py on`, or from the GitHub app: Actions -> "Off switch" -> Run
workflow. Only the owner flips it. Agents (the research desk, Claude) never do - see CLAUDE.md.
It is separate from the kill switch (state/halt.json), which trips by itself on losses and is never edited by agents.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .data import ROOT

FILE = ROOT / "state" / "off_switch.json"


def status(path=None):
    """The switch's record if it is OFF, else None. A broken file counts as OFF (fail safe)."""
    p = path or FILE
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {"off": True, "since": "?", "reason": "state/off_switch.json is unreadable - treated as OFF", "by": "?"}
    return d if d.get("off", True) else None


def set_off(reason: str, by: str = "owner", path=None):
    p = path or FILE
    rec = {"off": True, "since": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "reason": reason or "no reason given", "by": by}
    p.write_text(json.dumps(rec, indent=1))
    return rec


def set_on(path=None):
    """Write an explicit ON record instead of deleting the file: tools/save.sh only commits paths that exist,
    so a deleted file would never reach GitHub and the bots would stay off."""
    p = path or FILE
    rec = {"off": False, "since": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    p.write_text(json.dumps(rec, indent=1))
    return rec


def describe(d) -> str:
    return f"the owner's off switch is on (since {d.get('since', '?')}: {d.get('reason', '')})"
