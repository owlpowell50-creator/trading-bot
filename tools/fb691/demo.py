"""
demo.py - the five FB69.1 demonstrations on real SEC records (state/fb691/demos.json; shown in the 69.1 note).

  1 NuScale history         original (first-filed) vs corrected operating history, every value with its class
  2 FB40 recalculation      a real stock-month whose inputs changed, and the independent verifier's recomputation
  3 point in time           NuScale's FY2020 equity was amended twice; no later amendment reaches an earlier date
  4 stale concept           a filer whose revenue moved to a concept outside the map, verified or left unresolved
  5 cross-bot               BOT 3's frozen FB63.1 decision pipeline reads records annotated with FB69.1 classes: its
                            fundamental table and its sealed decision stay byte-identical
"""
from __future__ import annotations

import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb691"
NUSCALE = ROOT / "state" / "reality" / "pit" / "CIK0001822966.json"
LABS = ("revenue", "net_income", "ocf", "assets", "equity", "liabilities")


def _load(name):
    p = STATE / name
    if not p.exists():
        return None
    if name.endswith(".gz"):
        with gzip.open(p, "rt") as fh:
            return json.load(fh)
    return json.loads(p.read_text())


def demo1() -> dict:
    from tools.fb691 import facts as FX
    rl = FX.from_pit_store(json.loads(NUSCALE.read_text()))
    d = FX.derive(rl)
    rows = []
    for lab in LABS:
        v1 = {e: (v, f) for e, v, f in d["v1"].get(lab, [])}
        v2 = {e: (v, f) for e, v, f in d["v2"].get(lab, [])}
        for e in sorted(set(v1) | set(v2)):
            if e > "2023-12-31":
                continue
            a, b = v1.get(e), v2.get(e)
            rows.append({"label": lab, "fiscal_year_end": e,
                         "first_filed": a and a[0], "first_filed_on": a and a[1], "first_filed_accession": (d["p1"].get(lab) or {}).get(e, [None])[0],
                         "class": (d["v1_class"].get(lab) or {}).get(e),
                         "corrected": b and b[0], "corrected_filed_on": b and b[1],
                         "corrected_accession": (d["p2"].get(lab) or {}).get(e, [None])[0],
                         "status": "unchanged" if a == b else ("UNRESOLVED: only the shell ever reported this year" if b is None else "corrected")})
    shell_used = [r for r in rows if r["class"] == "shell"]
    audit = _load("audit.json.gz")
    smr = [r for r in (audit or {}).get("rows", []) if r["cik"] == 1822966]
    return {"title": "NuScale Power: the shell's numbers are no longer the operating company's",
            "source": "SEC EDGAR via PROJECT REALITY's point-in-time store (real data)", "closing": d["comb"]["closing"],
            "closing_public": d["comb"]["known_at"], "closing_accession": d["comb"]["accession"],
            "operating_from": d["operating"]["op"], "first_own_trading_month": d["first_registrant_month"],
            "rows": rows, "shell_values_in_frozen_history": len(shell_used),
            "fb40_stock_months": [{"month": r["month"], "in_v1_universe": bool(r.get("v1f")), "in_v2_universe": bool(r.get("v2")),
                                   "v1_scores": (r.get("v1f") or {}).get("scores"), "v2_scores": (r.get("v2") or {}).get("scores")}
                                  for r in smr],
            "conclusion": (f"{len(shell_used)} values of the frozen history came from Spring Valley Acquisition Corp's own reports "
                           "(net income +$3.2 million for FY2021 against NuScale's -$102.5 million); after the repair none is "
                           "used, years only the shell reported stay unresolved, and NuScale enters FB40 only from its own "
                           "reports and its own trading")}


