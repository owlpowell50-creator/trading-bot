"""
Financial data coverage and the evidence-backed defect registry (FB68 Part 3.1, 3.2, 3.3).

Reads every SEC companyfacts snapshot the Brain holds (BOT 3's FB63.1 cases, the FB64 cases, and FB68's own research
snapshots in data/fb68/sec) and asks, per company and cutoff, what the shared revenue concept map
(tools/fb631/pitfund.LABELS, the same list as tools/factor_data.py FLOW) can and cannot see. Read-only: it changes no
extraction code (BOT 1 owns factor_data, BOT 3 owns pitfund); it produces the evidence those owners need.

Defect kinds:
  STALE_REVENUE           the newest annual revenue the map finds is older than the newest annual net income the company filed
  MISSING_REVENUE_CONCEPT the revenue-like concepts present for that newer year (the concept the map lacks), with values
  NO_REVENUE_REPORTED     no revenue concept at all for the newest year: a pre-revenue or no-sales company (not a map defect)
  ZERO_REVENUE_PICKED     the map's first concept holds 0 for a year while another revenue concept holds the real figure
  PRIORITY_PICKS_SMALLER  the map picks a total smaller than another total on the map by more than 1% (excise taxes, derivative
                          gains, alternative revenue programs, or a tagging error): review, not automatically a defect
  NO_MEANINGFUL_REVENUE   revenue below 1% of operating expenses: margins on revenue are meaningless
  TRUNCATED_HISTORY       fewer than 3 annual revenue years on the map while net income spans 3 or more
  SHARE_CLASSES           the class-level share count could not be reconciled (FB63.1 shares recheck), with its reason
"""
from __future__ import annotations

import gzip
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb68" / "data_defects.json"
SNAP_DIRS = [("FB63.1", ROOT / "data" / "fb631" / "cases"), ("FB64", ROOT / "data" / "fb64" / "cases")]
FB68_SEC = ROOT / "data" / "fb68" / "sec"
REV_RX = re.compile(r"(Revenue|Revenues|Sales|LeaseIncome|RentalIncome)", re.I)
NOT_REV = re.compile(r"(Cost|Expense|Receivable|Deferred|Tax|Unbilled|Payable|Allowance|Percent|Proceeds|Gain|Marketable|Securities|"
                     r"Discontinued|Remaining|Liabilit|Obligation|Unearned|Concentration|Reserve|Provision|Benefit|Impairment|"
                     r"Interest(?!AndDividendIncome)|Acquisition|Pro ?Forma|Business ?Combination|Segment|Increase|Decrease|Excise|Shipping|"
                     r"Commitment|Guarantee|Derivative|Hedg|Contingen|Recognized(?!Excluding)|Transaction|Number|Weighted|PerShare)", re.I)


def _labels() -> dict:
    from tools.fb631 import pitfund
    return pitfund.LABELS


