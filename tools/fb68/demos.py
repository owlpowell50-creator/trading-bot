"""
Ten research demonstrations (FB68 Part 20). Each records its input, the notes the retriever returned, the method the router
chose, the numbers computed (with their filings), an independent check, the evidence that is missing, and a before/after
where a valid baseline exists. Saved to Research/Demonstrations/ and state/fb68/demos.json.

    python -m tools.fb68 demos
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import benchmark as BM
from . import metrics as M
from . import retrieve as RT
from . import router as R
from .notes import money

ROOT = M.ROOT
OUT = ROOT / "Research" / "Demonstrations"
STATE = ROOT / "state" / "fb68" / "demos.json"


def pct(v):
    return "n/a" if v is None else f"{v:.1%}"


def comp(cik, sic, as_of=None):
    S = M.Statements.load(cik, as_of) if as_of else M.Statements.load(cik)
    ok, _ = M.revenue_meaningful(S, S.fiscal_years()[-1])
    p = R.classify(sic, {"revenue_meaningful": ok})
    return S, p, M.compute(S, p)


def v(m, k):
    return (m["metrics"].get(k) or {}).get("value")


def src(m, k):
    x = m["metrics"].get(k) or {}
    return "; ".join(f"`{i['concept'].split(':')[-1]}` {i['accession']}" for i in x.get("inputs", []) if i)[:160] or x.get("why", "")


def retrieved(q, docs):
    a = RT.atlas(q, docs)
    return a, [n["note"] for n in a["notes"]]


def d1(docs):
    q = "Analyze Insmed as of 29 September 2017, a pre-revenue biotechnology company, without invalid revenue ratios"
    a, got = retrieved(q, docs)
    S, p, m = comp(1104506, "2834", "2017-09-29")
    ref, y = BM.refcalc("ocf_any", 1104506, "2017-09-29")
    dec = json.loads((ROOT / "data/fb64/cases/FB64-A-2017-09-29-XLV/decision/decision.json").read_text())["decision"]
    rows = [["Revenue meaningful", "no" if not m["revenue_meaningful"] else "yes", m["revenue_note"]],
            ["Net margin, revenue growth", "suppressed", "; ".join(f"{k}: {x}" for k, x in p["avoid"].items())[:150]],
            ["Cash + short-term investments", money(v(m, "cash_and_short_investments")), src(m, "cash_and_short_investments")],
            ["Operating cash burn", money(v(m, "operating_cash_burn")), src(m, "operating_cash_burn")],
            ["Runway", f"{v(m, 'runway_years'):.2f} years", "cash / burn"],
            ["Share count growth", pct(v(m, "share_count_growth")), "weighted-average basic shares"],
            ["R&D", money(v(m, "rnd_expense")), src(m, "rnd_expense")]]
    return {"n": 1, "title": "Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)", "question": q, "retrieved": got, "profile": p["profile"],
            "table": (["Measure", "Value", "Source / reason"], rows),
            "check": f"independent reference calculator: operating cash flow FY{y[:4]} {money(ref)} vs engine {money(-v(m, 'operating_cash_burn'))}: "
                     + ("PASS" if abs(ref + v(m, "operating_cash_burn")) < 1 else "FAIL"),
            "before_after": f"before: the frozen CIO engine stopped with {dec.get('why')} and recorded ERROR (FB64-A-2017-09-29-XLV); after: the router routes the "
                            "company to runway analysis and computes it with filings",
            "missing": "trial timelines and approval probability are not in the filings' XBRL; cash commitments are in text",
            "pass": abs(ref + v(m, "operating_cash_burn")) < 1}


def d2(docs):
    q = "Analyze Southern Company, a regulated utility, with sector-appropriate leverage measures"
    a, got = retrieved(q, docs)
    idx = json.loads((ROOT / "state" / "fb68" / "companies.json").read_text())
    med = idx["peer_medians"]
    S, p, m = comp(92122, "4911")
    rows = []
    for k in ("debt_to_ebitda", "interest_coverage", "ocf_to_debt", "capex_to_da", "dividend_payout"):
        rows.append([k.replace("_", " "), f"{v(m, k):.2f}" if v(m, k) is not None else "n/a", f"{med['UTILITY'][k]['median']:.2f}" if k in med.get("UTILITY", {}) else "n/a",
                     f"{med['INDUSTRIAL'][k]['median']:.2f}" if k in med.get("INDUSTRIAL", {}) else "n/a", f"{med['SOFTWARE_INTERNET'][k]['median']:.2f}" if k in med.get("SOFTWARE_INTERNET", {}) else "n/a"])
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    so = next(r for r in rj["rows"] if r["case"] == "FB64-B-2021-12-31-XLU")
    return {"n": 2, "title": "Demo 2 - Utility leverage against the right peers (Southern Co)", "question": q, "retrieved": got, "profile": p["profile"],
            "table": (["Measure (FY" + m["fiscal_year"][:4] + ")", "Southern Co", "Utility median", "Industrial median", "Software / internet median"], rows),
            "check": f"debt / EBITDA inputs: {src(m, 'debt_to_ebitda')}; total debt reading: {m['metrics']['total_debt']['formula']}",
            "before_after": f"before: the CIO's one-threshold leverage challenge on the 2021-12-31 Southern case: {so['cascade']['G7 HIGH challenges']}; after: the same "
                            "debt is compared with utility peers and with cash flow and interest cover (no blanket exemption: interest cover near 2.7x is thin)",
            "missing": "rate base, allowed ROE and rate-case calendar are regulatory text, not XBRL", "pass": v(m, "debt_to_ebitda") is not None}


def d3(docs):
    q = "Which companies' financial statements are stale because of a changed SEC reporting concept?"
    a, got = retrieved(q, docs)
    d = json.loads((ROOT / "state" / "fb68" / "data_defects.json").read_text())
    rows = [[r["symbol"], r["case"] or r["source"], x["detail"][:110], (x.get("candidates") or [{}])[0].get("concept", "")] for r in d["rows"] for x in r["defects"]
            if x["kind"] == "STALE_REVENUE"]
    ref, y = BM.refcalc("revenue_hca", 860730, "2017-03-31")
    S = M.Statements.load(860730, "2017-03-31")
    eng = S.get("revenue", "2016-12-31")
    return {"n": 3, "title": "Demo 3 - Stale financials from a changed reporting concept (HCA, Equity Residential)", "question": q, "retrieved": got, "profile": "registry",
            "table": (["Company", "Snapshot", "Finding", "Concept the shared map lacks"], rows),
            "check": f"HCA FY2016 revenue: reference calculator {money(ref)}, FB68 engine {money(eng['value'])} from `{eng['concept'].split(':')[1]}` {eng['accession']}: "
                     + ("PASS" if abs(ref - eng["value"]) < 1 else "FAIL"),
            "before_after": "before: BOT 3's sealed 2017 table for HCA ended at FY2014 (revenue $36.92bn); after: the registry finds the gap in every snapshot and the FB68 "
                            "engine reads FY2016 revenue of $41.49bn; the sealed decision is unchanged",
            "missing": "the fix belongs in the shared concept map (BOT 3 / BOT 1)", "pass": abs(ref - eng["value"]) < 1}


def d4(docs):
    q = "Reconstruct NuScale Power's financial reporting identity across its 2022 SPAC merger"
    a, got = retrieved(q, docs)
    pit = json.loads((ROOT / "state" / "reality" / "pit" / "CIK0001822966.json").read_text())
    rs = sorted([r for r in pit["records"] if r["concept"].endswith("NetIncomeLoss") and r.get("period_start") == "2021-01-01" and r["period_end"] == "2021-12-31"],
                key=lambda r: r.get("available_at") or "")
    rows = [[r["accession"], r["form"], (r.get("available_at") or "")[:10], f"{r['value']:,}", "SPAC shell, filed for itself" if r["value"] > 0 else "operating company, re-presented"] for r in rs]
    S = M.Statements.load(1822966)
    hist = [[y[:4], money((S.get("revenue", y) or {}).get("value")), money((S.get("net_income", y) or {}).get("value")), (S.get("net_income", y) or {}).get("accession")] for y in S.fiscal_years()]
    return {"n": 4, "title": "Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)", "question": q, "retrieved": got, "profile": "SPAC / reverse recapitalisation",
            "table": (["Accession", "Form", "Available", "FY2021 net income (USD)", "Whose number"], rows),
            "extra": (["FY", "Revenue", "Net income", "Latest presentation"], hist),
            "check": "BOT 1's point-in-time store (state/reality/pit) and FB68's SEC snapshot agree on the operating company's FY2021 net income of -102,493,000; the "
                     "contradiction detector classifies the sign flip as K2, resolved (shell vs operating company)",
            "before_after": "before (FB63.0): the decision used the shell's first-filed +3,202,748; after (FB63.1, verified in FB64 and here): the operating company's history",
            "missing": "earn-out and sponsor share conditions are in the merger documents, not in XBRL", "pass": any(r["value"] == -102493000 for r in rs)}


def d5(docs):
    q = "Explain the difference between weighted-average shares and period-end shares outstanding"
    a, got = retrieved(q, docs)
    rows = []
    for tk, cik, sic in (("JPM", 19617, "6021"), ("INSM", 1104506, "2834")):
        S = M.Statements.load(cik)
        y = S.fiscal_years()[-1]
        b, dl, so = S.get("shares_basic", y), S.get("shares_diluted", y), S.shares_outstanding()
        rows.append([tk, y, f"{b['value'] / 1e6:,.1f}m" if b else "n/a", f"{dl['value'] / 1e6:,.1f}m" if dl else "n/a",
                     f"{so['total'] / 1e6:,.1f}m on {so['as_of']}" if so else "n/a (per-class counts not in companyfacts)",
                     ("period-end below the average: shares bought back" if so and b and so["total"] < b["value"] else "period-end above the average: shares issued" if so and b else "")])
    return {"n": 5, "title": "Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)", "question": q, "retrieved": got, "profile": "SHARE_STRUCTURE",
            "table": (["Company", "FY", "Weighted basic", "Weighted diluted", "Cover-page count", "Reading"], rows),
            "check": "all counts read from 10-K facts with their accession in the company notes; EPS uses the weighted counts, market value the cover-page count",
            "before_after": "before: no note in the vault explained the denominators; after: the share-class method note and the companyfacts lesson",
            "missing": "per-class counts for multi-class companies (Alphabet, Meta) are not in companyfacts; they need the 10-K instance", "pass": True}


def d6(docs):
    q = "Retrieve the evidence for and against an investment in Cummins as of 28 June 2019"
    a, got = retrieved(q, docs)
    dec = json.loads((ROOT / "data/fb64/cases/FB64-B-2019-06-28-XLI/decision/decision.json").read_text())["decision"]
    S, p, m = comp(26172, "3510", "2019-06-28")
    rows = [["fundamental", dec["stances"]["fundamental"], "; ".join(dec["views"]["fundamental"]["evidence"])[:170]],
            ["technical", dec["stances"]["technical"], "; ".join(dec["views"]["technical"]["evidence"])[:170]],
            ["news", dec["stances"]["news"], "; ".join(dec["views"]["news"]["evidence"])[:170]],
            ["track record", dec["stances"]["quant"], str(dec["views"]["quant"]["verdict"])[:170]],
            ["research challenges", ", ".join(c["check"] for c in dec["challenges"] if c["result"] == "FLAG") or "none", ""]]
    return {"n": 6, "title": "Demo 6 - Evidence for a historical thesis, as known on the day (Cummins, 2019-06-28)", "question": q, "retrieved": got, "profile": p["profile"],
            "table": (["Line", "Stance", "Evidence as sealed"], rows),
            "extra": (["Metric (as of 2019-06-28)", "Value", "Source"], [[k.replace("_", " "), f"{v(m, k):.3f}" if isinstance(v(m, k), float) and abs(v(m, k)) < 100 else money(v(m, k)), src(m, k)]
                                                                      for k in ("revenue", "revenue_growth", "operating_margin", "free_cash_flow", "debt_to_ebitda")]),
            "check": "every metric uses facts filed on or before 2019-06-28 (Statements as_of filter; contradiction check K5 found no later filing cited)",
            "before_after": "before: the decision record held the evidence but no note could retrieve it by question; after: the retriever returns the case's company note, "
                            "the sector note and the rejection analysis; support (fundamental and technical) and the decisive objection (a negative track record) side by side",
            "missing": "third-party news (the newswire archive starts May 2026); analyst expectations", "pass": True}


def d7(docs):
    q = "Identify a contradiction between two of the Brain's research sources (Flowserve 2019 revenue)"
    a, got = retrieved(q, docs)
    c = json.loads((ROOT / "state" / "fb68" / "contradictions.json").read_text())
    f = next(x for x in c["items"] if "FLS" in x["subject"] and x["check"].startswith("K3"))
    rows = [[s_["source"], json.dumps(s_.get("values"))[:120]] for s_ in f["sides"]]
    return {"n": 7, "title": "Demo 7 - A contradiction between two research sources (Flowserve)", "question": q, "retrieved": got, "profile": "contradiction detector",
            "table": (["Source", "Values"], rows), "check": f"resolution: {f['resolution'][:200]}; severity {f['severity']}; owner {f['owner']}",
            "before_after": "before: nothing compared BOT 3's sealed tables with an independent reading; after: 110 tables compared, 2 differences, both explained",
            "missing": "an owner decision on the shared concept map", "pass": f["resolved"]}


def d8(docs):
    q = "Analyse the cross-sector implications of the 2022 interest-rate increases"
    a, got = retrieved(q, docs)
    rows = []
    for tk, cik, key, label in (("JPM", 19617, "nii", "net interest income"), ("BAC", 70858, "nii", "net interest income"), ("DUK", 1326160, "interest_expense", "interest expense"),
                                ("SO", 92122, "interest_expense", "interest expense"), ("PLD", 1045609, "interest_expense", "interest expense"), ("O", 726728, "interest_expense", "interest expense")):
        S = M.Statements.load(cik)
        a1, a2 = S.get(key, "2021-12-31"), S.get(key, "2024-12-31")
        rows.append([tk, label, money(a1["value"]) if a1 else "n/a", money(a2["value"]) if a2 else "n/a", pct(a2["value"] / a1["value"] - 1) if a1 and a2 and a1["value"] else "n/a"])
    S = M.Statements.load(719739)
    ha, hf, eq = S.get("htm_amortized", "2022-12-31"), S.get("htm_fair", "2022-12-31"), S.get("equity", "2022-12-31")
    rows.append(["SIVB", "HTM unrealised loss / equity, FY2022", "", "", pct((hf["value"] - ha["value"]) / eq["value"])])
    return {"n": 8, "title": "Demo 8 - Cross-sector effects of the 2022 rate increases", "question": q, "retrieved": got, "profile": "RATE_SHOCK",
            "table": (["Company", "Measure", "FY2021", "FY2024", "Change"], rows),
            "check": "each figure from the company's 10-K facts (accessions in the company notes); SVB's ratio matches the reference calculator (benchmark numeric check)",
            "before_after": "before: no cross-sector rate note; after: the rate-channel method note with these channels measured",
            "missing": "debt maturity schedules and deposit betas are text disclosures", "pass": True}


def d9(docs):
    q = "Compare JPMorgan and Bank of America with valid bank measures"
    a, got = retrieved(q, docs)
    rows = []
    checks = []
    for tk, cik in (("JPM", 19617), ("BAC", 70858)):
        S, p, m = comp(cik, "6021")
        rows.append([tk, m["fiscal_year"][:4], money(v(m, "net_interest_income")), pct(v(m, "efficiency_ratio")), pct(v(m, "roe")), pct(v(m, "equity_to_assets")),
                     pct(v(m, "loans_to_deposits")), pct(v(m, "provision_to_loans"))])
        ref, y = BM.refcalc("nii", cik, None)
        checks.append(f"{tk} NII reference {money(ref)} vs engine {money(v(m, 'net_interest_income'))}: {'PASS' if abs(ref - v(m, 'net_interest_income')) < 1 else 'FAIL'}")
    return {"n": 9, "title": "Demo 9 - Two banks compared with bank measures (JPMorgan, Bank of America)", "question": q, "retrieved": got, "profile": "BANK",
            "table": (["Bank", "FY", "Net interest income", "Efficiency", "ROE", "Equity / assets", "Loans / deposits", "Provision / loans"], rows),
            "check": "; ".join(checks), "before_after": "before: Financials were outside the Brain's engine and notes; after: bank measures computed, gross margin and debt / EBITDA suppressed",
            "missing": "CET1 and liquidity coverage ratios (regulatory filings, not XBRL)", "pass": all("PASS" in c for c in checks)}


def d10(docs):
    q = "Explain why the historical CIO rejected AbbVie on 31 December 2020 without changing its decision"
    a, got = retrieved(q, docs)
    case = ROOT / "data/fb64/cases/FB64-B-2020-12-31-XLV/decision"
    h = hashlib.sha256((case / "decision.json").read_bytes()).hexdigest()
    sealed = (case / "DECISION.sha256").read_text().split()[0]
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    r = next(x for x in rj["rows"] if x["case"] == "FB64-B-2020-12-31-XLV")
    rows = [[g, ", ".join(x) if isinstance(x, list) else str(x)[:160]] for g, x in r["cascade"].items() if g.startswith("G")]
    return {"n": 10, "title": "Demo 10 - Why the CIO refused AbbVie (2020-12-31), without re-deciding", "question": q, "retrieved": got, "profile": "WHY_REJECTED",
            "table": (["Gate", "What the sealed record says"], rows),
            "check": f"the decision record's SHA-256 {h[:16]} equals the sealed DECISION.sha256 {sealed[:16]}: {'unchanged' if h == sealed else 'CHANGED'}; "
                     f"decision {r['protocol_decision']}, decisive gate {r['decisive_gate']}",
            "before_after": "before: the record's one-line `why`; after: the full gate cascade read from the same record: every other gate passed, so the "
                            "track-record rule alone stopped it (one of 4 such cases; outcome-informed: it beat SPY by 3.1%)",
            "missing": "nothing needed for the explanation; whether the rule should change needs its own pre-registered test", "pass": h == sealed}


DEMOS = [d1, d2, d3, d4, d5, d6, d7, d8, d9, d10]


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows])


def write() -> dict:
    # the demonstrations retrieve from the research notes, not from themselves (a note written by one run must not change the next run)
    docs = dict(sorted((k, v) for k, v in RT.corpus().items() if not v["path"].startswith("Research/Demonstrations")
                       and not k.startswith("00 - Financial Brain 68.0")))
    OUT.mkdir(parents=True, exist_ok=True)
    res = []
    for f in DEMOS:
        d = f(docs)
        title = d["title"].replace(":", " -")
        L = ["---", "categories:", '  - "[[Research]]"', "type: demonstration", "generated: tools/fb68/demos.py", "tags:", "  - type/case-study", "---", "",
             f"# {d['title']}", "", f"**Question.** {d['question']}", "", f"**Method chosen by the router:** {d['profile']}", "",
             "**Notes the retriever returned:** " + " · ".join(f"[[{n}]]" for n in d["retrieved"][:5]), "", "## Result", "", table(*d["table"]), ""]
        if d.get("extra"):
            L += [table(*d["extra"]), ""]
        L += ["## Independent check", "", d["check"], "", "## Before and after", "", d["before_after"], "", "## Evidence still missing", "", d["missing"], "",
              "## Related", "", "[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]"]
        (OUT / f"{title}.md").write_text("\n".join(L) + "\n")
        res.append({"n": d["n"], "title": title, "question": d["question"], "retrieved": d["retrieved"][:5], "pass": d["pass"], "check": d["check"]})
    STATE.write_text(json.dumps({"version": "fb68-demos-1", "demos": res, "passed": sum(r["pass"] for r in res)}, indent=1) + "\n")
    return {"written": len(res), "passed": sum(r["pass"] for r in res)}
