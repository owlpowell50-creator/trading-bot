"""
The financial contradiction detector (FB68 Part 12). Finds places where two of the Brain's own sources disagree, classifies
each by severity, keeps the evidence on both sides, and routes it to the owner. Nothing is discarded or overwritten: a
contradiction is resolved only by evidence (for example: two values are both right, each as known on its own date).

Checks
  K1 same company, concept and fiscal year, different value in two snapshots   -> restatement (both right at their time) or conflict
  K2 same CIK, concept and period, opposite signs across filings              -> predecessor shell vs operating company (SPAC) or restatement
  K3 BOT 3's sealed fundamental table vs FB68's reading of the same snapshot   -> the defect behind the difference
  K4 industry: the FB64 stratum's sector (BOT 3's SIC map) vs the router's     -> incompatible classification
  K5 a research note citing a filing made after its own as-of date            -> information leakage
  K6 a bank, insurer or REIT analysed with industrial metrics                  -> sector-inappropriate method
  K7 a decision record whose estimate contradicts a bound in the same record   -> internal inconsistency
"""
from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

from . import coverage as CV
from . import metrics as M
from . import router as R

ROOT = M.ROOT
OUT = ROOT / "state" / "fb68" / "contradictions.json"
NOTE = ROOT / "Research" / "Investigations" / "Contradictions in the Brain's research.md"
FB64_SECTOR = {"XLK": "information-technology", "XLV": "health-care", "XLE": "energy", "XLI": "industrials", "XLY": "consumer-discretionary",
               "XLP": "consumer-staples", "XLU": "utilities", "XLB": "materials", "XLC": "communication-services"}


def _load(s):
    with gzip.open(s["path"], "rt") as fh:
        return M.Statements(json.load(fh), s["cutoff"] if s["source"] != "FB68" else None)


def k1_k2(snaps) -> list:
    out = []
    by = defaultdict(list)
    for s in snaps:
        by[s["cik"]].append(s)
    for cik, ss in by.items():
        if len(ss) < 2:
            continue
        sts = [(s, _load(s)) for s in sorted(ss, key=lambda s: s["cutoff"])]
        for key in ("revenue", "net_income", "ocf"):
            seen = {}
            for s, S in sts:
                for y in S.fiscal_years():
                    v = S.get(key, y)
                    if not v:
                        continue
                    if y in seen and seen[y][1]["value"] != v["value"]:
                        a_s, a = seen[y]
                        b = v
                        rel = abs(b["value"] - a["value"]) / max(abs(a["value"]), 1)
                        if rel < 0.005 and (a["value"] >= 0) == (b["value"] >= 0):
                            continue
                        sign_flip = (a["value"] >= 0) != (b["value"] >= 0)
                        later = b["filed"] > a_s["cutoff"]
                        kind = "K2 sign flip" if sign_flip else "K1 different value"
                        why = ("restatement or re-presentation filed after the earlier snapshot's cutoff: both values are right as known on their own dates"
                               if later else "both values were public at the earlier cutoff: a genuine conflict to review")
                        if a["concept"] != b["concept"]:
                            why = f"different concepts ({a['concept'].split(':')[1]} vs {b['concept'].split(':')[1]}): " + why
                        out.append({"check": kind, "severity": "HIGH" if sign_flip and not later else "MEDIUM" if (rel > 0.05 and not later) else "LOW",
                                    "subject": f"{s['symbol']} CIK {cik} {key} FY{y[:4]}",
                                    "sides": [{"source": a_s["case"] or a_s["source"], "as_of": a_s["cutoff"], "value": a["value"], "concept": a["concept"], "accession": a["accession"], "filed": a["filed"]},
                                              {"source": s["case"] or s["source"], "as_of": s["cutoff"], "value": b["value"], "concept": b["concept"], "accession": b["accession"], "filed": b["filed"]}],
                                    "difference": rel, "resolution": why, "resolved": later, "owner": "none (point-in-time history)" if later else "BOT 1 (source data)"})
                    seen.setdefault(y, (s, v))
    return out


def k2_pit() -> list:
    """BOT 1's PIT store: the same period's value presented with opposite signs by different filings (the NuScale shell case)."""
    out = []
    for p in sorted((ROOT / "state" / "reality" / "pit").glob("CIK*.json")):
        d = json.loads(p.read_text())
        by = defaultdict(list)
        for r in d.get("records") or []:
            if r.get("concept", "").endswith("NetIncomeLoss") and r.get("period_start") and r.get("form") in ("10-K", "10-K/A"):
                by[(r["period_start"], r["period_end"])].append(r)
        for (a, b), rs in by.items():
            vals = {(r["value"] >= 0) for r in rs if r.get("value") is not None}
            if len(vals) > 1:
                rs = sorted(rs, key=lambda r: r.get("available_at") or "")
                out.append({"check": "K2 sign flip", "severity": "HIGH", "subject": f"{p.stem} NetIncomeLoss {a}..{b}",
                            "sides": [{"value": r["value"], "accession": r["accession"], "available_at": r.get("available_at")} for r in (rs[0], rs[-1])],
                            "resolution": "the first value was filed by the SPAC shell for itself; the later one is the operating company's re-presented history "
                                          "(reverse recapitalisation). FB63.1 uses the latest presentation before the decision and never a shell value",
                            "resolved": True, "owner": "BOT 3 (continuity.py), verified by FB64 status_631"})
    return out


