"""
core.py - the immutable journal and the append-only registries.

Every line of a log is one JSON record carrying `seq`, `prev` (the previous line's hash) and `hash` (SHA-256 of
the record's canonical JSON without `hash`). Editing, deleting or reordering any earlier line breaks the chain and
`verify()` reports where. Records are never rewritten: a correction is a new `amendment` record that points at the
original (`ref`), and every view shows both. A record id is derived from its source (for example the trade's date,
strategy, symbol and entry time), so feeding the same source twice adds nothing.

A write cut off half-way (a crash mid-line) leaves a torn last line: `load` stops there and `repair()` moves it
aside to <name>.torn.<n> so the next append starts clean. Nothing else is ever deleted.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT

STATE = ROOT / "state" / "learn"
DEMO = STATE / "demo"
COMPANY = ROOT / "Company"
LEARNING = COMPANY / "Learning"
REGISTRY = COMPANY / "_registry"

GENESIS = "0" * 64


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def digest(rec: dict) -> str:
    return hashlib.sha256(canon({k: v for k, v in rec.items() if k != "hash"}).encode()).hexdigest()


class Log:
    """An append-only, hash-chained JSONL file."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._recs = None
        self.torn = None

    # ---- reading -------------------------------------------------------------------------------------------
    def _size(self) -> int:
        try:
            return self.path.stat().st_size
        except OSError:
            return 0

    def load(self) -> list:
        if self._recs is not None:
            return self._recs
        recs, self.torn = [], None
        self._loaded_size = self._size()
        if self.path.exists():
            lines = self.path.read_text(encoding="utf-8").split("\n")
            for i, line in enumerate(lines):
                if not line.strip():
                    continue
                try:
                    recs.append(json.loads(line))
                except json.JSONDecodeError:
                    if i >= len(lines) - 2:          # only the last line can be torn by a crash
                        self.torn = line
                        break
                    raise ValueError(f"{self.path.name}: line {i + 1} is not JSON (not a torn write: it is followed by more records)")
        self._recs = recs
        return recs

    def ids(self) -> set:
        return {r["id"] for r in self.load()}

    def get(self, rid: str):
        return next((r for r in self.load() if r["id"] == rid), None)

    def by_ref(self, rid: str) -> list:
        return [r for r in self.load() if r.get("ref") == rid]

    def head(self) -> str:
        recs = self.load()
        return recs[-1]["hash"] if recs else GENESIS

    # ---- writing -------------------------------------------------------------------------------------------
    def repair(self) -> str | None:
        """Move a torn last line aside (kept, never deleted) so appends can continue."""
        self.load()
        if not self.torn:
            return None
        k = 1
        while (self.path.parent / f"{self.path.name}.torn.{k}").exists():
            k += 1
        aside = self.path.parent / f"{self.path.name}.torn.{k}"
        aside.write_text(self.torn, encoding="utf-8")
        good = "".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in self._recs)
        self.path.write_text(good, encoding="utf-8")
        self.torn = None
        return aside.name

    def append(self, kind: str, rid: str, data: dict, source: str, ref: str | None = None,
               recorded_at: str | None = None) -> tuple[dict, bool]:
        """Append one record. Returns (record, added); an existing id is returned unchanged (idempotent)."""
        recs = self.load()
        if self._size() != getattr(self, "_loaded_size", self._size()):
            # another writer appended since this object read the file: re-read it, so the new record chains to the
            # real last record instead of silently forking the chain (and an id written meanwhile is not doubled)
            self._recs = None
            recs = self.load()
        if self.torn:
            raise RuntimeError(f"{self.path.name} ends in a torn line; run repair() first")
        old = self.get(rid)
        if old is not None:
            return old, False
        rec = {"seq": len(recs) + 1, "id": rid, "kind": kind, "recorded_at": recorded_at or now_utc(),
               "source": source, "ref": ref, "data": data, "prev": self.head()}
        rec["hash"] = digest(rec)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        recs.append(rec)
        self._loaded_size = self._size()
        return rec, True

    def amend(self, ref: str, changes: dict, reason: str, source: str, by: str = "learning system") -> dict:
        """A correction never edits the original: it is a new record pointing at it."""
        if self.get(ref) is None:
            raise KeyError(f"cannot amend {ref}: no such record")
        n = len(self.by_ref(ref)) + 1
        rec, _ = self.append("amendment", f"{ref}~A{n}", {"changes": changes, "reason": reason, "by": by}, source, ref=ref)
        return rec

    # ---- checking ------------------------------------------------------------------------------------------
    def verify(self) -> tuple[bool, list]:
        probs, prev, seen = [], GENESIS, set()
        for i, r in enumerate(self.load(), 1):
            if r.get("seq") != i:
                probs.append(f"line {i}: seq {r.get('seq')} (expected {i}) - a record was removed or reordered")
            if r.get("prev") != prev:
                probs.append(f"line {i} ({r.get('id')}): chain broken - an earlier record was changed or removed")
            if digest(r) != r.get("hash"):
                probs.append(f"line {i} ({r.get('id')}): content does not match its hash - it was edited")
            if r.get("id") in seen:
                probs.append(f"line {i}: duplicate id {r.get('id')}")
            seen.add(r.get("id"))
            prev = r.get("hash")
        if self.torn:
            probs.append("the last line is torn (an interrupted write): run repair()")
        return (not probs), probs

    def view(self, rid: str) -> dict | None:
        """The original record with every amendment applied on top, the original kept under `original`."""
        r = self.get(rid)
        if r is None:
            return None
        data = json.loads(json.dumps(r["data"]))
        amendments = [a for a in self.by_ref(rid) if a["kind"] == "amendment"]
        for a in amendments:
            data.update(a["data"]["changes"])
        return {"id": rid, "kind": r["kind"], "data": data, "original": r["data"],
                "amendments": [{"id": a["id"], "reason": a["data"]["reason"], "at": a["recorded_at"]} for a in amendments]}