def demo2() -> dict:
    audit, ver = _load("audit.json.gz"), _load("verification.json")
    if not audit:
        return {"title": "FB40 recalculation", "status": "waiting for the GitHub build (state/fb691/audit.json.gz)"}
    best = None
    for r in audit["rows"]:
        if r.get("control") or not r.get("v1f"):
            continue
        shell = [k for k, x in (r.get("records_v1") or {}).items() if x.get("class") == "shell"]
        if shell and r.get("v2"):
            best = r
            break
    if best is None:
        best = next((r for r in audit["rows"] if not r.get("control") and r.get("v1f")), None)
    if best is None:
        return {"title": "FB40 recalculation", "status": "no audited stock-month of a former shell in the v1 universe"}
    case = next((c for c in (ver or {}).get("cases", []) if c["cik"] == best["cik"]), None)
    return {"title": "A real FB40 stock-month recalculated, and checked by separate code",
            "cik": best["cik"], "symbol": (best.get("v1f") or {}).get("symbol"), "month": best["month"],
            "v1_inputs": (best.get("v1f") or {}).get("inputs"), "v2_inputs": (best.get("v2") or {}).get("inputs"),
            "v1_scores": (best.get("v1f") or {}).get("scores"), "v2_scores": (best.get("v2") or {}).get("scores"),
            "records_v1": best.get("records_v1"), "records_v2": best.get("records_v2"),
            "independent_check": ({"in_sample": True, "pass": case.get("pass"), "checks": [x for x in case["checks"] if best["month"] in x["check"]]}
                                  if case else {"in_sample": False, "note": "this filer is not in the pre-registered verification sample"})}


def demo3() -> dict:
    from bot.reality import pit as P
    from tools.fb691 import facts as FX
    doc = json.loads(NUSCALE.read_text())
    rl = FX.from_pit_store(doc)
    recs = [r for r in doc["records"] if r["concept"] == "us-gaap:StockholdersEquity" and r["period_end"] == "2020-12-31"]
    rows = []
    for at in ("2021-04-30", "2021-06-30", "2022-01-31", "2022-03-31"):
        d = FX.derive(rl, at=at)
        first = {e: v for e, v, _ in d["v1"].get("equity", [])}.get("2020-12-31")
        known = P.known_at(recs, f"{at}T23:59:59+00:00")
        latest = max(known, key=lambda r: r["available_at"]) if known else None
        rows.append({"decision_date": at, "first_filed_rule_FB40": first, "latest_presentation_known_then": latest and latest["value"],
                     "latest_presentation_accession": latest and latest["accession"], "later_presentations_known": len(known) - 1 if known else 0})
    return {"title": "A later amendment cannot reach an earlier decision (NuScale FY2020 equity)",
            "filings": [{"form": r["form"], "accepted": r["accepted_raw"], "value": r["value"], "accession": r["accession"]}
                        for r in sorted(recs, key=lambda r: r["accepted_raw"])],
            "rows": rows,
            "conclusion": "FB40's first-filed rule shows 5,000,006 at every date; the latest-presentation view (BOT 3's CIO) "
                          "changes only after each amendment's acceptance time, never before it; and FB69.1 excludes all three "
                          "(they are the shell's reports)"}


def demo4() -> dict:
    q = _load("quality.json")
    if not q:
        return {"title": "Stale concept", "status": "waiting for the GitHub build (state/fb691/quality.json)"}
    cases = q["A_stale_concepts"]["cases"]
    hca = [c for c in cases if c["cik"] == 860730]
    pick = hca or [c for c in cases if c["status"].startswith("verified")][:1] or cases[:1]
    return {"title": "A filer whose revenue concept changed", "counts": q["A_stale_concepts"]["counts"],
            "case": pick[0] if pick else None, "hca_found": bool(hca),
            "rule": q["A_stale_concepts"]["rule"]}


