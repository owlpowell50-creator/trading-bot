"""
Long-term research memory (Phase 8). The Brain learns by remembering what it investigated, not by changing model weights.

Each completed investigation is written once to state/fb71/investigations/<id>.json and never rewritten; a later
correction is a new investigation that names the one it supersedes, and says whether the INTERPRETATION changed or a
historical FACT was corrected. Hypotheses carry their confidence history in the registry.

recall(text, signature) brings back, before any new idea is pursued:
  * earlier FB71 hypotheses with the same mechanism signature or similar wording, with their status (FALSIFIED / MERGED first);
  * earlier investigations on the same mechanism;
  * the Brain's recorded failures outside FB71: FB68 lessons, Wiki notes about failed rules, the owner's hypothesis ledger.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INV = ROOT / "state" / "fb71" / "investigations"
FIELDS = ["question", "original_hypothesis", "reasoning_chain", "sources", "verified_facts", "assumptions", "counterarguments",
          "conclusion", "test_outcomes", "mistakes", "lessons", "future_questions"]
STOP = set("a an the of to in on for and or is are was were be by with as at from that this it its their than then into when which who what why how "
           "does do can could would should may might not no more less most".split())


def tokens(t: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z0-9\-]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def jaccard(a: str, b: str) -> float:
    x, y = tokens(a), tokens(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def save(inv_id: str, rec: dict, inv_dir: Path = INV) -> Path:
    inv_dir.mkdir(parents=True, exist_ok=True)
    p = inv_dir / f"{inv_id}.json"
    if p.exists():
        raise FileExistsError(f"{inv_id} is already recorded; a correction is a new investigation with 'supersedes'")
    missing = [f for f in FIELDS if f not in rec]
    if missing:
        raise ValueError(f"{inv_id}: memory record lacks {missing}")
    p.write_text(json.dumps(rec, indent=1, default=str) + "\n")
    return p


def load_all(inv_dir: Path = INV) -> list:
    return [json.loads(p.read_text()) for p in sorted(inv_dir.glob("INV71-*.json"))] if inv_dir.exists() else []


_FAIL_NOTES = None


def failure_notes() -> list:
    """Notes that record a failed or rejected idea (title and first lines), from Wiki and FB68 research."""
    global _FAIL_NOTES
    if _FAIL_NOTES is None:
        rx = re.compile(r"(have not beaten|not trading rules|will do worse|does not|did not|no validated edge|failed|is the first evidence against|cannot tell|trailed)", re.I)
        out = []
        for d in ("Wiki", "Research/Methods", "Research/Lessons"):
            for p in (ROOT / d).glob("*.md"):
                if rx.search(p.stem):
                    body = p.read_text()[:1500]
                    out.append({"title": p.stem, "path": str(p.relative_to(ROOT)), "text": p.stem + " " + body})
        _FAIL_NOTES = out
    return _FAIL_NOTES


def recall(text: str, signature: str = None, registry=None, inv_dir: Path = INV, k: int = 5) -> dict:
    mapped = None
    if signature is None:  # re-worded ideas: map the text to a catalogue mechanism and recall by its signature too
        from . import ideas as I
        m = I.from_question(text)
        if m:
            signature, mapped = I.signature(m), m["key"]
    hyps, invs = [], []
    if registry is not None:
        for h in registry.hypotheses().values():
            s = jaccard(text, h.get("economic_mechanism", "") + " " + h.get("title", ""))
            if (signature and h.get("signature") == signature) or s >= 0.25:
                hyps.append({"id": h["id"], "title": h.get("title"), "status": h["status"], "similarity": round(s, 2),
                             "same_signature": bool(signature and h.get("signature") == signature)})
    for r in load_all(inv_dir):
        s = jaccard(text, r.get("question", "") + " " + str(r.get("original_hypothesis", "")))
        if (signature and r.get("signature") == signature) or s >= 0.25:
            invs.append({"id": r["id"], "question": r["question"], "conclusion": r["conclusion"], "similarity": round(s, 2)})
    fails = sorted(({"title": n["title"], "path": n["path"], "similarity": round(jaccard(text, n["text"]), 2)} for n in failure_notes()),
                   key=lambda x: -x["similarity"])
    fails = [f for f in fails if f["similarity"] >= 0.04][:k]
    led = ledger_matches(text, k)
    order = {"FALSIFIED": 0, "MERGED": 1, "CHALLENGED": 2}
    hyps.sort(key=lambda h: (order.get(h["status"], 3), -h["similarity"]))
    return {"mapped_mechanism": mapped, "prior_hypotheses": hyps[:k], "prior_investigations": sorted(invs, key=lambda x: -x["similarity"])[:k],
            "recorded_failures": fails, "owner_ledger_check": led}


def ledger_matches(text: str, k: int = 5, floor: float = 0.12) -> list:
    """The owner's hypothesis ledger (state/hypotheses.json, read only): entries whose idea and verdict resemble the text."""
    p = ROOT / "state" / "hypotheses.json"
    if not p.exists():
        return []
    out = []
    for e in json.loads(p.read_text()).get("entries", []):
        s = jaccard(text, e.get("idea", ""))
        if s >= floor:
            out.append({"id": e.get("id"), "idea": e.get("idea"), "status": e.get("status"), "why": (e.get("why") or "")[:200], "similarity": round(s, 2)})
    return sorted(out, key=lambda x: -x["similarity"])[:k]