def journal(demo: bool = False) -> Log:
    return Log((DEMO if demo else STATE) / "journal.jsonl")


def lessons_log(demo: bool = False) -> Log:
    return Log((DEMO if demo else STATE) / "lessons.jsonl")


def strategies_log(demo: bool = False) -> Log:
    return Log((DEMO if demo else STATE) / "strategies.jsonl")


def holdout_log(demo: bool = False) -> Log:
    return Log((DEMO if demo else STATE) / "holdout.jsonl")


def challengers_log(demo: bool = False) -> Log:
    return Log((DEMO if demo else STATE) / "challengers.jsonl")


# ------------------------------------------------------------------------------------------------ registries
LESSON_STATUSES = ["DISCOVERED", "UNDER INVESTIGATION", "HYPOTHESIS PROPOSED", "BACKTESTED", "OUT-OF-SAMPLE TESTED",
                   "PAPER VALIDATED", "APPROVED", "REJECTED", "SUPERSEDED", "INSUFFICIENT EVIDENCE"]
CATEGORIES = {
    "research": ["incorrect financial data", "outdated information", "wrong security identity", "missing material disclosure",
                 "incorrect calculation", "unsupported assumption"],
    "strategy": ["signal not validated", "incorrect entry condition", "incorrect exit condition", "regime mismatch",
                 "overfitting", "look-ahead bias", "inadequate testing"],
    "risk": ["excessive position size", "excessive concentration", "excessive leverage assumption", "unrecognised volatility",
             "poor downside scenario", "exposure overlap", "risk-limit violation"],
    "execution": ["unfavourable execution assumption", "high spread", "slippage", "illiquidity", "delayed execution",
                  "invalid order sizing", "order outside allowed conditions", "position carried overnight"],
    "process": ["chasing price", "exit against the rules", "parameter change after a loss without evidence", "overtrading",
                "ignored invalidation condition", "repeated rejected hypothesis", "operations"],
    "non-error": ["ordinary randomness", "valid thesis, unfavourable outcome", "unforeseeable event", "insufficient evidence"],
}
SCOPES = ["general", "asset", "strategy", "regime", "horizon"]


