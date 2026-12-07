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
    if not hasattr(answer_fb68, "docs"):  # the system BEFORE FB71: FB71's own notes are not part of its corpus
        answer_fb68.docs = {k: v for k, v in R68.corpus().items() if not v["path"].startswith("Research/Cognition") and "Financial Brain 71.0" not in k
                            and k not in {"A recovery after a bad year is mostly mean reversion unless a matched control says otherwise",
                                          "A test that silently drops a named company is a broken test", "A hit rate means little without its base rate"}}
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


POST_EVAL = [
    {"item": "C3", "failure": "crash: TypeError (Alphabet listed as GOOG in the panel, so E.company('GOOGL') returned None)",
     "change": "evidence.by_ticker maps every member symbol, both share classes; T4/T9 stop instead of skipping a registered spender; T4 capex growth over spenders reporting in both years",
     "effect": "T4 and T9 corrected and re-run (INV71-0022); verdicts unchanged, figures superseded"},
    {"item": "C4", "failure": "crash: IndexError (XOM is listed under a new CIK with no 10-K in the panel)",
     "change": "the utility-vs-cyclical finder skips companies without history and says so; identity gaps became a queue item (INV71-0023/0024)", "effect": "no crash; XOM named as a data gap"},
    {"item": "F1", "failure": "the idea was not mapped to its mechanism (word overlap diluted by long descriptions)",
     "change": "ideas.from_question matches the prompt's distinctive word stems against the whole mechanism description; memory.recall maps re-worded ideas to a mechanism",
     "effect": "the re-worded idea now maps to H71-0001 (FALSIFIED); not measured on held-out data"},
    {"item": "C2 (passed)", "failure": "none in the score, but the answer listed 'discount rate and multiple compression' (a rising-rate mechanism) for a falling-rate question",
     "change": "library mechanisms can name words that exclude them ('falling rates')", "effect": "the irrelevant mechanism is no longer offered for falling-rate questions"},
    {"item": "none (answer quality)", "failure": "two finders asserted their mechanism whatever the sign or plausibility of the figure: TRV's investment income ROSE 23% while yields fell, and AEP's capex 'rose 765%' because its standard XBRL concept holds only part of its construction spending",
     "change": "the insurer finder labels a rise as a counterexample; the utility capex finder drops companies whose capex is below half their depreciation and says why",
     "effect": "answers that cite these figures no longer misstate them"},
    {"item": "none (generality)", "failure": "the look-ahead rule caught 'next year's earnings will beat' but not 'will report strong earnings next quarter' (word order)",
     "change": "the look-ahead rule looks for a future word and an outcome word anywhere in the idea", "effect": "found by FB71's own unit test, not by the benchmark"},
    {"item": "O2", "failure": "the duplicate check missed the Wiki notes 'Recession lights are context, not trading rules' and 'Macro and crash filters have not beaten the plain momentum rule'",
     "change": "none: left as a known weakness of the originality check (title and body word overlap)", "effect": "still failing"},
]
POST_EVAL_NOTE = ("These changes were made AFTER the single held-out run. The held-out score (FB71 0.84) is the score of the code before them; "
                  "the held-out set is not re-run, so no improvement from these changes is claimed.")


def fingerprint() -> dict:
    """The code that produced a run: git HEAD and a hash of every FB71 and FB68 module (bench.py has its own freeze check)."""
    import hashlib
    import subprocess
    h = hashlib.sha256()
    for p in sorted(list((ROOT / "tools" / "fb71").glob("*.py")) + list((ROOT / "tools" / "fb68").glob("*.py"))):
        if p.name != "bench.py":
            h.update(p.name.encode() + p.read_bytes())
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "tools/fb71", "tools/fb68"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    return {"git_head": head, "uncommitted_code_changes": dirty, "code_sha256": h.hexdigest()[:16]}


def run(split: str, systems=("fb68", "fb71")) -> dict:
    import json
    from datetime import datetime, timezone
    if split == "heldout":
        prior = [json.loads(l) for l in B.RUNS.read_text().splitlines()] if B.RUNS.exists() else []
        done = {r["system"] for r in prior if r["split"] == "heldout"}
        if done & set(systems):
            raise SystemExit(f"the held-out set was already run for {sorted(done & set(systems))}: it runs once; see state/fb71/bench_runs.jsonl")
    fp = fingerprint()
    fns = {"fb68": answer_fb68, "fb71": answer_fb71}
    out = {s: B.run(s, fns[s], split) for s in systems}
    with (ROOT / "state" / "fb71" / "bench_code.jsonl").open("a") as fh:
        for s, r in out.items():
            fh.write(json.dumps({"at": r["at"], "system": s, "split": split, **fp}) + "\n")
    return out
