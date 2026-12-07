"""
memory.py - strategy intelligence memory: before a new idea is critiqued, look up what the repository already knows
about it: the hypothesis ledger (state/hypotheses.json: dead ideas cannot be re-tested), BOT 2's FB68 lessons
(state/fb68/lessons.json), the Wiki's evergreen notes, earlier FB72 registry records (failures and lessons) and the
FB63.1 lessons. Retrieval is keyword overlap on titles and texts: transparent and reproducible, no model call.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import ideas as I

ROOT = Path(__file__).resolve().parents[2]
STOP = set("a an the of and or in on for with to by from at as is are its it their this that be not no without under over "
           "into than then more most less after before when while which who what how why firms firm stocks stock companies "
           "company market price prices".split())


def words(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 2 and w not in STOP}


def _score(a: set, b: set) -> float:
    return len(a & b) / max(1, min(len(a), len(b))) if a and b else 0.0


def sources() -> list:
    out = []
    p = ROOT / "state" / "hypotheses.json"
    if p.exists():
        for e in json.loads(p.read_text()).get("entries", []):
            out.append({"source": "ledger", "id": e["id"], "title": e["idea"], "status": e.get("status"), "text": f"{e['idea']} {e.get('why', '')}"})
    p = ROOT / "state" / "fb68" / "lessons.json"
    if p.exists():
        for i, e in enumerate(json.loads(p.read_text()).get("lessons", [])):
            out.append({"source": "FB68 lesson (BOT 2)", "id": f"FB68-L{i + 1}", "title": e["title"], "status": e.get("level"), "text": e["title"]})
    for f in sorted((ROOT / "Wiki").glob("*.md")):
        out.append({"source": "Wiki", "id": f.stem, "title": f.stem, "status": None, "text": f.stem + " " + f.read_text(errors="ignore")[:1500]})
    p = ROOT / "data" / "fb631" / "results" / "lessons.json"
    if p.exists():
        d = json.loads(p.read_text())
        for i, e in enumerate(d.get("lessons", d) if isinstance(d, dict) else d):
            t = e.get("lesson") or e.get("title") or json.dumps(e)[:200]
            out.append({"source": "FB63.1 lesson (BOT 3)", "id": f"FB631-L{i + 1}", "title": t[:160], "status": e.get("level"), "text": t})
    from . import registry as RG
    for r in RG.load():
        if r["kind"] in ("failure_analysis", "lesson"):
            b = r["body"]
            out.append({"source": "FB72 registry", "id": f"seq {r['seq']}", "title": b.get("title") or b.get("hypothesis"),
                        "status": r["kind"], "text": json.dumps(b)[:1500]})
    return out


def lookup(card: dict, k: int = 4, src: list | None = None) -> dict:
    src = src if src is not None else sources()
    q = words(" ".join([card["title"], card["opportunity"], card["mechanism"], " ".join(card.get("known_overlap") or [])]))
    hits = []
    for s in src:
        sc = _score(q, words(s["title"])) * 0.6 + _score(q, words(s["text"])) * 0.4
        if sc > 0.15:
            hits.append((round(sc, 3), s))
    for ref in re.findall(r"H-\d{3}", " ".join(card.get("known_overlap") or [])):      # cited ledger entries come first
        for s in src:
            if s["source"] == "ledger" and s["id"] == ref:
                hits.append((1.0, s))
    seen, uniq = set(), []
    for sc, s in sorted(hits, key=lambda x: -x[0]):
        if (s["source"], s["id"]) not in seen:
            seen.add((s["source"], s["id"]))
            uniq.append((sc, s))
    hits = uniq
    from bot import ledger
    ok, entry = ledger.check(card["title"])
    return {"hypothesis": card["id"], "ledger_may_test": ok, "ledger_entry": (entry or {}).get("id"),
            "matches": [{"score": sc, "source": s["source"], "id": s["id"], "title": s["title"][:160], "status": s["status"]} for sc, s in hits[:k]],
            "method": "keyword overlap on titles (60%) and texts (40%); threshold 0.15"}


def all_lookups() -> list:
    src = sources()
    return [lookup(c, src=src) for c in I.CARDS]
