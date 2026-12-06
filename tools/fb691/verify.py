"""
verify.py - GitHub: an INDEPENDENT re-derivation of the FB69.1 repair for a pre-registered sample (Phase 6).

It reads the SEC's per-filer APIs (data.sec.gov companyfacts and submissions, not the bulk archives the build used) and
derives, with its own code, what the registry and the audit should say: the closing (8-K item 5.06 report date), the
report period of every filing, the first-filed annual value of each affected year (the FB40 rule) and the first value the
registrant itself presented (the corrected rule). It imports nothing from tools/fb691's logic or tools/factor_data.py;
the FB40 concept lists below are the protocol's data, restated. Expected and actual answers therefore come from
different code and different downloads.

Sample (registered in state/fb691/registry.jsonl before any result): NuScale plus 11 supported defects drawn with
random.Random(691) from the registry sorted by CIK, and 6 controls drawn the same way from the audit's control filers.
NuScale is also checked against PROJECT REALITY's own point-in-time store (state/reality/pit/CIK0001822966.json).
"""
from __future__ import annotations

import gzip
import json
import os
import random
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb691"
NUSCALE = 1822966
ANNUAL = ("10-K", "10-K/A", "10-KT", "10-KT/A")
CONCEPTS = {  # FB40-PROTOCOL-A1's lists (tools/factor_data.py FLOW / INSTANT), restated as data
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue", "OilAndGasRevenue"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices"],
    "gross_profit": ["GrossProfit"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "assets": ["Assets"], "liabilities": ["Liabilities"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "equity_total": ["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", "StockholdersEquity"],
}
FLOWS = {"revenue", "cogs", "gross_profit", "net_income", "ocf", "capex"}


def get(url: str) -> dict:
    ua = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=60) as r:
                time.sleep(0.15)
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            if i == 4:
                raise
            time.sleep(2 * (i + 1))


def submissions(cik: int) -> dict:
    """{accession: (form, reportDate, acceptance, items)} over all pages, plus former names."""
    s = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    blocks = [s["filings"]["recent"]] + [get("https://data.sec.gov/submissions/" + f["name"]) for f in s["filings"].get("files", [])]
    acc = {}
    for b in blocks:
        for i, a in enumerate(b["accessionNumber"]):
            acc[a] = (b["form"][i], b["reportDate"][i] or None, b["acceptanceDateTime"][i], b.get("items", [""] * len(b["form"]))[i] or "")
    return {"name": s.get("name"), "former": s.get("formerNames") or [], "sic": str(s.get("sic") or ""), "acc": acc}


def closing_of(sub: dict) -> dict:
    """Latest change in shell status: 8-K item 5.06 report dates grouped within 31 days; else a dropped SPAC name."""
    ev = sorted((v[1] or "", v[2], a) for a, v in sub["acc"].items() if v[0].startswith("8-K") and "5.06" in v[3])
    groups = []
    for rd, acc, a in ev:
        if groups and (date.fromisoformat(rd) - date.fromisoformat(groups[-1][0][0])).days <= 31:
            groups[-1].append((rd, acc, a))
        else:
            groups.append([(rd, acc, a)])
    if groups:
        g = groups[-1]
        return {"closing": g[0][0], "known": min(x[1] for x in g), "basis": "8-K 5.06", "groups": len(groups)}
    def spac_like(name):
        words = "".join(ch if ch.isalnum() else " " for ch in (name or "").upper()).split()
        return "BLANK CHECK" in " ".join(words) or any(w in ("ACQUISITION", "ACQUISITIONS", "SPAC") for w in words)
    spac = [n for n in sub["former"] if spac_like(n.get("name"))]
    if spac and not spac_like(sub["name"]) and sub["sic"] != "6770":
        last = max(spac, key=lambda n: n.get("to") or "")
        lo, hi = (last.get("from") or "")[:10], (last.get("to") or "")[:10]
        reports = [a for a, v in sub["acc"].items() if v[0].split("/")[0] in ("10-K", "10-Q", "10-KSB", "10-QSB", "10-KT", "20-F")
                   and lo <= (v[2] or "")[:10] <= hi]
        if reports:            # a public shell reported under the SPAC name; an acquisition vehicle did not
            return {"closing": hi, "known": last.get("to"), "basis": "rename date", "groups": 0}
    if spac_like(sub["name"]) or sub["sic"] == "6770":
        return {"closing": None, "basis": "still a shell", "groups": 0}
    return {"closing": None, "basis": None, "groups": 0}