def k3() -> list:
    v = json.loads((ROOT / "state" / "fb68" / "validation_vs_bot3.json").read_text())
    out = []
    for r in v["rows"]:
        if r["result"] == "DIFFER":
            out.append({"check": "K3 BOT 3 table vs FB68 reading", "severity": "HIGH", "subject": f"{r['symbol']} {r['case']}",
                        "sides": [{"source": "BOT 3 sealed fundamental table", "values": {k: c["bot3"] for k, c in r["compare"].items()}, "fiscal_year": r["fiscal_year"]},
                                  {"source": "FB68 metrics engine, same snapshot", "values": {k: c["fb68"] for k, c in r["compare"].items()}}],
                        "resolution": "; ".join(r["why"]), "resolved": not any("UNEXPLAINED" in w for w in r["why"]),
                        "owner": "BOT 3 and BOT 1 (shared concept map); the sealed decision stays as it is"})
    return out


def k4() -> list:
    out = []
    for c in sorted((ROOT / "data" / "fb64" / "cases").glob("FB64-[AB]-*/snapshot/identity.json")):
        ident = json.loads(c.read_text())
        stratum = c.parent.parent.name.split("-")[-1]
        rs = R.classify(ident.get("sic"))
        if rs["sector"] and FB64_SECTOR.get(stratum) and rs["sector"] != FB64_SECTOR[stratum]:
            out.append({"check": "K4 classification", "severity": "MEDIUM", "subject": f"{ident['symbol_at_decision']} {c.parent.parent.name}",
                        "sides": [{"source": "FB64 stratum (BOT 3 tools/fb63/fetch.SECTOR_ETF, SIC ranges)", "sector": FB64_SECTOR[stratum]},
                                  {"source": "FB68 router (SIC profile)", "sector": rs["sector"], "profile": rs["profile"]}],
                        "evidence": f"SIC {ident.get('sic')} {ident.get('sic_description', '')}",
                        "resolution": "SIC is not GICS: both maps are approximations. The FB64 strata are as pre-registered and stay; analysis uses the router's profile",
                        "resolved": False, "owner": "BOT 3 (SIC map) / owner decision on a GICS-based source"})
    return out


def k5() -> list:
    out = []
    snaps = {s["cik"]: s for s in CV.snapshots() if s["source"] == "FB68"}
    allsn = defaultdict(list)
    for s in CV.snapshots():
        allsn[s["cik"]].append(s)
    for p in sorted((ROOT / "Research" / "Companies").glob("*.md")):
        t = p.read_text()
        m = re.search(r"^cik: (\d+)$", t, re.M)
        a = re.search(r"^as_of: (\S+)$", t, re.M)
        if not m or not a:
            continue
        cik, as_of = int(m.group(1)), a.group(1)
        filed = {}
        for s in allsn.get(cik, []):
            with gzip.open(s["path"], "rt") as fh:
                cf = json.load(fh)
            for tax in cf.get("facts", {}).values():
                for body in tax.values():
                    for rows in body.get("units", {}).values():
                        for r in rows:
                            filed.setdefault(r.get("accn"), r.get("filed"))
        for acc in set(re.findall(r"\b(\d{10}-\d{2}-\d{6})\b", t)):
            f = filed.get(acc)
            if f and f > as_of:
                out.append({"check": "K5 leakage", "severity": "HIGH", "subject": p.stem, "sides": [{"note_as_of": as_of}, {"accession": acc, "filed": f}],
                            "resolution": "a cited filing is later than the note's as-of date", "resolved": False, "owner": "BOT 2 (notes generator)"})
    return out


def k6() -> list:
    out = []
    for base in (ROOT / "data" / "fb64" / "cases", ROOT / "data" / "fb631" / "cases"):
        for c in sorted(base.glob("*/snapshot/identity.json")):
            ident = json.loads(c.read_text())
            prof = R.classify(ident.get("sic"))["profile"]
            if prof in ("BANK", "INSURER", "REIT"):
                out.append({"check": "K6 method", "severity": "HIGH", "subject": c.parent.parent.name, "sides": [{"sic": ident.get("sic"), "profile": prof}],
                            "resolution": "a financial company analysed by the industrial fundamental view", "resolved": False, "owner": "BOT 3"})
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    for r in rj["rows"]:
        if r["sector"] == "Utilities" and r["cascade"] and "Leverage" in r["cascade"]["G7 HIGH challenges"]:
            out.append({"check": "K6 method", "severity": "MEDIUM", "subject": f"{r['symbol']} {r['case']}",
                        "sides": [{"source": "CIO leverage challenge (one threshold for all sectors)", "result": "HIGH"},
                                  {"source": "FB68 router", "profile": "UTILITY", "method": "leverage against utility peers and cash flow"}],
                        "resolution": "industrial leverage threshold applied to a regulated utility; recorded as FB65 CH-4, deferred", "resolved": False, "owner": "BOT 3"})
    for p in sorted((ROOT / "Research" / "Companies").glob("*.md")):
        t = p.read_text()
        if re.search(r"^research_profile: (BANK|INSURER)$", t, re.M) and re.search(r"^\| (Gross margin|Debt / EBITDA) \|", t, re.M):
            out.append({"check": "K6 method", "severity": "HIGH", "subject": p.stem, "sides": [{"note": "gross margin or debt / EBITDA shown for a bank or insurer"}],
                        "resolution": "router should have suppressed it", "resolved": False, "owner": "BOT 2"})
    return out


