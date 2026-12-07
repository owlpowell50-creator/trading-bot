"""
The versioned hypothesis and research-agenda registry (Phases 6, 7, 8, 17): one append-only, hash-chained JSONL file.
Nothing is edited or deleted; a correction is a new event. The current state of every hypothesis and agenda item is
rebuilt from the events, so each item's full history (who changed what, when and why) is the version history.

Hypothesis lifecycle (allowed moves only):
  DISCOVERED -> RESEARCHING -> EVIDENCE INCOMPLETE | PLAUSIBLE BUT UNTESTED | CHALLENGED | FALSIFIED | ARCHIVED
  PLAUSIBLE BUT UNTESTED -> READY FOR FORMAL TESTING | CHALLENGED | FALSIFIED | ARCHIVED
  READY FOR FORMAL TESTING -> VALIDATED FOR A SPECIFIC CONTEXT (only with a BOT 3 validation record) | FALSIFIED | CHALLENGED
No status says "profitable": a strategy's value is BOT 3's validation, not a label here.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "state" / "fb71" / "registry.jsonl"

STATUSES = ["DISCOVERED", "RESEARCHING", "EVIDENCE INCOMPLETE", "PLAUSIBLE BUT UNTESTED", "READY FOR FORMAL TESTING", "CHALLENGED",
            "FALSIFIED", "ARCHIVED", "VALIDATED FOR A SPECIFIC CONTEXT", "MERGED"]
MOVES = {
    "DISCOVERED": {"RESEARCHING", "ARCHIVED", "MERGED"},
    "RESEARCHING": {"EVIDENCE INCOMPLETE", "PLAUSIBLE BUT UNTESTED", "CHALLENGED", "FALSIFIED", "ARCHIVED", "MERGED"},
    "EVIDENCE INCOMPLETE": {"RESEARCHING", "ARCHIVED", "MERGED"},
    "PLAUSIBLE BUT UNTESTED": {"RESEARCHING", "READY FOR FORMAL TESTING", "CHALLENGED", "FALSIFIED", "ARCHIVED", "MERGED"},
    "READY FOR FORMAL TESTING": {"VALIDATED FOR A SPECIFIC CONTEXT", "FALSIFIED", "CHALLENGED", "ARCHIVED"},
    "CHALLENGED": {"RESEARCHING", "FALSIFIED", "ARCHIVED", "PLAUSIBLE BUT UNTESTED"},
    "FALSIFIED": {"ARCHIVED"},
    "ARCHIVED": {"RESEARCHING"},
    "VALIDATED FOR A SPECIFIC CONTEXT": {"CHALLENGED", "FALSIFIED"},
    "MERGED": set(),
}
AGENDA = ["PROPOSED", "APPROVED", "NEEDS PERMISSION", "IN PROGRESS", "DONE", "BLOCKED", "DEFERRED"]
BANNED = re.compile(r"\bprofitable\b|\bapproved strategy\b|\bguaranteed\b", re.I)


def _h(d: dict) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


class Registry:
    def __init__(self, path: Path = DEFAULT, clock=None):
        self.path = Path(path)
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self.events = []
        if self.path.exists():
            self.events = [json.loads(l) for l in self.path.read_text().splitlines() if l.strip()]

    # ---------------------------------------------------------------- writing
    def append(self, typ: str, key: str, data: dict) -> dict:
        if BANNED.search(json.dumps(data)):
            raise ValueError(f"{key}: a research record may not call anything profitable or approved")
        prev = self.events[-1]["hash"] if self.events else "GENESIS"
        ev = {"seq": len(self.events) + 1, "at": self.clock(), "type": typ, "key": key, "data": data, "prev": prev}
        ev["hash"] = _h(ev)
        self.events.append(ev)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as fh:
            fh.write(json.dumps(ev, separators=(",", ":"), default=str) + "\n")
        return ev

    def next_id(self, prefix: str) -> str:
        n = sum(1 for e in self.events if e["type"] in ("HYP_CREATE", "AGENDA_ADD", "INVESTIGATION") and e["key"].startswith(prefix))
        return f"{prefix}-{n + 1:04d}"

    def create_hypothesis(self, h: dict, reason: str) -> str:
        hid = self.next_id("H71")
        self.append("HYP_CREATE", hid, {"hypothesis": h, "status": "DISCOVERED", "reason": reason})
        return hid

    def move(self, hid: str, to: str, reason: str, evidence: list = None, bot3_validation_ref: str = None):
        cur = self.hypotheses()[hid]["status"]
        if to not in MOVES.get(cur, set()):
            raise ValueError(f"{hid}: {cur} -> {to} is not an allowed move")
        if to == "VALIDATED FOR A SPECIFIC CONTEXT" and not bot3_validation_ref:
            raise PermissionError(f"{hid}: validation needs a BOT 3 validation record")
        self.append("HYP_MOVE", hid, {"from": cur, "to": to, "reason": reason, "evidence": evidence or [], "bot3_validation_ref": bot3_validation_ref})

    def confidence(self, hid: str, to: str, reason: str, change_kind: str):
        """Confidence is qualitative (LOW / MODERATE / HIGH evidence support). change_kind: 'new evidence' | 'changed interpretation' |
        'corrected historical fact' (a fact correction never rewrites the old record; it is a new event pointing at it)."""
        assert to in ("LOW", "MODERATE", "HIGH") and change_kind in ("new evidence", "changed interpretation", "corrected historical fact")
        cur = self.hypotheses()[hid].get("confidence")
        self.append("CONFIDENCE", hid, {"from": cur, "to": to, "reason": reason, "change_kind": change_kind})

    def merge(self, dup: str, into: str, reason: str):
        self.move(dup, "MERGED", f"duplicate of {into}: {reason}")
        self.append("HYP_MERGE", dup, {"into": into, "reason": reason})

    def agenda_add(self, item: dict) -> str:
        aid = self.next_id("Q71")
        self.append("AGENDA_ADD", aid, item)
        return aid

    def agenda_status(self, aid: str, to: str, reason: str):
        assert to in AGENDA
        self.append("AGENDA_STATUS", aid, {"to": to, "reason": reason})

    # ---------------------------------------------------------------- reading
    def hypotheses(self) -> dict:
        out = {}
        for e in self.events:
            k, d = e["key"], e["data"]
            if e["type"] == "HYP_CREATE":
                out[k] = {"id": k, **d["hypothesis"], "status": d["status"], "created": e["at"], "history": [{"at": e["at"], "to": d["status"], "reason": d["reason"]}],
                          "confidence": None, "confidence_history": []}
            elif e["type"] == "HYP_MOVE" and k in out:
                out[k]["status"] = d["to"]
                out[k]["history"].append({"at": e["at"], "from": d["from"], "to": d["to"], "reason": d["reason"]})
            elif e["type"] == "CONFIDENCE" and k in out:
                out[k]["confidence"] = d["to"]
                out[k]["confidence_history"].append({"at": e["at"], **d})
            elif e["type"] == "HYP_MERGE" and k in out:
                out[k]["merged_into"] = d["into"]
            elif e["type"] == "HYP_UPDATE" and k in out:
                out[k].setdefault("updates", []).append({"at": e["at"], **d})
                for f, v in (d.get("fields") or {}).items():
                    out[k][f] = v
        return out

    def agenda(self) -> dict:
        out = {}
        for e in self.events:
            if e["type"] == "AGENDA_ADD":
                out[e["key"]] = {"id": e["key"], **e["data"], "added": e["at"], "history": []}
            elif e["type"] == "AGENDA_STATUS" and e["key"] in out:
                out[e["key"]]["status"] = e["data"]["to"]
                out[e["key"]]["history"].append({"at": e["at"], **e["data"]})
        return out

    def of_type(self, typ: str) -> list:
        return [e for e in self.events if e["type"] == typ]

    def verify(self) -> dict:
        prev, bad = "GENESIS", []
        for e in self.events:
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["prev"] != prev or _h(body) != e["hash"]:
                bad.append(e["seq"])
            prev = e["hash"]
        return {"events": len(self.events), "intact": not bad, "broken_at": bad[:5]}
