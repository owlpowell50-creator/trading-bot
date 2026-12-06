"""
Research retrieval (FB68 Part 4): find the right notes for a financial question, not a list of loosely related ones.

    python -m tools.fb68 ask "Why did free cash flow deteriorate at Southern Company even though revenue increased?"

Two retrievers over the same notes, so the gain can be measured:
  baseline  BM25 over note text (what a search box does)
  atlas     the router decomposes the question (intents, sector profiles, historical cutoff); the company index resolves
            names, tickers and CIKs to the company's note; the method notes the router names for the intents and profiles are
            added; BM25 ranks the rest with titles weighted; company notes dated after a stated cutoff are marked, and a
            research plan with the metrics to use and the ones to avoid comes back with the notes.
Standard library only.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from . import router as R

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".claude", "vault-kit", "vendor", "node_modules", "__pycache__", ".pytest_cache", "data", "state"}
STOP = set("the a an of to and or in on for is are was were be by with as at it its this that what which why how does do did can could should would from "
           "than then there their they them about into over under not no yes one two any all each per vs versus".split())
INTENT_METHODS = {
    "FCF_BRIDGE": ["Free cash flow can fall while revenue rises"],
    "LEVERAGE_BY_SECTOR": ["Utility leverage is judged against the rate base and cash flow, not against industrial companies"],
    "BANK_HEALTH": ["Banks are analysed through net interest income, credit losses and capital, not revenue and margins"],
    "INSURER_UNDERWRITING": ["Insurers are analysed through underwriting results and reserves, not margins on revenue"],
    "REIT_EARNINGS": ["A REIT's earnings are measured as funds from operations, not net income"],
    "PRE_REVENUE": ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"],
    "SHARE_STRUCTURE": ["Share classes change who controls a company but not how its earnings are divided", "Per-class share counts are missing from SEC companyfacts"],
    "STALE_DATA": ["Financial data defect registry", "A revenue concept the shared map does not know makes the latest year look years old"],
    "RATE_SHOCK": ["Interest-rate changes reach every sector through a different channel"],
    "WHY_REJECTED": ["Why FB64 approved no investments", "A strategy's own backtest is the first evidence against it"],
    "COMPARE_PEERS": [],
    "THESIS_EVIDENCE": [],
}
EXTRA_RULES = [  # phrase -> notes that answer it (method knowledge the router's intents do not cover)
    (r"spac|reverse recap|de-spac|shell company", ["A SPAC merger is a reverse recapitalisation: the target becomes the company and its history"]),
    (r"deadline|10-k due|file (its|their) 10-k|late fil|nt 10", ["SEC filing deadlines bound every earnings-date estimate"]),
    (r"excise|sales tax|which revenue|revenue figure|contract revenue", ["Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"]),
    (r"stop.loss|stop loss|gap(s|ped)? down|slippage", ["A stop-loss order fills at the next available price, not at the stop"]),
    (r"contradict|disagree|inconsisten", ["Contradictions in the Brain's research"]),
    (r"oil|crude|energy produc|commodity price", ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices"]),
    (r"backlog|order book|remaining performance", ["Order backlog and working capital show an industrial cycle before revenue does"]),
    (r"semiconductor|chip|gross margin.*cycle|memory", ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle"]),
    (r"pricing power|inventory turn|grocer|retailer|gross margin stable", ["Gross margin and inventory turns show a consumer company's pricing power"]),
    (r"track record|backtest|validated edge", ["A strategy's own backtest is the first evidence against it"]),
    (r"zero revenue|revenue (of|was|is) 0|revenue tag", ["A zero in a revenue tag can hide the real revenue under another concept"]),
    (r"lease income|asc 842", ["A landlord's revenue moved to a lease-income tag in 2019"]),
]


def tokens(t: str) -> list:
    return [w for w in re.findall(r"[a-z0-9][a-z0-9&'-]*", t.lower()) if w not in STOP and len(w) > 1]


def corpus(root: Path = ROOT) -> dict:
    out = {}
    for p in root.rglob("*.md"):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        out[p.stem] = {"path": str(rel), "text": p.read_text(errors="replace")}
    return out


class BM25:
    def __init__(self, docs: dict, title_weight: int = 1, k1: float = 1.4, b: float = 0.75):
        self.ids = list(docs)
        self.tf = []
        for i in self.ids:
            toks = tokens(docs[i]["text"]) + tokens(i) * title_weight
            self.tf.append(Counter(toks))
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / max(1, len(self.len))
        df = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(self.ids)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}
        self.k1, self.b = k1, b

    def scores(self, q: str) -> dict:
        qt = tokens(q)
        out = {}
        for i, (tf, ln) in enumerate(zip(self.tf, self.len)):
            s = 0.0
            for w in qt:
                f = tf.get(w)
                if f:
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            if s:
                out[self.ids[i]] = s
        return out


def baseline(question: str, docs: dict, k: int = 5) -> list:
    sc = BM25(docs).scores(question)
    return [d for d, _ in sorted(sc.items(), key=lambda kv: -kv[1])[:k]]


def _company_index(root: Path = ROOT) -> list:
    p = root / "state" / "fb68" / "companies.json"
    return json.loads(p.read_text())["rows"] if p.exists() else []


def resolve_entities(question: str, idx: list) -> list:
    q = question.lower()
    hits = []
    for r in idx:
        name = re.sub(r"\s*\([^)]*\)\s*$", "", r["title"]).lower()
        core = re.sub(r"\b(inc|corp|co|corporation|company|group|holdings|ltd|plc|the|&)\b\.?", " ", name)
        core = re.sub(r"[^a-z0-9 ]", " ", core).split()
        tk = (r["ticker"] or "").lower()
        if (tk and len(tk) >= 2 and re.search(rf"\b{re.escape(tk)}\b", q) and tk not in STOP) or (core and len(" ".join(core[:2])) >= 4 and " ".join(core[:2]) in q) \
                or (core and len(core[0]) >= 5 and re.search(rf"\b{re.escape(core[0])}", q)) or re.search(rf"\bcik ?{r['cik']}\b", q):
            hits.append(r)
    return hits


def atlas(question: str, docs: dict, k: int = 5, root: Path = ROOT) -> dict:
    plan = R.plan(question)
    idx = _company_index(root)
    ents = resolve_entities(question, idx)
    must = [e["title"] for e in ents]
    for it in plan["intents"]:
        must += INTENT_METHODS.get(it, [])
    for p in plan["profiles"]:
        must += R.PROFILES[p]["methods"]
    for rx, notes in EXTRA_RULES:
        if re.search(rx, question.lower()):
            must += notes
    must = [m for m in dict.fromkeys(must) if m in docs]
    bm = BM25(docs, title_weight=3).scores(question + " " + " ".join(plan["titles"]))
    ranked = must + [d for d, _ in sorted(bm.items(), key=lambda kv: -kv[1]) if d not in must]
    notes = []
    for d in ranked[:k]:
        t = docs[d]["text"]
        a = re.search(r"^as_of: (\S+)$", t, re.M)
        after = bool(plan["historical_cutoff"] and a and a.group(1) > plan["historical_cutoff"])
        notes.append({"note": d, "path": docs[d]["path"], "why": "entity" if d in [e["title"] for e in ents] else "method for the question" if d in must else "text match",
                      "as_of": a.group(1) if a else None, "after_cutoff": after})
    return {"question": question, "plan": plan, "entities": [{"title": e["title"], "cik": e["cik"], "ticker": e["ticker"], "profile": e["profile"]} for e in ents],
            "notes": notes,
            "warnings": [f"{n['note']} is dated {n['as_of']}, after the question's cutoff {plan['historical_cutoff']}: use only figures filed before the cutoff"
                         for n in notes if n["after_cutoff"]]}