def _annual(rows: list) -> list:
    out = []
    for r in rows:
        if r.get("form") not in ("10-K", "10-K/A", "10-KT", "10-KT/A") or not r.get("start") or not r.get("end"):
            continue
        d = (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days
        if 330 <= d <= 400:
            out.append(r)
    return out


def _latest_by_end(rows: list) -> dict:
    """period_end -> the newest presentation (latest filed) for that period."""
    best = {}
    for r in rows:
        e = r["end"]
        if e not in best or r["filed"] > best[e]["filed"]:
            best[e] = r
    return best


COMPONENTS = {"SalesRevenueGoodsNet", "SalesRevenueServicesNet"}


def likely_cause(picked: str, bigger: dict) -> str:
    """A hypothesis for a reviewer, never applied automatically."""
    if any("IncludingAssessedTax" in k for k in bigger) and "IncludingAssessedTax" not in picked:
        return "excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base"
    if "RegulatedAndUnregulatedOperatingRevenue" in bigger:
        return "the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger"
    if picked == "Revenues":
        return ("total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total "
                "(energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement")
    return "check the income statement presentation"


def scan_companyfacts(cf: dict) -> dict:
    g = (cf.get("facts") or {}).get("us-gaap", {})
    lab = _labels()

    def by_year(c):
        return _latest_by_end(_annual(g[c]["units"].get("USD", []))) if c in g else {}

    rev_c = {c: by_year(c) for c in lab["revenue"] if c in g}
    years = sorted({e for rows in rev_c.values() for e in rows})
    picks = {}
    for e in years:                       # the map's rule: the first concept in priority order that has the year (value 0 included)
        for c in lab["revenue"]:
            if e in rev_c.get(c, {}):
                picks[e] = (c, rev_c[c][e])
                break
    ni = {}
    for c in lab["net_income"]:
        for e, r in by_year(c).items():
            ni.setdefault(e, (c, r))
    opex = {}
    for c in ("OperatingExpenses", "CostsAndExpenses", "ResearchAndDevelopmentExpense"):
        for e, r in by_year(c).items():
            opex.setdefault(e, (c, r))
    latest_rev, latest_ni = (max(picks) if picks else None), (max(ni) if ni else None)
    out = {"latest_revenue_year_on_map": latest_rev, "latest_net_income_year": latest_ni, "revenue_years_on_map": len(picks),
           "net_income_years": len(ni), "defects": [], "notes": []}

    def offmap(e):
        cands = []
        for c, body in g.items():
            if REV_RX.search(c) and (not NOT_REV.search(c) or c.endswith("LessProvisionForBadDebts")) and c not in lab["revenue"]:
                rows = by_year(c)
                if e in rows and rows[e]["val"]:
                    cands.append({"concept": f"us-gaap:{c}", "value": rows[e]["val"], "period_end": e, "accession": rows[e]["accn"], "filed": rows[e]["filed"]})
        return sorted(cands, key=lambda x: -abs(x["value"] or 0))[:5]

    if latest_ni and (not latest_rev or latest_rev < latest_ni):
        cands = offmap(latest_ni)
        if cands:
            out["defects"].append({"kind": "STALE_REVENUE", "detail": f"newest revenue on the map ends {latest_rev}; net income is filed through "
                                   f"{latest_ni}, and the newer year's revenue sits under a concept the map lacks", "candidates": cands,
                                   "evidence": {"net_income": {"concept": ni[latest_ni][0], "accession": ni[latest_ni][1]["accn"]}}})
            out["defects"].append({"kind": "MISSING_REVENUE_CONCEPT", "detail": "revenue-like concept the map does not hold", "candidates": cands[:1]})
        else:
            ox = opex.get(latest_ni, (None, {}))[1].get("val")
            out["defects"].append({"kind": "NO_REVENUE_REPORTED", "detail": f"no revenue concept for the year ending {latest_ni} (last on the map: "
                                   f"{latest_rev}); operating expenses {ox}: a pre-revenue or no-sales company; margins are undefined"})
    for e in years[-3:]:
        c, r = picks[e]
        others = {k: v[e]["val"] for k, v in rev_c.items() if e in v and k != c and v[e]["val"]}
        if (r["val"] or 0) == 0 and others:
            out["defects"].append({"kind": "ZERO_REVENUE_PICKED", "detail": f"year ending {e}: the map's first concept {c} is 0 while "
                                   f"{', '.join(f'{k} {v:,.0f}' for k, v in others.items())}; the table shows no revenue",
                                   "evidence": {"picked": {"concept": c, "accession": r["accn"], "value": r["val"]}, "others": others}})
        elif others and r["val"]:
            big = {k: v for k, v in others.items() if k not in COMPONENTS and v > r["val"] * 1.01}
            if big:
                out["defects"].append({"kind": "PRIORITY_PICKS_SMALLER", "detail": f"year ending {e}: the map picks {c} {r['val']:,.0f}; "
                                       + ", ".join(f"{k} {v:,.0f} ({v / r['val'] - 1:+.1%})" for k, v in big.items()),
                                       "values": {c: r["val"], **big}, "likely_cause": likely_cause(c, big)})
            elif any(k in COMPONENTS for k in others):
                out["notes"].append(f"{e}: goods/services components present beside the total ({c}); not a defect")
    if latest_ni and latest_ni in picks:
        r = picks[latest_ni][1]["val"]
        ox = opex.get(latest_ni, (None, {}))[1].get("val")
        others = [v[latest_ni]["val"] for k, v in rev_c.items() if latest_ni in v and v[latest_ni]["val"]]
        if (not r and not others) or (r and ox and r < 0.01 * ox):
            out["defects"].append({"kind": "NO_MEANINGFUL_REVENUE", "detail": f"year ending {latest_ni}: revenue {r}, operating expenses {ox}: "
                                   "revenue margins are meaningless; use cash runway and burn"})
    if len(picks) < 3 <= len(ni):
        out["defects"].append({"kind": "TRUNCATED_HISTORY", "detail": f"{len(picks)} revenue years on the map, {len(ni)} net income years"})
    return out


def snapshots() -> list:
    out = []
    for src, base in SNAP_DIRS:
        if not base.exists():
            continue
        for c in sorted(base.iterdir()):
            p = c / "snapshot" / "sec_companyfacts.json.gz"
            if not p.exists() or c.name.startswith("FB64-C-"):
                continue
            ident = json.loads((c / "snapshot" / "identity.json").read_text())
            man = json.loads((c / "snapshot" / "MANIFEST.json").read_text())
            sr = c / "results" / "shares_recheck.json"
            out.append({"source": src, "case": c.name, "cik": int(ident["cik"]), "symbol": ident["symbol_at_decision"], "name": ident["name_at_decision"],
                        "sic": ident.get("sic"), "cutoff": man["decision_day"], "path": p,
                        "shares": json.loads(sr.read_text()) if sr.exists() else None})
    if FB68_SEC.exists():
        for p in sorted(x for x in FB68_SEC.glob("CIK*.json.gz") if ".submissions." not in x.name):
            meta = json.loads(p.with_name(p.name.replace(".json.gz", ".meta.json")).read_text())
            out.append({"source": "FB68", "case": None, "cik": meta["cik"], "symbol": meta.get("ticker"), "name": meta.get("name"), "sic": meta.get("sic"),
                        "cutoff": meta["fetched_at"][:10], "path": p, "shares": None})
    return out


def run() -> dict:
    rows = []
    for s in snapshots():
        with gzip.open(s["path"], "rt") as fh:
            cf = json.load(fh)
        r = scan_companyfacts(cf)
        if s["shares"] and s["shares"].get("status") != "RECONCILED":
            r["defects"].append({"kind": "SHARE_CLASSES", "detail": f"{s['shares'].get('status')}: {str(s['shares'].get('why'))[:200]}",
                                 "source": str(s["shares"].get("source"))[:200]})
        rows.append({k: v for k, v in s.items() if k not in ("path", "shares")} | {"snapshot": str(s["path"].relative_to(ROOT))} | r)
    kinds = Counter(d["kind"] for r in rows for d in r["defects"])
    companies = Counter()
    for k in kinds:
        companies[k] = len({r["cik"] for r in rows if any(d["kind"] == k for d in r["defects"])})
    missing = Counter(c["concept"] for r in rows for d in r["defects"] if d["kind"] == "MISSING_REVENUE_CONCEPT" for c in d["candidates"][:1])
    res = {"version": "fb68-coverage-1", "snapshots": len(rows), "companies": len({r["cik"] for r in rows}),
           "by_source": dict(Counter(r["source"] for r in rows)), "defects": dict(kinds), "companies_affected": dict(companies),
           "missing_revenue_concepts": dict(missing.most_common()),
           "owners": {"revenue concept map": "BOT 3 tools/fb631/pitfund.LABELS and BOT 1 tools/factor_data.py FLOW (same list)",
                      "share classes": "BOT 3 tools/fb631/shares.py; BOT 1 PIT store for cover-page facts",
                      "zero revenue in the CIO": "BOT 3 cio-631.1 (claude-3/fb631)"},
           "rows": rows}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


NOTE = ROOT / "Research" / "Investigations" / "Financial data defect registry.md"
FIX = {"STALE_REVENUE": ("BOT 3 (pitfund.LABELS) and BOT 1 (factor_data FLOW)", "add the missing revenue concept to the shared map, after the concept the company used before"),
       "MISSING_REVENUE_CONCEPT": ("BOT 3 and BOT 1", "same as STALE_REVENUE"),
       "ZERO_REVENUE_PICKED": ("BOT 3 and BOT 1", "skip a zero-valued concept when a later concept on the map holds a value for the same period (FB68's engine does)"),
       "PRIORITY_PICKS_SMALLER": ("BOT 3 and BOT 1 (review)", "decide per case which total is the economic revenue; record the choice, do not auto-switch"),
       "NO_REVENUE_REPORTED": ("BOT 3 (cio-631.1)", "route to cash-runway analysis; never divide by revenue"),
       "NO_MEANINGFUL_REVENUE": ("BOT 3 (cio-631.1)", "same"),
       "SHARE_CLASSES": ("BOT 3 (shares.py) and BOT 1 (cover-page facts)", "a per-class trading symbol from the 10-K instance or the exchange listing"),
       "TRUNCATED_HISTORY": ("BOT 3 and BOT 1", "check concept coverage for the missing years")}


def note(r: dict = None) -> str:
    r = r or json.loads(OUT.read_text())
    L = ["---", "categories:", '  - "[[Research]]"', "type: investigation", "generated: tools/fb68/coverage.py", "tags:", "  - domain/methods", "  - type/registry",
         "sources:", "  - state/fb68/data_defects.json", "---", "", "# Financial data defect registry", "",
         f"> [!info] Every SEC companyfacts snapshot the Brain holds ({r['snapshots']} snapshots of {r['companies']} companies: "
         + ", ".join(f"{v} {k}" for k, v in r["by_source"].items()) + ") scanned against the shared revenue concept map "
         "(BOT 3 `tools/fb631/pitfund.LABELS`, the same list as BOT 1 `tools/factor_data.py`). Read-only: no extraction code was changed; fixes go to "
         "their owners. Generated by `python -m tools.fb68 coverage`.", "",
         "## Counts", "", "| Defect | Findings | Companies | Owner | Proposed fix |", "|---|---|---|---|---|"]
    for k, v in sorted(r["defects"].items(), key=lambda kv: -kv[1]):
        o, f = FIX.get(k, ("?", "?"))
        L += [f"| {k} | {v} | {r['companies_affected'].get(k)} | {o} | {f} |"]
    L += ["", "## Findings", "", "| Company | Snapshot | Defect | Detail | Evidence |", "|---|---|---|---|---|"]
    for row in r["rows"]:
        for d in row["defects"]:
            ev = (d.get("candidates") or [{}])[0].get("accession") or ((d.get("evidence") or {}).get("picked") or {}).get("accession") or d.get("source", "")[:60]
            L += [f"| {row['symbol']} | {row['case'] or row['source'] + ' ' + row['cutoff']} | {d['kind']} | {d['detail'][:160].replace('|', '/')} | {str(ev)[:60]} |"]
    L += ["", "## What the registry changed in the Brain's own reading", "",
          "- FB68's metrics engine skips a zero-valued revenue tag when another concept holds the figure and reads lease-income and hospital revenue "
          "concepts; it is cross-checked against BOT 3's sealed tables in `state/fb68/validation_vs_bot3.json` (the two differences are the HCA and "
          "Flowserve findings above).",
          "- No FB64 decision was changed. The Flowserve 2020 decision (INSUFFICIENT EVIDENCE: missing fundamental evidence) stays as sealed; a corrected "
          "replay would be a separate, labelled evaluation.", "",
          "## Related", "", "[[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]] · "
          "[[A revenue concept the shared map does not know makes the latest year look years old]] · [[Why FB64 approved no investments]] · "
          "[[Share classes change who controls a company but not how its earnings are divided]]"]
    return "\n".join(L) + "\n"


def write_note() -> str:
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(note())
    return str(NOTE.relative_to(ROOT))