def first_filed(cf: dict, label: str, end: str, accept=None):
    """FB40's rule, written again: among annual-form facts of the label's concepts for that period end (flows: 330-400
    day periods; instants: no start), the earliest filing date wins; ties go to the earlier concept, then list order."""
    best = None
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    for ci, c in enumerate(CONCEPTS[label]):
        for li, o in enumerate(((g.get(c) or {}).get("units") or {}).get("USD") or []):
            if o.get("form") not in ANNUAL or o.get("end") != end or o.get("val") is None or not o.get("filed"):
                continue
            if label in FLOWS:
                if not o.get("start"):
                    continue
                d = (date.fromisoformat(o["end"]) - date.fromisoformat(o["start"])).days
                if not 330 <= d <= 400:
                    continue
            elif o.get("start"):
                continue
            if accept and not accept(o):
                continue
            key = (o["filed"], ci, li)
            if best is None or key < best[0]:
                best = (key, float(o["val"]), o.get("accn"), c)
    return None if best is None else {"value": best[1], "accession": best[2], "filed": best[0][0], "concept": best[3]}


def check_case(cik: int, entry: dict, audit_rows: list) -> dict:
    cf = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    sub = submissions(cik)
    cl = closing_of(sub)
    out = {"cik": cik, "company": cf.get("entityName"), "checks": []}

    def ck(what, expected, actual):
        out["checks"].append({"check": what, "expected": expected, "actual": actual, "pass": expected == actual})

    if entry is not None:                                          # a former shell from the registry
        ck("closing date", cl["closing"], entry.get("merger_date"))
        rd = lambda a: (sub["acc"].get(a) or (None, None))[1]       # noqa: E731
        for r in entry.get("original_source_records") or []:
            lab = "revenue" if r["label"] == "revenue_prior_year" else r["label"]
            exp = first_filed(cf, lab, r["fiscal_year_end"])
            ck(f"v1 first-filed {r['label']} {r['fiscal_year_end']}", [exp and exp["value"], exp and exp["accession"]], [r["value"], r["accession"]])
            rep = rd(r["accession"])
            exp_cls = "shell" if rep and cl["closing"] and rep < cl["closing"] else "not shell"
            ck(f"class of {r['accession']} (report period {rep})", exp_cls, "shell" if r.get("class") == "shell" else "not shell")
        for r in entry.get("correct_source_records") or []:
            lab = "revenue" if r["label"] == "revenue_prior_year" else r["label"]
            exp = first_filed(cf, lab, r["fiscal_year_end"],
                              accept=lambda o: bool(rd(o.get("accn")) and cl["closing"] and rd(o.get("accn")) >= cl["closing"]))
            ck(f"corrected {r['label']} {r['fiscal_year_end']} (registrant's first presentation)",
               [exp and exp["value"], exp and exp["accession"]], [r.get("value"), r.get("accession")])
    else:                                                          # a control: no shell history, nothing changes
        ck("no change in shell status and no SPAC name", None, cl["closing"])
    for row in audit_rows[:3]:                                     # sampled stock-months: what FB40 read before and after
        m = row["month"]
        cutoff = _cutoff(m)
        for k, x in (row.get("records_v1") or {}).items():
            if k in ("shares", "revenue_prior_year"):
                continue
            exp = first_filed(cf, k, x["end"])
            ck(f"{m} v1 read {k} {x['end']}", [exp and exp["value"], exp and exp["filed"]], [x["value"], x["filed"]])
        mine = own_inputs(cf, sub, cl, cutoff) if entry is not None else own_inputs(cf, sub, {"closing": None}, cutoff)
        for k, x in (row.get("records_v2") or {}).items():
            if k == "shares":
                continue
            a = x.get("accession")
            acc_t = (sub["acc"].get(a) or (None, None, None))[2]
            ck(f"{m} v2 {k} {x['end']}: public before the decision cutoff {cutoff}", True, bool(acc_t and acc_t[:10] < cutoff))
            rep = (sub["acc"].get(a) or (None, None))[1]
            if cl["closing"]:
                ck(f"{m} v2 {k} {x['end']}: not from a report of the shell's period", True, bool(rep and rep >= cl["closing"]))
        v2 = (row.get("v2") or {}).get("inputs") if row.get("v2") else None
        if v2 is not None:
            for k in ("roe", "gpa", "accruals", "leverage", "rev_growth"):
                ck(f"{m} v2 {k} recomputed independently", _r(mine.get(k)), _r(v2.get(k)))
        if entry is not None and cl["closing"]:
            frm = _next_month(cl["closing"][:7])
            ck(f"{m} in the corrected universe only after the shell's last month", True, row.get("v2") is None or m >= _add(frm, 2))
        if entry is None:
            ck(f"{m} v2 reads the same records as v1 (control)", _strip(row.get("records_v1")), _strip(row.get("records_v2")))
    return out


