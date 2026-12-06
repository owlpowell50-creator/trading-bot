"""
Point-in-time company research retrieval (Financial Brain 66.0, BOT 2's research knowledge and retrieval system).

dossier(company, as_of) returns what the Financial Brain could have known about one company at one moment: SEC values,
news, its own chart analyses and setups, ledger ideas, Titan reviews, BOT 3 decisions and the notes that mention it.
Every item carries its source, a reference id or note name, and the time it became available (contract AT-1). Nothing
available after `as_of` is included; the dossier counts what it left out, so a reader can see the filter worked.

Two kinds of availability, never mixed:
  public        when the world could see it: an SEC value's EDGAR acceptance time (BOT 1's rule, bot/reality/pit.py), a
                news story's publication time
  brain         when the Brain itself wrote the record: an analysis, a setup, a review or a decision is available from its
                recorded time, NOT from the date it analyses. A 2022 decision computed in December 2026 is not in a 2022
                dossier: including it would be hindsight.
Bare dates (ledger entries, note dates) count from the end of that day (23:59:59 UTC): the earliest moment they are
certainly known.

Sources (read-only): BOT 1 state/reality/pit/*.json, state/reality/secmaster.json, tools/ciks.tsv; BOT 3
data/fb631/cases/*/snapshot (companyfacts, filings, news archive) and decisions; FB43 state/news/events.json; FB45
state/learn/technical_signals.jsonl; FB41 state/learn/opportunities.jsonl; state/hypotheses.json; Titan
state/titan/reviews.jsonl; notes in Company/ and Wiki/.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Optional

from . import contracts as K

ROOT = K.ROOT
VERSION = "fb66-research-1"
# The concept map is shared with BOT 3 (tools/fb631/pitfund.LABELS, the CIO's engine) so "revenue at time t" means the
# same thing in every bot; the selection below is BOT 2's own implementation of the same written rule, so comparing the
# two is a real cross-check (tests/test_fb66.py).
FLOW_LABELS = {"revenue": "revenue", "net_income": "net_income", "operating_cash_flow": "ocf", "gross_profit": "gross_profit", "capex": "capex"}
EXTRA_FLOW = {"diluted_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"], "diluted_eps": ["EarningsPerShareDiluted"]}
INSTANT = {"total_assets": ["Assets"], "total_liabilities": ["Liabilities"], "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]}
ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT", "10-KT/A")


def _labels() -> dict:
    from tools.fb631.pitfund import LABELS
    return {**{mine: LABELS[theirs] for mine, theirs in FLOW_LABELS.items()}, **EXTRA_FLOW}


def _end_of_day(d: str) -> str:
    return f"{str(d)[:10]}T23:59:59+00:00"


def _norm(t: str) -> str:
    x = K.parse_time(t)
    return x.isoformat() if x else ""


# ------------------------------------------------------------------------------------------------ identity
@lru_cache(maxsize=1)
def _sec_tickers() -> dict:
    out = {}
    p = ROOT / "tools" / "ciks.tsv"
    if p.exists():
        for line in p.read_text().splitlines():
            a = line.split("\t")
            if len(a) == 2:
                out.setdefault(a[1].strip().upper(), int(a[0]))
    return out


CASE_DIRS = ("data/fb631/cases", "data/fb64/cases")     # BOT 3's FB63.1 cases; FB64 cases built with BOT 3's snapshot code


@lru_cache(maxsize=1)
def _case_index() -> list:
    """Case identities from the FB63.1 and FB64 snapshots: (cik, symbol, decision day, name, case dir)."""
    out = []
    for p in sorted(x for d in CASE_DIRS for x in (ROOT / d).glob("*/snapshot/identity.json")):
        i = json.loads(p.read_text())
        man = json.loads((p.parent / "MANIFEST.json").read_text())
        out.append((int(i["cik"]), i["symbol_at_decision"], man["decision_day"], i["name_at_decision"], p.parent.parent))
    return out


def resolve(company: str, as_of: str) -> dict:
    """CIK or ticker -> a CI-1 identity on the as-of day, with the evidence used. Unresolvable -> status UNRESOLVED."""
    day = K.parse_time(as_of).date().isoformat()
    s = str(company).strip().upper()
    cands = []
    if s.isdigit() or s.startswith("CIK"):
        cik = int(s[3:] if s.startswith("CIK") else s)
        for c, sym, d, name, _ in _case_index():
            if c == cik:
                cands.append(K.identity(cik, sym, d, name, "BOT 3 case identity (ticker valid on the case day)"))
        pit = ROOT / "state" / "reality" / "pit" / f"CIK{cik:010d}.json"
        if pit.exists():
            d = json.loads(pit.read_text())
            tk = (d.get("tickers") or [None])[0]
            if tk:
                cands.append(K.identity(cik, tk, d["fetched_at"][:10], d.get("entity") or "", "BOT 1 PIT store (SEC submissions tickers at fetch time)"))
        for t, c in _sec_tickers().items():
            if c == cik:
                cands.append(K.identity(cik, t, "2026-11-30", "", "BOT 1 tools/ciks.tsv (SEC ticker file, 2026-11-30)"))
        if not cands:
            return {"status": "UNRESOLVED", "query": company, "why": "no record of this CIK in BOT 1 or BOT 3 data"}
        best = min(cands, key=lambda x: abs((K._day(x["as_of"]) - K._day(day)).days))
        name = next((x["name"] for x in cands if x["name"]), "")
        return dict(best, name=best["name"] or name, status="RESOLVED", evidence=[x["source"] + f" ({x['ticker']} on {x['as_of']})" for x in cands])
    # ticker: valid only on a date
    sm = ROOT / "state" / "reality" / "secmaster.json"
    if sm.exists():
        x = K.identity_from_secmaster(json.loads(sm.read_text()), s, day)
        if x:
            return dict(x, status="RESOLVED", evidence=["BOT 1 security master listing valid on the day"])
    for c, sym, d, name, _ in _case_index():
        if sym == s and d == day:
            return dict(K.identity(c, sym, d, name, "BOT 3 case identity"), status="RESOLVED", evidence=["BOT 3 case identity on that day"])
    cik = _sec_tickers().get(s)
    if cik:
        gap = abs((K._day(day) - K._day("2026-11-30")).days)
        x = K.identity(cik, s, day, "", "BOT 1 tools/ciks.tsv (SEC ticker file, 2026-11-30)")
        return dict(x, status="RESOLVED" if gap <= 31 else "RESOLVED WITH CAVEAT",
                    evidence=["SEC ticker file of 2026-11-30" + ("" if gap <= 31 else f": {gap} days from the as-of day; the ticker may have belonged to another company then")])
    return {"status": "UNRESOLVED", "query": company, "why": "ticker not in the security master, BOT 3 cases or the SEC ticker file"}


# ------------------------------------------------------------------------------------------------ SEC values (public availability)
def _pit_records(cik: int, as_of: str = "9999-12-31T23:59:59Z") -> tuple[list, list, Optional[str]]:
    """BOT 1's PIT store, else a BOT 3 snapshot turned into PIT records with BOT 1's own function. A BOT 3 snapshot holds
    only what was public by its own cutoff, so the earliest snapshot whose cutoff is at or after `as_of` is complete for
    the dossier; if every snapshot ends earlier, the latest one is used and the gap is reported."""
    from bot.reality import pit as P
    p = ROOT / "state" / "reality" / "pit" / f"CIK{cik:010d}.json"
    if p.exists():
        d = json.loads(p.read_text())
        return d.get("records") or [], [f"state/reality/pit/{p.name} (BOT 1, fetched {d.get('fetched_at')})"], None
    snaps = []
    for c, sym, d, name, case in _case_index():
        if c == cik:
            cut = json.loads((case / "snapshot" / "sec_filings.json").read_text())["filter"].split("<")[-1].strip()
            snaps.append((K.parse_time(cut), case))
    if not snaps:
        return [], [], None
    t = K.parse_time(as_of) if as_of[:4] != "9999" else None
    covering = sorted([x for x in snaps if t is None or x[0] >= t], key=lambda x: x[0])
    cut, case = covering[0] if covering else max(snaps, key=lambda x: x[0])
    gap = None if covering else f"SEC records only up to {cut.isoformat()} (the latest BOT 3 snapshot of this company)"
    snap = case / "snapshot"
    with gzip.open(snap / "sec_companyfacts.json.gz", "rt") as f:
        cf = json.load(f)
    fl = json.loads((snap / "sec_filings.json").read_text())
    acc = {x["accessionNumber"]: {"accepted_raw": x.get("acceptanceDateTime"), "form": x.get("form")} for x in fl["filings"]}
    concepts = {f"us-gaap:{c_}" for cs in list(_labels().values()) + list(INSTANT.values()) for c_ in cs}
    recs = P.from_companyfacts(cf, acc, fl.get("retrieved_at") or "", clock="utc", concepts=concepts)
    return recs, [f"{snap.relative_to(ROOT)}/sec_companyfacts.json.gz + sec_filings.json (BOT 3 snapshot, cutoff {cut.isoformat()}) "
                  "via bot/reality/pit.from_companyfacts (BOT 1)"], gap


def sec_values(cik: int, as_of: str) -> dict:
    """Latest fiscal year's flows (10-K presentations lasting 330-400 days) and the latest balance sheet, each the newest
    presentation public before the cutoff; on a tie, the earlier concept in the shared map wins."""
    from bot.reality import pit as P
    recs, src, gap = _pit_records(cik, as_of)
    if not recs:
        return {"available": False, "why": "no SEC records for this CIK in BOT 1's store or BOT 3's snapshots", "sources": []}
    cut = K.parse_time(as_of).isoformat().replace("+00:00", "Z")
    known = P.known_at(recs, cut)
    later = sum(1 for r in recs if r.get("available_at") and r["available_at"] > cut)
    out = {}

    def pick(label, concepts, flow):
        best = None
        for r in known:
            c = r["concept"].split(":", 1)[-1]
            if c not in concepts or not r.get("period_end"):
                continue
            if flow:
                if r.get("form") not in ANNUAL_FORMS or not r.get("period_start"):
                    continue
                d = (K._day(r["period_end"]) - K._day(r["period_start"])).days
                if not 330 <= d <= 400:
                    continue
            elif r.get("period_start"):
                continue
            rank = (r["period_end"], r["available_at"], -concepts.index(c))
            if best is None or rank > best[0]:
                best = (rank, r)
        if best:
            r = best[1]
            out[label] = {"value": r["value"], "unit": r["unit"], "concept": r["concept"], "period_end": r["period_end"],
                          "form": r["form"], "accession": r["accession"], "available_at": r["available_at"],
                          "availability_basis": r["availability_basis"], "revision": r.get("revision")}
    for label, cs in _labels().items():
        pick(label, cs, True)
    for label, cs in INSTANT.items():
        pick(label, cs, False)
    # flows must describe one fiscal year: values from an older year are dropped, not mixed in
    fy = (out.get("revenue") or {}).get("period_end")
    mixed = [k for k in list(FLOW_LABELS) + list(EXTRA_FLOW) if k in out and fy and out[k]["period_end"] != fy]
    for k in mixed:
        out.pop(k)
    return {"available": bool(out), "values": out, "fiscal_year_end": fy, "records_known": len(known),
            "records_after_cutoff_excluded": later, "dropped_other_year": mixed, "sources": src, "coverage_gap": gap,
            "rule": "10-K presentations of 330-400 days, newest public before the cutoff; concept map shared with BOT 3 (fb631 pitfund.LABELS)"}


# ------------------------------------------------------------------------------------------------ the dossier
def _mentions(text: str, ticker: str, name: str) -> bool:
    if not text:
        return False
    if ticker and re.search(rf"(?<![A-Za-z0-9]){re.escape(ticker)}(?![A-Za-z0-9])", text):
        return True
    core = re.sub(r"\b(INC|CORP|CORPORATION|CO|LTD|PLC|HOLDINGS|GROUP|THE|COMPANY|N\.?V|S\.?A)\b\.?", "", (name or "").upper()).strip(" ,.&")
    return len(core) >= 5 and core in text.upper()


def dossier(company: str, as_of: str, save: bool = False) -> dict:
    if K.parse_time(as_of) is None:
        raise ValueError("as_of must be a time with a zone (contract AT-1), e.g. 2022-03-31T20:30:00Z")
    cut = K.parse_time(as_of)
    ident = resolve(company, as_of)
    items, excluded = [], {}

    def take(cat: str, available_at: str, basis: str, item: dict):
        t = K.parse_time(available_at)
        if t is None:
            excluded[cat + " (no availability time)"] = excluded.get(cat + " (no availability time)", 0) + 1
            return
        if t > cut:
            excluded[cat] = excluded.get(cat, 0) + 1
            return
        items.append({"category": cat, "available_at": t.isoformat(), "availability": basis, **item})

    out = {"contract": "BOT2-DOSSIER-1", "version": VERSION, "query": company, "as_of": cut.isoformat(), "identity": ident}
    if ident.get("status") == "UNRESOLVED":
        out.update(items=[], excluded_after_cutoff={}, limitations=["identity unresolved: nothing retrieved (a wrong company is worse than none)"])
        return _finish(out, save)
    cik, tk, name = ident["cik"], ident["ticker"], ident.get("name") or ""
    # SEC values (public)
    sv = sec_values(cik, as_of)
    out["sec"] = sv
    # news (public: publication time)
    evp = ROOT / "state" / "news" / "events.json"
    if evp.exists():
        for e in json.loads(evp.read_text()).get("events", {}).values():
            if any((en.get("cik") and int(en["cik"]) == cik) or en.get("ticker") == tk for en in e.get("entities") or []):
                take("news (FB43)", e.get("first_published") or "", "public: first publication",
                     {"ref": e["id"], "headline": e.get("headline"), "event_type": e.get("category"), "materiality": e.get("materiality"),
                      "retrieved_by_brain": e.get("first_retrieved"), "links": [a.get("url") for a in (e.get("articles") or [])[:3]]})
    for c, sym, d, nm, case in _case_index():                                    # BOT 3 snapshot news archives (public)
        if c == cik:
            na = json.loads((case / "snapshot" / "news_archive.json").read_text())
            src = f"{case.relative_to(ROOT)}/snapshot/news_archive.json"
            for it in (na.get("alpaca") or {}).get("items") or []:
                take("news (BOT 3 archive)", it.get("published_at") or it.get("created_at") or "", "public: publication",
                     {"ref": f"{case.name}:news:{it.get('id', '')}", "headline": it.get("headline"), "source_file": src})
            for it in na.get("sec_8k") or []:
                take("company filing (8-K, BOT 3 archive)", it.get("published_at") or "", "public: EDGAR acceptance time",
                     {"ref": it.get("source_id"), "headline": it.get("press_release_headline") or it.get("title"), "link": it.get("url"), "source_file": src})
    # the Brain's own records (brain: recorded time)
    from bot.learn.core import Log
    tsp = ROOT / "state" / "learn" / "technical_signals.jsonl"
    if tsp.exists():
        for r in Log(tsp).load():
            if r["kind"] == "analysis" and r["data"].get("symbol") == tk:
                take("chart analysis (FB45)", r["recorded_at"], "brain: recorded",
                     {"ref": r["id"], "assessment": r["data"].get("assessment"), "analysed_as_of": r["data"].get("as_of"), "rule_version": r["data"].get("rule_version")})
    opp = ROOT / "state" / "learn" / "opportunities.jsonl"
    if opp.exists():
        for r in Log(opp).load():
            if r["kind"] in ("setup", "candidate") and (r.get("data") or {}).get("symbol") == tk:
                take("setup (FB41)", r["recorded_at"], "brain: recorded", {"ref": r["id"], "kind": r["kind"], "status": r["data"].get("status") or r["data"].get("verdict")})
    for c, sym, d, nm, case in _case_index():
        dec = case / "decision" / "decision.json"
        if c == cik and dec.exists():
            x = json.loads(dec.read_text())
            take("investment decision (BOT 3, FB63.1)", x["computed_at"], "brain: computed (not the decision date it simulates)",
                 {"ref": x["case"], "simulated_decision_time": x["decision_timestamp"], "decision": x.get("protocol_decision")})
    mem = ROOT / "state" / "fb66" / "research_memory.jsonl"
    if mem.exists():
        from tools.fb46.common import chain_read
        for r in chain_read(mem):
            b = r.get("body") or {}
            if int((b.get("company") or {}).get("cik") or 0) == cik:
                take("research memory (FB66)", r["recorded_at"], "brain: recorded",
                     {"ref": f"MEM-{r['seq']}", "kind": b.get("kind"), "summary": {k: b.get(k) for k in ("case", "decision", "audit_verdict", "note")}})
    tr = ROOT / "state" / "titan" / "reviews.jsonl"
    if tr.exists():
        from tools.fb46.common import chain_read
        for r in chain_read(tr):
            b = r.get("body") or {}
            if _mentions(json.dumps(b.get("thesis") or b.get("claim") or b.get("id") or ""), tk, name):
                take("adversarial review (Titan)", r["recorded_at"], "brain: recorded", {"ref": b.get("id") or f"titan-review-{r['seq']}", "status": b.get("status")})
    hyp = json.loads((ROOT / "state" / "hypotheses.json").read_text())
    for h in hyp.get("entries", []) if isinstance(hyp, dict) else hyp:
        if _mentions(" ".join(str(h.get(k, "")) for k in ("idea", "why", "evidence")), tk, name):
            take("ledger idea", _end_of_day(h.get("updated") or h.get("created")), "brain: ledger date (end of day)",
                 {"ref": h["id"], "idea": h.get("idea"), "status_at_last_update": h.get("status")})
    for folder in ("Company", "Wiki"):
        for p in sorted((ROOT / folder).rglob("*.md")):
            txt = p.read_text(errors="replace")
            if not _mentions(txt, tk, name) or p.name.startswith("00 - "):
                continue
            m = re.search(r"^(?:created|updated|date): *\"?(\d{4}-\d{2}-\d{2})", txt, re.M)
            take("note", _end_of_day(m.group(1)) if m else "", "brain: note date (end of day)",
                 {"ref": f"[[{p.stem}]]", "path": str(p.relative_to(ROOT))})
    items.sort(key=lambda x: (x["available_at"], x["category"], str(x.get("ref"))))
    out["items"] = items
    out["excluded_after_cutoff"] = dict(sorted(excluded.items()))
    out["counts"] = {c: sum(1 for x in items if x["category"] == c) for c in sorted({x["category"] for x in items})}
    out["limitations"] = ["SEC values: annual figures and balance-sheet values, latest revision available at the cutoff (BOT 1's rule)",
                          "news before the FB43 agent existed (5 Dec 2026) comes only from BOT 3 case archives",
                          "the Brain's own records count from when they were written, so a dossier dated before December 2026 holds almost none"]
    return _finish(out, save)


def _finish(out: dict, save: bool) -> dict:
    body = json.dumps({k: v for k, v in out.items() if k not in ("generated_at", "id", "sha256")}, sort_keys=True, default=str)
    h = hashlib.sha256(body.encode()).hexdigest()
    ident = out.get("identity") or {}
    cik = ident.get("cik") or 0
    stamp = K.parse_time(out["as_of"]).strftime("%Y%m%dT%H%M%SZ")
    out["id"] = f"DOS-CIK{int(cik):010d}-{stamp}-{h[:12]}"
    out["sha256"] = h
    out["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if save:
        from tools.fb46.common import chain_append, write_json
        write_json(ROOT / "state" / "fb66" / "dossiers" / f"{out['id']}.json", out)
        chain_append(ROOT / "state" / "fb66" / "dossiers.jsonl", {"id": out["id"], "as_of": out["as_of"], "sha256": h,
                                                                   "identity": {k: ident.get(k) for k in ("cik", "ticker", "status")},
                                                                   "items": len(out.get("items") or []), "excluded": out.get("excluded_after_cutoff")})
    return out