def fold_lessons(log: Log) -> dict:
    """Current state of every lesson, folded from its events (create, status, evidence, transfer)."""
    out = {}
    for r in log.load():
        d, lid = r["data"], r["data"].get("lesson")
        if r["kind"] == "lesson":
            out[lid] = dict(d, history=[{"status": d["status"], "at": r["recorded_at"], "why": d.get("why", "created")}],
                            transfers=[], evidence_log=[])
        elif lid in out and r["kind"] == "lesson_status":
            out[lid]["status"] = d["status"]
            out[lid]["history"].append({"status": d["status"], "at": r["recorded_at"], "why": d.get("why", ""),
                                        "approval": d.get("approval")})
            for k in ("validation", "invalidated"):
                if k in d:
                    out[lid][k] = d[k]
        elif lid in out and r["kind"] == "lesson_evidence":
            out[lid]["evidence_log"].append({"at": r["recorded_at"], **{k: v for k, v in d.items() if k != "lesson"}})
            out[lid]["supporting"] = sorted(set(out[lid].get("supporting", [])) | set(d.get("supporting", [])))
        elif lid in out and r["kind"] == "lesson_transfer":
            out[lid]["transfers"].append({"at": r["recorded_at"], **{k: v for k, v in d.items() if k != "lesson"}})
    return out


ALLOWED = {  # status -> statuses it may move to (APPROVED only with an owner approval record)
    "DISCOVERED": {"UNDER INVESTIGATION", "HYPOTHESIS PROPOSED", "INSUFFICIENT EVIDENCE", "REJECTED"},
    "UNDER INVESTIGATION": {"HYPOTHESIS PROPOSED", "BACKTESTED", "INSUFFICIENT EVIDENCE", "REJECTED", "PAPER VALIDATED"},
    "HYPOTHESIS PROPOSED": {"BACKTESTED", "PAPER VALIDATED", "REJECTED", "INSUFFICIENT EVIDENCE", "UNDER INVESTIGATION"},
    "BACKTESTED": {"OUT-OF-SAMPLE TESTED", "REJECTED", "INSUFFICIENT EVIDENCE", "UNDER INVESTIGATION"},
    "OUT-OF-SAMPLE TESTED": {"PAPER VALIDATED", "REJECTED", "INSUFFICIENT EVIDENCE", "APPROVED"},
    "PAPER VALIDATED": {"APPROVED", "REJECTED", "SUPERSEDED", "UNDER INVESTIGATION"},
    "APPROVED": {"SUPERSEDED", "UNDER INVESTIGATION"},
    "INSUFFICIENT EVIDENCE": {"UNDER INVESTIGATION", "HYPOTHESIS PROPOSED", "REJECTED"},
    "REJECTED": {"UNDER INVESTIGATION"},
    "SUPERSEDED": set(),
}


def add_lesson(log: Log, lid: str, **f) -> dict:
    f.setdefault("status", "DISCOVERED")
    if f["status"] not in LESSON_STATUSES:
        raise ValueError(f["status"])
    if f.get("category") and f["category"] not in CATEGORIES:
        raise ValueError(f"unknown category {f['category']}")
    if f["status"] == "APPROVED":
        raise ValueError("a lesson cannot start APPROVED: only the owner approves, after validation")
    rec, _ = log.append("lesson", f"{lid}", dict(f, lesson=lid), f.get("source", "learning system"))
    return rec


def set_status(log: Log, lid: str, status: str, why: str, approval: dict | None = None, **extra) -> dict:
    cur = fold_lessons(log).get(lid)
    if cur is None:
        raise KeyError(lid)
    if status == cur["status"]:
        return {}
    if status not in ALLOWED.get(cur["status"], set()):
        raise ValueError(f"{lid}: {cur['status']} -> {status} is not an allowed step")
    if status == "APPROVED" and not (approval and approval.get("by") == "owner" and approval.get("ref")):
        raise PermissionError(f"{lid}: APPROVED needs the owner's approval with a reference (chat or commit)")
    n = len([h for h in cur["history"]]) + 1
    rec, _ = log.append("lesson_status", f"{lid}~S{n}", dict(lesson=lid, status=status, why=why, approval=approval, **extra),
                        "learning system", ref=lid)
    return rec


def add_evidence(log: Log, lid: str, key: str, **f) -> dict:
    rec, _ = log.append("lesson_evidence", f"{lid}~E-{key}", dict(f, lesson=lid), "learning system", ref=lid)
    return rec


