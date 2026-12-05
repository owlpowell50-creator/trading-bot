"""
bot/news/store.py - where the agent keeps what it knows (state/news/, saved to the repo by the workflow).

  events.json        canonical events, one per stable ID; every article about the event is linked to it (no duplicate
                     notes for syndicated headlines); revisions are appended to the event's `versions`, never overwritten
  status.json        last refresh, provider status, counts (sources processed, duplicates removed)
  catalysts.json     upcoming scheduled releases and today's company news for the day trader and FB41
  risk_feed.json     events that touch what the bots actually hold, for the portfolio risk agent (FB42)
  thesis_evidence.jsonl  news recorded against the long-term bot's thesis (context; the thesis is never changed here)
  assessments.jsonl  hash-chained research memory: each scenario as made, and later outcomes (bot/news/memory.py)
LOW-materiality events are kept 14 days, then dropped; MEDIUM and HIGH events are kept.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "state" / "news"
EVENTS = DIR / "events.json"
STATUS = DIR / "status.json"
CATALYSTS = DIR / "catalysts.json"
RISK_FEED = DIR / "risk_feed.json"
THESIS = DIR / "thesis_evidence.jsonl"
KEEP_LOW_DAYS = 14


def load(path: Path, default):
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return default


def save(path: Path, data) -> None:
    """Atomic write: a reader (or a crash) never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str))
    os.replace(tmp, path)


def events() -> dict:
    return load(EVENTS, {"events": {}})["events"]


def save_events(ev: dict) -> None:
    save(EVENTS, {"note": "canonical events of the market intelligence agent (Financial Brain 43.0)", "events": ev})


def prune(ev: dict, now: datetime) -> int:
    cut = (now - timedelta(days=KEEP_LOW_DAYS)).isoformat()
    drop = [k for k, e in ev.items() if e.get("materiality") in ("LOW", "INSUFFICIENT EVIDENCE") and e["first_published"] < cut]
    for k in drop:
        del ev[k]
    return len(drop)


def revise(e: dict, field: str, new, reason: str, now: str) -> bool:
    """Change a field of an event only with a recorded reason; the earlier value stays in `versions`."""
    old = e.get(field)
    if old == new:
        return False
    e.setdefault("versions", []).append({"at": now, "field": field, "was": old, "now": new, "reason": reason})
    e[field] = new
    return True


def append_jsonl(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)