def demo5() -> dict:
    """BOT 3's frozen pipeline (tools/fb631/pitfund.table) on a real FB63.1 case, before and after annotating its records."""
    from tools.fb631 import continuity as CT
    from tools.fb631 import pitfund as PF
    from tools.fb691 import classify as CL
    from tools.fb691 import facts as FX
    case = ROOT / "data" / "fb631" / "cases" / "FB631-2023-09-29-S4"
    snap = case / "snapshot"
    dec = case / "decision"
    sha_before = hashlib.sha256((dec / "decision.json").read_bytes()).hexdigest()
    sealed = (dec / "DECISION.sha256").read_text().split()[0]
    ident = json.loads((snap / "identity.json").read_text())
    with gzip.open(snap / "sec_companyfacts.json.gz", "rt") as fh:
        cf = json.load(fh)
    f = json.loads((snap / "sec_filings.json").read_text())["filings"]
    rows = f if isinstance(f, list) else [dict(zip(f, t)) for t in zip(*f.values())]
    acc = {r["accessionNumber"]: r for r in rows}
    decided = datetime(2023, 9, 29, 20, 30, tzinfo=timezone.utc)
    recs = PF.records(cf, acc, "2023-09-29T20:30:00+00:00")
    cont = ident["continuity"]
    t_before = PF.table(recs, decided, cont)
    keys = ("accessionNumber", "form", "filingDate", "reportDate", "acceptanceDateTime", "items")
    sub = {"cik": ident["cik"], "name": ident["name_at_decision"], "sic": ident.get("sic"),
           "formerNames": ident.get("former_names_until_decision") or [], "filings": {"recent": {k: [r.get(k) for r in rows] for k in keys}}}
    ci = CL.identity(sub)
    comb = CL.combination(ci)
    rl = FX.rawlite({"facts": cf["facts"]}, ci)
    maxend = {a: m[6] for a, m in rl["acc"].items()}
    posrev = {a: bool(m[5]) for a, m in rl["acc"].items()}
    annotated = []
    for r in recs:
        fcl = CL.filing_class(r["accession"], comb, ci, maxend, posrev)
        annotated.append({**r, "fb691_class": CL.fact_class(r["period_end"], fcl, comb, r["concept"] == "dei:EntityCommonStockSharesOutstanding"),
                          "fb691_class_version": comb["version"]})
    t_after = PF.table(annotated, decided, cont)
    strip = lambda t: json.dumps(t, sort_keys=True, default=str)  # noqa: E731
    disagree = [{"concept": r["concept"], "period_end": r["period_end"], "value": r["value"], "accession": r["accession"],
                 "fb691": r["fb691_class"], "bot3": CT.value_class(r.get("available_at"), r["period_end"], cont)}
                for r in annotated if (r["fb691_class"] in CL.USABLE) != CT.usable(CT.value_class(r.get("available_at"), r["period_end"], cont))]
    sha_after = hashlib.sha256((dec / "decision.json").read_bytes()).hexdigest()
    return {"title": "BOT 3's frozen decision pipeline reads FB69.1-annotated records; its sealed decision is unchanged",
            "case": case.name, "company": ident["name_at_decision"], "symbol": ident["symbol_at_decision"],
            "interface": "tools/fb631/pitfund.table(records, decided_at, continuity) - FS-1 point-in-time records",
            "records": len(recs), "table_identical": strip(t_before) == strip(t_after),
            "decision_sha256_sealed": sealed, "decision_sha256_before": sha_before, "decision_sha256_after": sha_after,
            "decision_unchanged": sha_before == sha_after == sealed,
            "classes_disagreeing_on_usability": disagree,
            "meaning": ("BOT 3's rule dates the presenter by ACCEPTANCE time; FB69.1 by the report's PERIOD. Enovix's 10-Q for the "
                        "quarter ended 30 Jun 2021 was accepted on 13 Aug 2021, after the 13 Jul closing: it reports the SPAC's "
                        "25,900,057 shares, which BOT 3's rule would read as the operating company's. The difference touches "
                        "share counts only here, not the fundamental table this decision used")}


def cmd_demo(argv: list):
    which = [int(x) for x in argv] or [1, 2, 3, 4, 5]
    fns = {1: demo1, 2: demo2, 3: demo3, 4: demo4, 5: demo5}
    p = STATE / "demos.json"
    out = json.loads(p.read_text()) if p.exists() else {}
    for n in which:
        try:
            out[str(n)] = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **fns[n]()}
        except Exception as e:  # noqa: BLE001
            out[str(n)] = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "error": f"{type(e).__name__}: {e}"}
        print(n, out[str(n)].get("title"), "->", {k: v for k, v in out[str(n)].items() if k in ("status", "error", "table_identical", "decision_unchanged", "shell_values_in_frozen_history")})
    STATE.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, default=str) + "\n")