def request_transfer(log: Log, lid: str, target: str, scope_check: str, validated: bool | None, how: str) -> dict:
    """Knowledge sharing is never automatic: a lesson moves to another bot or horizon only with its own test."""
    rec, _ = log.append("lesson_transfer", f"{lid}~T-{target}", dict(lesson=lid, target=target, scope_check=scope_check,
                                                                      validated=validated, how=how), "learning system", ref=lid)
    return rec


def relevant_lessons(log: Log, bot: str | None = None, strategy: str | None = None, symbol: str | None = None,
                     regime: dict | None = None, include_closed: bool = False) -> list:
    """Type A learning: retrieve the lessons that apply to a bot, strategy, symbol and regime. Lessons scoped to
    another horizon are not returned unless a validated transfer exists."""
    out = []
    for lesson in fold_lessons(log).values():
        if not include_closed and lesson["status"] in ("REJECTED", "SUPERSEDED") and not lesson.get("negative_knowledge"):
            continue
        if lesson.get("invalidated"):
            continue
        bots = set(lesson.get("bots") or ([lesson["bot"]] if lesson.get("bot") else []))
        ok_transfer = {t["target"] for t in lesson.get("transfers", []) if t.get("validated")}
        if bot and bots and bot not in bots and "all" not in bots and bot not in ok_transfer:
            continue
        strats = set(lesson.get("strategies") or [])
        if strategy and strats and strategy not in strats and "all" not in strats and strategy not in ok_transfer:
            continue
        syms = set(lesson.get("symbols") or [])
        if symbol and syms and symbol not in syms:
            continue
        reg = lesson.get("regime") or {}
        if regime and reg and any(regime.get(k) not in (None, v) for k, v in reg.items()):
            continue
        out.append(lesson)
    return sorted(out, key=lambda x: x["lesson"])


# ------------------------------------------------------------------------------------------------ strategy versions
def add_version(log: Log, strategy: str, version: str, **f) -> dict:
    """Versions are never overwritten: a new version is a new record with `parent`."""
    vid = f"{strategy}@{version}"
    if log.get(vid) is not None:
        raise ValueError(f"{vid} exists; versions are immutable - add a new version instead")
    f.setdefault("role", "challenger")
    if f["role"] == "champion" and not (f.get("approval") or {}).get("by") == "owner":
        raise PermissionError(f"{vid}: only the owner makes a version the champion")
    rec, _ = log.append("strategy_version", vid, dict(f, strategy=strategy, version=version), f.get("source", "learning system"))
    return rec


def set_role(log: Log, vid: str, role: str, why: str, approval: dict | None = None) -> dict:
    """Promotion and rollback are events; the version records themselves never change."""
    if log.get(vid) is None:
        raise KeyError(vid)
    if role == "champion" and not ((approval or {}).get("by") == "owner" and (approval or {}).get("ref")):
        raise PermissionError(f"{vid}: promotion to champion needs the owner's approval with a reference")
    n = len(log.by_ref(vid)) + 1
    rec, _ = log.append("strategy_role", f"{vid}~R{n}", {"role": role, "why": why, "approval": approval}, "learning system", ref=vid)
    return rec


def versions(log: Log) -> dict:
    out = {}
    for r in log.load():
        if r["kind"] == "strategy_version":
            out[r["id"]] = dict(r["data"], id=r["id"], recorded_at=r["recorded_at"], roles=[])
        elif r["kind"] == "strategy_role" and r["ref"] in out:
            out[r["ref"]]["role"] = r["data"]["role"]
            out[r["ref"]]["roles"].append({"role": r["data"]["role"], "at": r["recorded_at"], "why": r["data"]["why"],
                                           "approval": r["data"].get("approval")})
    return out


def champion(log: Log, strategy_family: str) -> dict | None:
    c = [v for v in versions(log).values() if v.get("family") == strategy_family and v.get("role") == "champion"]
    return sorted(c, key=lambda v: v["recorded_at"])[-1] if c else None


def diff_versions(a: dict, b: dict) -> dict:
    pa, pb = a.get("params") or {}, b.get("params") or {}
    return {k: (pa.get(k), pb.get(k)) for k in sorted(set(pa) | set(pb)) if pa.get(k) != pb.get(k)}
