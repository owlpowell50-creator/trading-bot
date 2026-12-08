"""One list of every research idea and one trial count across the repository's registries.

Each research tool keeps its own registry and counts its own trials (54, 29, 37, 51 on 8 Dec 2026), so no one number
says how many things have been tried, which every deflated Sharpe ratio needs. This file reads them all, read-only:

  ledger  state/hypotheses.json            the hypothesis ledger (bot/ledger.py)
  fb40    state/learn/challengers.jsonl    FB40 competitions (n_trials each)
  fb46    state/fb46/lab_registry.jsonl    FB46 strategy lab
  titan   state/titan/experiments.jsonl    PROJECT TITAN experiment lab
  fb70    state/fb70/registry.jsonl        FB70 anomaly ideas
  fb71    state/fb71/registry.jsonl        FB71 hypotheses and mechanism tests
  fb64    state/fb64/registry.jsonl        FB64 historical decision experiments

and writes state/research_index.json. A trial is one test that ran: an idea never tested adds none, a result appended
twice counts once. A registry that is missing or damaged is a named problem and the total is marked incomplete.

  python -m tools.research_index                 write the index and print the count
  python -m tools.research_index check "idea"    earlier ideas like this one, from every registry
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
OUT = "state/research_index.json"
SOURCES = {"ledger": "state/hypotheses.json", "fb40": "state/learn/challengers.jsonl", "fb46": "state/fb46/lab_registry.jsonl",
           "titan": "state/titan/experiments.jsonl", "fb70": "state/fb70/registry.jsonl", "fb71": "state/fb71/registry.jsonl",
           "fb64": "state/fb64/registry.jsonl"}
# one vocabulary: idea (not tested) -> registered (test written down) -> testing -> tested / passed / rejected
STATUS = {"dead": "rejected", "testing": "testing", "alive": "passed",
          "FALSIFIED": "rejected", "REJECTED": "rejected", "RETIRED": "rejected", "SUPPORTED": "passed", "VALIDATED": "passed",
          "ACCEPTED": "passed", "NOT SUPPORTED": "rejected", "INCONCLUSIVE": "tested", "CHALLENGED": "testing",
          "RESEARCHING": "testing", "DISCOVERED": "idea"}
STOP = set("a an the of on in at to for and or with by from is are be it its this that than as into after before over "
           "under per vs versus using use does do when what which".split())


def _entry(source, id_, title, source_status, status, trials, updated) -> dict:
    return {"source": source, "id": id_, "title": str(title or "")[:200], "source_status": source_status, "status": status,
            "trials": trials, "updated": updated}


def _jsonl(root: Path, rel: str, problems: List[str], name: str) -> Optional[list]:
    p = root / rel
    if not p.exists():
        problems.append(f"{name}: {rel} does not exist")
        return None
    rows = []
    for n, line in enumerate(p.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            problems.append(f"{name}: {rel} line {n} is not JSON and was skipped")
    return rows


def _ledger(root, problems):
    try:
        rows = json.loads((root / SOURCES["ledger"]).read_text())["entries"]
    except FileNotFoundError:
        problems.append(f"ledger: {SOURCES['ledger']} does not exist"); return None
    except Exception as e:  # noqa: BLE001
        problems.append(f"ledger: {SOURCES['ledger']} could not be read ({type(e).__name__})"); return None
    return [_entry("ledger", h.get("id"), h.get("idea"), h.get("status"), STATUS.get(h.get("status"), "unknown"), 1, h.get("updated"))
            for h in rows if isinstance(h, dict)]


def _fb40(root, problems):
    rows = _jsonl(root, SOURCES["fb40"], problems, "fb40")
    if rows is None:
        return None
    out = {}
    for r in rows:
        if r.get("kind") == "competition_result":
            d = r.get("data") or {}
            out[r.get("id")] = _entry("fb40", r.get("id"), f"{d.get('bot')}: {d.get('family')}", f"{len(d.get('eligible') or [])} eligible",
                                      "passed" if d.get("eligible") else "rejected", int(d.get("n_trials") or 0), r.get("recorded_at"))
    return list(out.values())


def _bodies(rows):
    return [(r.get("body") or {}, r.get("recorded_at")) for r in rows]


def _fb46(root, problems):
    rows = _jsonl(root, SOURCES["fb46"], problems, "fb46")
    if rows is None:
        return None
    names, out = {}, {}
    for b, at in _bodies(rows):
        if b.get("event") == "pre-registration":
            spec = b.get("spec") or {}
            names[spec.get("id")] = spec.get("name")
            out.setdefault(spec.get("id"), _entry("fb46", spec.get("id"), spec.get("name"), "pre-registered", "registered", 0, at))
        elif b.get("event") == "result":
            v = str(b.get("verdict") or "")
            out[b.get("id")] = _entry("fb46", b.get("id"), names.get(b.get("id")), v[:80],
                                      "rejected" if v.startswith("KEEP THE CHAMPION") else "passed", 1, at)
    return list(out.values())


def _titan(root, problems):
    rows = _jsonl(root, SOURCES["titan"], problems, "titan")
    if rows is None:
        return None
    out = {}
    for b, at in _bodies(rows):
        if b.get("kind") == "protocol":
            out[b.get("id")] = _entry("titan", b.get("id"), (b.get("spec") or {}).get("question"), "protocol", "registered", 0, at)
        elif b.get("kind") == "result" and b.get("id") in out:
            out[b["id"]].update(source_status="result", status="tested", trials=1, updated=at)
        elif b.get("kind") == "result":
            out[b.get("id")] = _entry("titan", b.get("id"), "", "result", "tested", 1, at)
    return list(out.values())


def _fb70(root, problems):
    rows = _jsonl(root, SOURCES["fb70"], problems, "fb70")
    if rows is None:
        return None
    out = {}
    for b, at in _bodies(rows):
        if b.get("idea_id") and b.get("kind") in (None, "idea"):
            out[b["idea_id"]] = _entry("fb70", b["idea_id"], f"{b.get('detector_name')}: {b.get('company_or_market')}", "idea", "idea", 0, at)
        elif b.get("kind") == "status" and b.get("idea_id") in out:
            s = b.get("status")
            out[b["idea_id"]].update(source_status=s, status=STATUS.get(s, "tested"), trials=1, updated=at)
    return list(out.values())


def _fb71(root, problems):
    rows = _jsonl(root, SOURCES["fb71"], problems, "fb71")
    if rows is None:
        return None
    out = {}
    for r in rows:
        t, k, d, at = r.get("type"), r.get("key"), r.get("data") or {}, r.get("at")
        if t == "HYP_MOVE":
            s = d.get("to")
            e = out.setdefault(k, _entry("fb71", k, d.get("title") or "", s, "idea", 0, at))
            e.update(source_status=s, status=STATUS.get(s, "testing"), updated=at)
        elif t == "TEST_REGISTER":
            out[k] = _entry("fb71", k, (d.get("spec") or {}).get("question") or json.dumps(d.get("spec"))[:200], "registered", "registered", 0, at)
        elif t == "TEST_RESULT":
            v = d.get("verdict")
            e = out.setdefault(k, _entry("fb71", k, "", v, "tested", 0, at))
            e.update(source_status=v, status=STATUS.get(v, "tested"), trials=1, updated=at)
    return list(out.values())


def _fb64(root, problems):
    rows = _jsonl(root, SOURCES["fb64"], problems, "fb64")
    if rows is None:
        return None
    return [_entry("fb64", b.get("experiment"), b.get("use_now"), b.get("status"),
                   "tested" if "COMPLETE" in str(b.get("status")) else "testing", 1 if "COMPLETE" in str(b.get("status")) else 0, at)
            for b, at in _bodies(rows) if b.get("kind") == "experiment"]


READERS = {"ledger": _ledger, "fb40": _fb40, "fb46": _fb46, "titan": _titan, "fb70": _fb70, "fb71": _fb71, "fb64": _fb64}


def build(root: Path = ROOT) -> dict:
    root, problems, entries, by_source = Path(root), [], [], {}
    for name, read in READERS.items():
        got = read(root, problems)
        by_source[name] = None if got is None else sum(e["trials"] for e in got)
        entries += got or []
    total = sum(v for v in by_source.values() if v is not None)
    return {"sources": SOURCES, "entries": entries, "problems": problems,
            "trials": {"total": total, "by_source": by_source, "complete": all(v is not None for v in by_source.values()),
                       "rule": "one trial per test that ran; an idea never tested adds none; a result appended twice counts once"},
            "counts": {s: sum(1 for e in entries if e["status"] == s) for s in
                       ("idea", "registered", "testing", "tested", "passed", "rejected", "unknown")}}


def _words(text: str) -> set:
    words = {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", str(text).lower())}
    return {w for w in words if w not in STOP and len(w) > 1}


def check(idea: str, index: dict, threshold: float = 0.25, top: int = 5) -> List[dict]:
    """Earlier entries whose words overlap the idea's (share of the idea's own content words). Rewording does not hide
    a twin as long as the key words survive; common words alone never match."""
    want = _words(idea)
    if len(want) < 2:
        return []
    hits = []
    for e in index["entries"]:
        have = _words(e["title"])
        score = len(want & have) / len(want) if have else 0.0
        if score >= threshold and len(want & have) >= 2:
            hits.append(dict(e, score=round(score, 2)))
    return sorted(hits, key=lambda h: -h["score"])[:top]


def write(index: dict, root: Path = ROOT) -> Path:
    p = Path(root) / OUT
    p.write_text(json.dumps(index, indent=1) + "\n")
    return p


def main(argv: List[str]) -> int:
    ix = build(ROOT)
    if len(argv) > 2 and argv[1] == "check":
        hits = check(" ".join(argv[2:]), ix)
        print("\n".join(f"{h['score']:.2f}  {h['source']} {h['id']} [{h['status']}]  {h['title']}" for h in hits) or "no earlier idea like this")
        return 0
    write(ix, ROOT)
    t = ix["trials"]
    print(f"{len(ix['entries'])} entries; {t['total']} trials{'' if t['complete'] else ' (INCOMPLETE)'}: "
          + ", ".join(f"{k} {v}" for k, v in t["by_source"].items()))
    for p in ix["problems"]:
        print("problem:", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