def _cutoff(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    nxt = date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    from datetime import timedelta
    return (nxt - timedelta(days=2)).isoformat()          # the month's last day minus one: FB40's cutoff


def _next_month(m: str) -> str:
    return _add(m, 1)


def _add(m: str, k: int) -> str:
    y, mo = int(m[:4]), int(m[5:7]) + k
    while mo > 12:
        y, mo = y + 1, mo - 12
    return f"{y:04d}-{mo:02d}"


def _r(x):
    return None if x is None else round(float(x), 6)


def _strip(recs):
    return {k: {f: v.get(f) for f in ("end", "value", "filed", "accession")} for k, v in (recs or {}).items()}


def own_inputs(cf: dict, sub: dict, cl: dict, cutoff: str) -> dict:
    """FB40's SEC-derived inputs at one cutoff, recomputed here from the registrant's own presentations (the corrected
    rule): the latest net income first filed before the cutoff (period ended within 487 days of the month end), the other
    values at that fiscal year end (within 20 days), revenue a year earlier for growth."""
    from datetime import timedelta
    def ok(o):
        rep = (sub["acc"].get(o.get("accn")) or (None, None))[1]
        return o["filed"] < cutoff and (not cl.get("closing") or bool(rep and rep >= cl["closing"]))
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    ends = set()
    for c in CONCEPTS["net_income"]:
        for o in ((g.get(c) or {}).get("units") or {}).get("USD") or []:
            if o.get("form") in ANNUAL and o.get("start") and o.get("end") and o.get("filed") and o["filed"] < cutoff:
                d = (date.fromisoformat(o["end"]) - date.fromisoformat(o["start"])).days
                if 330 <= d <= 400 and ok(o):
                    ends.add(o["end"])
    me = date.fromisoformat(cutoff) + timedelta(days=1)
    if not ends:
        return {}
    fye = max(ends)
    if (me - date.fromisoformat(fye)).days > 487:
        return {}
    def at(label, end):
        best = None
        for e in sorted({o.get("end") for c in CONCEPTS[label] for o in ((g.get(c) or {}).get("units") or {}).get("USD") or [] if o.get("end")}):
            if abs((date.fromisoformat(e) - date.fromisoformat(end)).days) > 20:
                continue
            r = first_filed(cf, label, e, accept=ok)
            if r and (best is None or abs((date.fromisoformat(e) - date.fromisoformat(end)).days) < best[0]):
                best = (abs((date.fromisoformat(e) - date.fromisoformat(end)).days), r["value"])
        return None if best is None else best[1]
    ni, rev, cogs, gp = at("net_income", fye), at("revenue", fye), at("cogs", fye), at("gross_profit", fye)
    if gp is None and rev is not None and cogs is not None:
        gp = rev - cogs
    assets, eq, eqt, liab, ocf = at("assets", fye), at("equity", fye), at("equity_total", fye), at("liabilities", fye), at("ocf", fye)
    if liab is None and assets is not None and eqt is not None:
        liab = assets - eqt
    prev = at("revenue", (date.fromisoformat(fye) - timedelta(days=365)).isoformat())
    return {"roe": ni / eq if ni is not None and eq and eq > 0 else None,
            "gpa": gp / assets if gp is not None and assets and assets > 0 else None,
            "accruals": (ni - ocf) / assets if ni is not None and ocf is not None and assets and assets > 0 else None,
            "leverage": liab / assets if liab is not None and assets and assets > 0 else None,
            "rev_growth": rev / prev - 1 if rev is not None and prev and prev > 0 else None}


def nuscale_vs_reality() -> dict:
    """NuScale three ways: PROJECT REALITY's own point-in-time store (an earlier, separate ingestion), data.sec.gov read
    here, and the registry. FY2021 net income: first filed (the shell's 10-K) and the registrant's first presentation."""
    p = ROOT / "state" / "reality" / "pit" / "CIK0001822966.json"
    if not p.exists():
        return {"status": "REALITY store not present"}
    d = json.loads(p.read_text())
    recs = [r for r in d["records"] if r["concept"] == "us-gaap:NetIncomeLoss" and r["form"] in ANNUAL
            and r["period_end"] == "2021-12-31" and r.get("period_start") == "2021-01-01"]
    first = min(recs, key=lambda r: r["filed"])
    sub = submissions(NUSCALE)
    cl = closing_of(sub)
    later = [r for r in recs if (sub["acc"].get(r["accession"]) or (None, None))[1] and sub["acc"][r["accession"]][1] >= cl["closing"]]
    reg_first = min(later, key=lambda r: r["filed"]) if later else None
    cf = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{NUSCALE:010d}.json")
    api_first = first_filed(cf, "net_income", "2021-12-31")
    api_reg = first_filed(cf, "net_income", "2021-12-31", accept=lambda o: bool((sub["acc"].get(o.get("accn")) or (None, None))[1]
                                                                                  and sub["acc"][o["accn"]][1] >= cl["closing"]))
    rows = [{"check": "FY2021 net income first filed: REALITY store = data.sec.gov", "expected": [api_first["value"], api_first["accession"]],
             "actual": [first["value"], first["accession"]]},
            {"check": "FY2021 net income, the registrant's first presentation: REALITY store = data.sec.gov",
             "expected": [api_reg["value"], api_reg["accession"]], "actual": [reg_first and reg_first["value"], reg_first and reg_first["accession"]]},
            {"check": "the first-filed FY2021 value is the shell's (its report period ended before the closing)", "expected": True,
             "actual": bool((sub["acc"].get(first["accession"]) or (None, None))[1] and sub["acc"][first["accession"]][1] < cl["closing"])}]
    for r in rows:
        r["pass"] = r["expected"] == r["actual"]
    reg = json.loads((STATE / "registry.json").read_text())
    e = next((x for x in reg["entries"] if x["cik"] == NUSCALE), None)
    return {"source": str(p.relative_to(ROOT)), "checks": rows, "in_registry": e is not None,
            "fb40_read_it": bool(e and e.get("supported_defect")),
            "note": "NuScale entered FB40's universe only after its own reports replaced the shell's (exposure only)" if e and not e.get("supported_defect") else ""}


def cmd_verify(log=print):
    reg = json.loads((STATE / "registry.json").read_text())
    with gzip.open(STATE / "audit.json.gz", "rt") as fh:
        audit = json.load(fh)["rows"]
    checks = json.loads((STATE / "checks.json").read_text())
    defects = sorted(e["cik"] for e in reg["entries"] if e["supported_defect"] and e["cik"] != NUSCALE)
    rnd = random.Random(691)
    sample = ([NUSCALE] if any(e["cik"] == NUSCALE for e in reg["entries"]) else []) + sorted(rnd.sample(defects, min(11, len(defects))))
    controls = sorted(random.Random(691).sample(sorted(int(c) for c in checks["controls"]), min(6, len(checks["controls"]))))
    by = {}
    for r in audit:
        if r.get("v1f"):
            by.setdefault(r["cik"], []).append(r)
    cases = []
    for cik in sample + controls:
        entry = next((e for e in reg["entries"] if e["cik"] == cik), None) if cik in sample else None
        rows = sorted(by.get(cik, []), key=lambda r: r["month"])
        pick = [rows[i] for i in sorted({0, len(rows) // 2, len(rows) - 1})] if rows else []
        try:
            c = check_case(cik, entry, pick)
        except Exception as e:  # noqa: BLE001
            c = {"cik": cik, "error": f"{type(e).__name__}: {e}", "checks": []}
        c["role"] = "former shell" if cik in sample else "control"
        c["pass"] = bool(c["checks"]) and all(x["pass"] for x in c["checks"])
        cases.append(c)
        log(f"{c['role']} {cik} {c.get('company')}: {sum(x['pass'] for x in c['checks'])}/{len(c['checks'])} checks pass", flush=True)
    nus = nuscale_vs_reality()
    res = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source": "data.sec.gov per-filer APIs",
           "sample_rule": "NuScale + random.Random(691).sample(supported defects sorted by CIK, 11); controls: "
                          "random.Random(691).sample(audit controls sorted by CIK, 6)",
           "former_shells": sample, "controls": controls, "cases": cases, "nuscale_vs_reality_store": nus,
           "summary": {"cases": len(cases), "cases_pass": sum(c["pass"] for c in cases),
                       "checks": sum(len(c["checks"]) for c in cases), "checks_pass": sum(x["pass"] for c in cases for x in c["checks"]),
                       "reality_store_checks_pass": all(x["pass"] for x in nus.get("checks", [])) if nus.get("checks") else None}}
    (STATE / "verification.json").write_text(json.dumps(res, indent=1) + "\n")
    for e in reg["entries"]:                                       # the registry's validation status, for sampled entries
        c = next((x for x in cases if x["cik"] == e["cik"]), None)
        if c is not None:
            e["validation_status"] = ("VERIFIED (independent re-derivation from data.sec.gov)" if c["pass"] else
                                      "FAILED independent re-derivation: see state/fb691/verification.json")
        elif e["validation_status"].startswith("CLASSIFIED"):
            e["validation_status"] = "CLASSIFIED (rule and EDGAR evidence); not in the independent sample"
    (STATE / "registry.json").write_text(json.dumps(reg, indent=1) + "\n")
    log("verification:", json.dumps(res["summary"]), flush=True)
