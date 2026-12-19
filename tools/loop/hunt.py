"""The strategy hunt (owner request 12 Dec 2026): score and shortlist the catalogue, track each strategy's stage in the
pipeline, log every source checked, and watch arXiv q-fin for new papers. Research only; proposes, never trades.

Shortlist score (higher first), only over entries that are not out of scope and not already tested elsewhere:
  evidence grade    A 8, B 6, C 4, D 0  (twice the grade's weight: evidence first, as the owner listed it)
  data              in the repository or fetched 3; free but not stored 1; paid or none 0
  account fit       fits the limits 2; fits capped (single ETF at 80%) 1; does not fit 0
  cost robustness   low turnover 2; medium 1; high 0
  novelty           no overlap with a tested or dead idea 2; overlaps something tested 0; else 1
Ties: grade, then id. The weights are written down before any of the shortlist was tested (12 Dec 2026), so the
shortlist cannot have been picked on results.

Stages: catalogued -> blocked (data or tooling missing) / out of scope / already tested elsewhere -> shortlisted ->
coded -> tested: dead | survivor (a paper candidate for Claude 3 and the Auditor) -> promoted (only by the owner).

Sources log: state/loop/hunt_sources.jsonl (hash chain, tools/fb46/common.py): one record per source checked, with
what it gave. The arXiv watcher appends new q-fin papers' ids, titles and a keyword family tag to
state/loop/arxiv_seen.jsonl (connected under the owner's grant GRANT-0003, 13 Dec 2026); nothing is catalogued from a title alone: a
paper becomes an entry only after someone reads it and writes the entry here.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from tools.fb46 import common as _chain

from . import library
from .catalogue import FAMILIES, GRADES

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "state" / "loop" / "hunt_sources.jsonl"
ARXIV_SEEN = ROOT / "state" / "loop" / "arxiv_seen.jsonl"
SHORTLIST_N = 20
GRADE_PTS = {"A": 8, "B": 6, "C": 4, "D": 0}


def _excluded(e: dict) -> Optional[str]:
    st = e.get("status", "")
    if st.startswith("out of scope"):
        return "out of scope"
    if st.startswith("already tested"):
        return "already tested"
    if e.get("account") == "neither" or str(e.get("limits_fit", "")).startswith("does NOT fit"):
        return "does not fit the accounts"
    return None


def score(e: dict) -> Dict[str, int]:
    df = str(e.get("data_free", ""))
    data = 3 if df.startswith("yes") else (1 if df.startswith(("free", "partly")) else 0)
    lf = str(e.get("limits_fit", ""))
    fit = 0 if lf.startswith("does NOT") else (1 if "capped" in lf else 2)
    cost = {"low": 2, "medium": 1}.get(e.get("turnover"), 0)
    ov = " ".join(e.get("overlap") or []).lower()
    nov = 0 if ("dead" in ov or "tested" in ov) else (1 if ov else 2)
    parts = {"grade": GRADE_PTS.get(e.get("grade"), 0), "data": data, "fit": fit, "cost": cost, "novelty": nov}
    parts["total"] = sum(parts.values())
    return parts


def ranked(entries: Optional[List[dict]] = None) -> List[dict]:
    entries = entries if entries is not None else library.full()
    rows = []
    for e in entries:
        if _excluded(e):
            continue
        s = score(e)
        rows.append({"id": e["id"], "name": e["name"], "family": e["family"], "grade": e["grade"], "score": s,
                     "module": e.get("module"), "status": e.get("status"), "why": _why(e, s)})
    rows.sort(key=lambda r: (-r["score"]["total"], GRADES.index(r["grade"]), r["id"]))
    return rows


def shortlist(n: int = SHORTLIST_N, entries: Optional[List[dict]] = None) -> List[dict]:
    return ranked(entries)[:n]


def _why(e: dict, s: dict) -> str:
    bits = [f"grade {e['grade']} ({e.get('grade_why', '')[:90]})"]
    bits.append({3: "data in hand", 1: "data free but not stored yet", 0: "data not free"}[s["data"]])
    bits.append({2: "low turnover", 1: "medium turnover", 0: "high turnover"}[s["cost"]])
    if s["novelty"] == 0:
        bits.append("overlaps a tested idea")
    return "; ".join(bits)


def _loop_status(con: Optional[sqlite3.Connection]) -> Dict[str, dict]:
    """module -> latest loop result {version, status, verdict}."""
    out: Dict[str, dict] = {}
    if con is None:
        return out
    try:
        rows = con.execute("SELECT family, version, status, verdict FROM experiments WHERE source='loop'").fetchall()
    except sqlite3.Error:
        return out
    for fam, ver, st, vd in rows:
        m = str(fam).split(":", 1)[-1]
        if m not in out or (ver or 0) >= out[m]["version"]:
            out[m] = {"version": ver or 0, "status": st, "verdict": vd}
    return out


def stage(e: dict, short_ids: set, loop: Dict[str, dict]) -> str:
    m = e.get("module")
    if m and m in loop:
        st = loop[m]
        if st["status"] == "alive" or st["verdict"] == "pass":
            return "survivor: paper candidate for Claude 3 and the Auditor"
        return f"tested: {st['status']} (v{st['version']})"
    ex = _excluded(e)
    if ex:
        return ex
    stt = e.get("status", "")
    if stt.startswith("blocked"):
        return "shortlisted, blocked" if e["id"] in short_ids else "blocked"
    if m:
        return "coded, queued"
    return "shortlisted" if e["id"] in short_ids else "catalogued"


def table(con: Optional[sqlite3.Connection] = None) -> List[dict]:
    entries = library.full()
    sl = shortlist(entries=entries)
    ids = {r["id"] for r in sl}
    rank = {r["id"]: i + 1 for i, r in enumerate(sl)}
    loop = _loop_status(con)
    out = []
    for e in entries:
        out.append({"id": e["id"], "name": e["name"], "family": e["family"], "grade": e["grade"],
                    "account": e.get("account"), "stage": stage(e, ids, loop), "rank": rank.get(e["id"]),
                    "score": score(e)["total"], "module": e.get("module"), "status": e.get("status"),
                    "grade_why": e.get("grade_why")})
    out.sort(key=lambda r: (r["rank"] or 999, GRADES.index(r["grade"]), r["id"]))
    return out


def counts(con: Optional[sqlite3.Connection] = None) -> dict:
    t = table(con)
    src = sources()
    fam = {f: {g: 0 for g in GRADES} for f in FAMILIES}
    for r in t:
        fam[r["family"]][r["grade"]] += 1
    tested = [r for r in t if r["stage"].startswith(("tested", "survivor"))]
    return {"sources_checked": len(src), "ideas_found": sum(int(s.get("ideas", 0)) for s in src),
            "catalogued": len(t), "shortlisted": sum(1 for r in t if r["rank"]),
            "tested": len(tested), "survivors": sum(1 for r in t if r["stage"].startswith("survivor")),
            "promoted": 0, "by_family_grade": fam,
            "arxiv_seen": len(_chain.chain_read(ARXIV_SEEN)) if ARXIV_SEEN.exists() else 0}


# ------------------------------------------------------------------------------------------------- the sources log
def log_source(name: str, kind: str, ref: str, what: str, ideas: int, path: Path = SOURCES) -> dict:
    """One source checked: its name, kind (academic, replication, collection, book, code, market structure, forum),
    a citation or identifier (no copied text), what it gave us and how many ideas it yielded."""
    return _chain.chain_append(Path(path), {"name": name, "kind": kind, "ref": ref, "what": what, "ideas": int(ideas)})


def sources(path: Path = SOURCES) -> List[dict]:
    return [r["body"] for r in _chain.chain_read(Path(path))]


# ------------------------------------------------------------------------------------------------- arXiv watcher
ARXIV_CATS = ("q-fin.TR", "q-fin.PM", "q-fin.ST")
KEYWORDS = {
    "momentum": r"momentum|winners|trend-?follow", "mean reversion": r"revers|mean.?revert|pairs trad|stat(istical)? arb",
    "trend": r"\btrend|moving average|breakout", "carry": r"\bcarry|term structure|roll yield",
    "value": r"\bvalue\b|book-to-market|valuation|quality|profitab", "volatility": r"volatil|\bvix\b|variance",
    "event-driven": r"earnings|announcement|fomc|insider|merger|index (inclusion|rebalanc)",
    "calendar": r"seasonal|calendar|month|holiday|weekday", "intraday": r"intraday|high.?frequency|order book|auction|close",
}
STRATEGY_HINT = r"strateg|anomal|predict|return|portfolio|factor|signal|trading rule|alpha"


def tag(title: str) -> Optional[str]:
    t = title.lower()
    if not re.search(STRATEGY_HINT, t):
        return None
    for fam, rx in KEYWORDS.items():
        if re.search(rx, t):
            return fam
    return "other"


def parse_arxiv_atom(xml: str) -> List[dict]:
    """(id, title, primary category) from an arXiv API Atom feed. Abstracts are not stored (our summaries only)."""
    out = []
    for entry in re.findall(r"<entry>(.*?)</entry>", xml, flags=re.S):
        i = re.search(r"<id>\s*https?://arxiv\.org/abs/([^<\s]+)\s*</id>", entry)
        t = re.search(r"<title>(.*?)</title>", entry, flags=re.S)
        c = re.search(r'<arxiv:primary_category[^>]*term="([^"]+)"', entry)
        if i and t:
            title = re.sub(r"\s+", " ", t.group(1)).strip()
            out.append({"arxiv": re.sub(r"v\d+$", "", i.group(1)), "title": title,
                        "category": c.group(1) if c else None})
    return out


def record_arxiv(papers: List[dict], path: Path = ARXIV_SEEN) -> dict:
    seen = {r["body"]["arxiv"] for r in _chain.chain_read(Path(path))} if Path(path).exists() else set()
    new = [p for p in papers if p["arxiv"] not in seen]
    flagged = 0
    for p in new:
        fam = tag(p["title"])
        flagged += fam is not None
        _chain.chain_append(Path(path), dict(p, family_tag=fam, to_read=fam is not None))
    return {"fetched": len(papers), "new": len(new), "flagged_to_read": flagged}


def fetch_arxiv(max_results: int = 200) -> List[dict]:  # pragma: no cover - network, GitHub Actions only
    """New q-fin papers from arXiv's public API (ids, titles, categories only; free, no account, no key).
    Connected under the owner's grant GRANT-0003 (CONNECT_EXTERNAL_SERVICE, host export.arxiv.org, 13 Dec 2026)."""
    import ssl
    import urllib.request
    from bot.reality import approvals as AP
    if not AP.valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": "export.arxiv.org"}):
        raise PermissionError("arXiv watcher not connected: no valid CONNECT_EXTERNAL_SERVICE grant for export.arxiv.org")
    q = "+OR+".join(f"cat:{c}" for c in ARXIV_CATS)
    url = (f"https://export.arxiv.org/api/query?search_query={q}&sortBy=submittedDate&sortOrder=descending"
           f"&max_results={int(max_results)}")
    import time
    import urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": "trading-bot-research-loop"})
    for attempt in range(4):              # arXiv answers 429/503 when busy; wait as asked (Retry-After), then try again
        try:
            with urllib.request.urlopen(req, timeout=60, context=ssl.create_default_context()) as r:
                return parse_arxiv_atom(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == 3:
                raise
            wait = e.headers.get("Retry-After") if e.headers else None
            time.sleep(min(int(wait) if wait and str(wait).isdigit() else 15 * (attempt + 1), 120))


def watch() -> dict:  # pragma: no cover - network
    """One watcher run: fetch, record new papers (title-tagged ones flagged to read), log the source check."""
    res = record_arxiv(fetch_arxiv())
    log_source("arXiv q-fin.TR/PM/ST new submissions (scheduled watcher)", "academic", "export.arxiv.org API",
               f"{res['fetched']} fetched, {res['new']} new, {res['flagged_to_read']} flagged to read by title",
               res["flagged_to_read"])
    return res


def verify() -> dict:
    out = {}
    for name, p in (("sources", SOURCES), ("arxiv", ARXIV_SEEN)):
        ok, msg = _chain.chain_verify(p) if p.exists() else (True, "no log yet")
        out[name] = {"ok": bool(ok), "detail": msg}
    return out


# ------------------------------------------------------------------------------------------------- frozen shortlist
SHORTLIST_FILE = ROOT / "state" / "loop" / "hunt_shortlist.json"


def freeze(path: Path = SHORTLIST_FILE, log: Optional[Path] = None) -> dict:
    """Write the shortlist before any of it is tested, and put its hash in the experiment log (hash chain), so the
    pick cannot be redone after seeing results. Refuses to overwrite an existing frozen list."""
    import hashlib
    from datetime import datetime, timezone
    from . import memory as M
    if Path(path).exists():
        raise FileExistsError(f"{path} is frozen; a new shortlist is a new file with a new date")
    sl = shortlist()
    body = {"frozen_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "n": len(sl),
            "rule": "score = grade (A8 B6 C4 D0) + data (3/1/0) + account fit (2/1/0) + cost (2/1/0) + novelty (2/1/0); "
                    "entries out of scope or already tested excluded (tools/loop/hunt.py)",
            "shortlist": [{"rank": i + 1, "id": r["id"], "module": r["module"], "grade": r["grade"],
                           "score": r["score"], "why": r["why"]} for i, r in enumerate(sl)]}
    txt = json.dumps(body, indent=1, sort_keys=True)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(txt + "\n")
    M.append("hunt_shortlist", {"file": str(Path(path).relative_to(ROOT)), "sha256": hashlib.sha256(txt.encode()).hexdigest(),
                                "ids": [r["id"] for r in sl]}, **({"path": log} if log else {}))
    return body


def frozen(path: Path = SHORTLIST_FILE) -> Optional[dict]:
    return json.loads(Path(path).read_text()) if Path(path).exists() else None


# ------------------------------------------------------------------------------------------------- the vault note
NOTE = ROOT / "Research Loop" / "Strategy Library.md"


def _cite(src) -> str:
    if not src:
        return "–"
    bits = [src.get("authors") or "", f"({src['year']})" if src.get("year") else "", f"\"{src.get('title')}\"",
            src.get("where") or "", src.get("pages") or "", src.get("url") or ""]
    return ", ".join(b for b in bits if b)


def note(con: Optional[sqlite3.Connection] = None, path: Path = NOTE) -> Path:
    """Research Loop/Strategy Library.md: the whole catalogue, generated (never edit by hand)."""
    entries = {e["id"]: e for e in library.full()}
    t = table(con)
    c = counts(con)
    fz = frozen() or {}
    L = ["---", "categories:", '  - "[[Research]]"', "tags: [research-loop, strategy-hunt]",
         f"generated: {fz.get('frozen_at', '')[:10] or 'unknown'}", "---", "", "# Strategy library", "",
         "> [!info] Generated by `python -m tools.loop hunt note` from tools/loop/catalogue.py and the experiment memory. "
         "Never edit by hand. Research only: nothing here trades or changes a bot.", "",
         f"Sources checked **{c['sources_checked']}** · ideas found **{c['ideas_found']}** · catalogued **{c['catalogued']}** · "
         f"shortlisted **{c['shortlisted']}** · tested **{c['tested']}** · survivors **{c['survivors']}** · promoted **0**.", "",
         "Grades: **A** replicated in independent studies, out of sample and after costs, with a rationale; **B** one solid "
         "study, not yet replicated; **C** weak, small-sample or practitioner-only; **D** social media or marketing, untested. "
         "A grade describes the published evidence, not our test.", "",
         "## By family and grade", "", "| family | A | B | C | D |", "|---|---|---|---|---|"]
    for f, row in c["by_family_grade"].items():
        L.append(f"| {f} | " + " | ".join(str(row[g]) for g in GRADES) + " |")
    L += ["", f"## Top {SHORTLIST_N} shortlist (frozen {fz.get('frozen_at', '–')}, before any test)", "",
          "| # | strategy | grade | score | stage | why it is here |", "|---|---|---|---|---|---|"]
    for r in t:
        if r["rank"]:
            why = next((x["why"] for x in fz.get("shortlist", []) if x["id"] == r["id"]), "")
            L.append(f"| {r['rank']} | {r['name']} | {r['grade']} | {r['score']} | {r['stage']} | {why} |")
    L += ["", "## Every entry", ""]
    for r in t:
        e = entries[r["id"]]
        rep = e.get("reported") or {}
        L += [f"### {e['name']}", "",
              f"- **id** `{e['id']}` · **family** {e['family']} · **grade {e['grade']}**: {e.get('grade_why', '')}",
              f"- **stage** {r['stage']}" + (f" · module `tools/loop/strategies/{e['module']}.py`" if e.get("module") else ""),
              f"- **source** {_cite(e.get('source'))}"]
        for a in e.get("also") or []:
            L.append(f"- **also** {_cite(a)}")
        L += [f"- **hypothesis** {e.get('hypothesis', '')}",
              f"- **other side of the trade** {e.get('counterparty', '–')}",
              f"- **rules** {e.get('rules', '')} Universe: {e.get('universe', '–')}; holding {e.get('holding', '–')}; "
              f"rebalance {e.get('rebalance', '–')}; sizing {e.get('sizing', '–')}.",
              f"- **data** {e.get('data', '–')} · free? {e.get('data_free', '–')}",
              f"- **source reports** {rep.get('claim', '–')} Sample {rep.get('sample', '–')}; out of sample: "
              f"{rep.get('out_of_sample', '–')}. ({'checked' if rep.get('checked') else 'not checked'}: {rep.get('basis', '')})",
              f"- **risks** " + "; ".join(e.get("risks") or ["–"]),
              f"- **fit** {e.get('account', '–')} account; limits: {e.get('limits_fit', '–')}; turnover {e.get('turnover', '–')}",
              f"- **overlaps** " + (", ".join(e.get("overlap") or []) or "none known"),
              f"- **found via** {e.get('found_via', '–')}", ""]
    L += ["## Sources checked", "", "| source | kind | what it gave | ideas |", "|---|---|---|---|"]
    for s in sources():
        L.append(f"| {s['name']} | {s['kind']} | {s['what']} | {s['ideas']} |")
    L += ["", "Related: [[00 - Research Loop]] · [[A patch that fixes a backtest's losers is one more trial, not a cure]]", ""]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L))
    return Path(path)