def k7() -> list:
    out = []
    for base in (ROOT / "data" / "fb64" / "cases", ROOT / "data" / "fb631" / "cases"):
        for p in sorted(base.glob("*/decision/decision.json")):
            d = json.loads(p.read_text())["decision"]
            nr = d.get("next_report") or {}
            dl = (nr.get("deadline") or {}).get("latest_10k")
            if nr.get("expected_around") and dl and nr["expected_around"] > dl:
                out.append({"check": "K7 internal", "severity": "MEDIUM", "subject": p.parent.parent.name,
                            "sides": [{"estimate": nr["expected_around"], "method": nr.get("method")}, {"latest_filing_deadline": dl}],
                            "resolution": "the estimate is later than the filing deadline stated in the same record; a cap at the deadline fixes it",
                            "resolved": False, "owner": "BOT 3 (tools/fb631/events.py)"})
    return out


def run() -> dict:
    snaps = CV.snapshots()
    found = k1_k2(snaps) + k2_pit() + k3() + k4() + k5() + k6() + k7()
    from collections import Counter
    res = {"version": "fb68-contradictions-1", "found": len(found), "by_check": dict(Counter(f["check"] for f in found)),
           "by_severity": dict(Counter(f["severity"] for f in found)), "resolved": sum(f["resolved"] for f in found),
           "unresolved": sum(not f["resolved"] for f in found), "by_owner_unresolved": dict(Counter(f["owner"] for f in found if not f["resolved"])),
           "items": found}
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


def note(r: dict = None) -> str:
    r = r or json.loads(OUT.read_text())
    L = ["---", "categories:", '  - "[[Research]]"', "type: investigation", "generated: tools/fb68/contradictions.py", "tags:", "  - domain/methods", "  - type/research",
         "---", "", "# Contradictions in the Brain's research", "",
         f"> [!info] {r['found']} disagreements between the Brain's own sources: {r['resolved']} resolved by evidence (both sides right on their own "
         f"dates, or the cause identified), {r['unresolved']} open with an owner. Nothing was discarded or overwritten. Generated by "
         "`python -m tools.fb68 contradictions`.", "", "| Check | Found | ", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(r["by_check"].items())]
    L += ["", "Severity: " + "; ".join(f"{v} {k}" for k, v in sorted(r["by_severity"].items())), "",
          "Open items by owner: " + ("; ".join(f"{v} {k}" for k, v in r["by_owner_unresolved"].items()) or "none"), "",
          "## High severity", "", "| Check | Subject | Resolution | Resolved | Owner |", "|---|---|---|---|---|"]
    for f in [f for f in r["items"] if f["severity"] == "HIGH"]:
        L += [f"| {f['check']} | {f['subject']} | {f['resolution'][:180].replace('|', '/')} | {'yes' if f['resolved'] else 'no'} | {f['owner']} |"]
    L += ["", "## Medium severity", "", "| Check | Subject | Resolution | Owner |", "|---|---|---|---|"]
    for f in [f for f in r["items"] if f["severity"] == "MEDIUM"][:40]:
        L += [f"| {f['check']} | {f['subject']} | {f['resolution'][:160].replace('|', '/')} | {f['owner']} |"]
    lows = [f for f in r["items"] if f["severity"] == "LOW"]
    L += ["", f"## Low severity ({len(lows)})", "", "Values that changed between two snapshots because a later filing restated or re-presented them: "
          "each is right as known on its own date, which is why the Brain keeps the decision-time value in sealed records. Examples:", ""]
    L += [f"- {f['subject']}: {f['sides'][0]['value']:,} ({f['sides'][0]['source']}, as of {f['sides'][0]['as_of']}) vs {f['sides'][1]['value']:,} "
          f"({f['sides'][1]['source']}, as of {f['sides'][1]['as_of']})" for f in lows[:12]]
    L += ["", "## Related", "", "[[Financial data defect registry]] · [[A backtest must use the numbers as first filed]] · "
          "[[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]"]
    return "\n".join(L) + "\n"


def write_note() -> str:
    NOTE.write_text(note())
    return str(NOTE.relative_to(ROOT))
