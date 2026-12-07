"""
The two systems the frozen benchmark (tools/fb71/bench.py) compares. Neither adapter is part of the frozen file.

  fb68  the system before FB71: FB68's routed retrieval returns its top five notes. Its answer is the text of those notes,
        and the figures it can be credited with are the rows of FB68 company-note tables (value, concept, accession,
        fiscal year), parsed generously.
  fb71  tools/fb71/qa.answer: mechanisms with computed evidence, competing explanations, missing evidence, follow-ups,
        claims checked against filings, point-in-time history, sector methods, idea critique and hypothesis generation.

    python -m tools.fb71 bench dev          # development items, any number of times
    python -m tools.fb71 bench heldout      # once, at the end; every run is appended to state/fb71/bench_runs.jsonl
"""
from __future__ import annotations

import re
from pathlib import Path

from . import bench as B

ROOT = Path(__file__).resolve().parents[2]
ROW = re.compile(r"^\|\s*[^|]+\|\s*(-?\$?-?[\d,\.]+)\s*(bn|m|k)?[^|]*\|[^|]*\|\s*`(\w+)`\s+(\d{10}-\d{2}-\d{6})")


def _num(v, unit):
    x = float(v.replace("$", "").replace(",", ""))
    return x * {"bn": 1e9, "m": 1e6, "k": 1e3}.get(unit or "", 1)


def _fb68_note(title):
    if not hasattr(_fb68_note, "idx"):
        _fb68_note.idx = {}
        for p in ROOT.rglob("*.md"):
            if ".git" not in p.parts:
                _fb68_note.idx.setdefault(p.stem, p)
    p = _fb68_note.idx.get(title)
    return p.read_text() if p else ""


def answer_fb68(item: dict) -> dict:
    from tools.fb68 import retrieve as R68
    if not hasattr(answer_fb68, "docs"):
        answer_fb68.docs = R68.corpus()
    r = R68.atlas(item["prompt"], answer_fb68.docs, 5)
    titles = [n["note"] for n in r.get("notes", [])][:5]
    text, ev = [], []
    for t in titles:
        body = _fb68_note(t)
        text.append(body[:6000])
        cik = re.search(r"^cik: (\d+)", body, re.M)
        fy = None
        for line in body.splitlines():
            m = re.match(r"## Fiscal year ending (\d{4}-\d{2}-\d{2})", line)
            if m:
                fy = m.group(1)
            mm = ROW.match(line)
            if mm and cik and fy:
                try:
                    ev.append({"cik": int(cik.group(1)), "value": _num(mm.group(1), mm.group(2)), "concept": mm.group(3), "accession": mm.group(4), "period_end": fy})
                except ValueError:
                    pass
    return {"status": "RETRIEVED", "retrieved": titles, "text": "\n".join(text), "evidence": ev}


def answer_fb71(item: dict) -> dict:
    from . import qa
    return qa.answer(item["prompt"])


def run(split: str, systems=("fb68", "fb71")) -> dict:
    fns = {"fb68": answer_fb68, "fb71": answer_fb71}
    return {s: B.run(s, fns[s], split) for s in systems}
