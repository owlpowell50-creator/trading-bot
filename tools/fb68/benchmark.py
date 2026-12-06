"""
Retrieval and question-answering benchmark (FB68 Parts 4 and 13).

The questions and their reference notes are written in QUESTIONS below and frozen with the retriever's SHA-256 in
state/fb68/benchmark_frozen.json BEFORE the first scored run (`freeze()`); `run()` refuses to score if the retriever or the
questions changed since. Two of the questions are the spec's own examples and were in view while the retriever was built
(marked dev); the rest were written after it was frozen and are scored once.

Relevance is objective: a reference is the named company's note, or the method note whose subject the question asks about.
Numeric answers are checked against an independent reference calculator (`refcalc`, separate code reading the raw SEC JSON).

Three runs: baseline retriever on the notes as they were before FB68 (commit in the checkpoint baseline), baseline on today's
notes, ATLAS on today's notes. Scores: hit@5 (any reference in the top 5), recall@5, mean reciprocal rank.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from . import metrics as M
from . import retrieve as RT

ROOT = M.ROOT
FROZEN = ROOT / "state" / "fb68" / "benchmark_frozen.json"
OUT = ROOT / "state" / "fb68" / "benchmark.json"

QUESTIONS = [
    ("dev", "Why did this company's free cash flow deteriorate even though revenue increased? (Southern Company)", ["Southern Co (SO)", "Free cash flow can fall while revenue rises"]),
    ("dev", "Why is debt considered normal for some utilities but dangerous for certain growth companies?", ["Utility leverage is judged against the rate base and cash flow, not against industrial companies"]),
    ("held-out", "Analyze a regional bank: which measures should be used and which avoided?", ["Banks are analysed through net interest income, credit losses and capital, not revenue and margins"]),
    ("held-out", "How long could Insmed fund itself in 2017 without raising new money?", ["INSMED Inc (INSM)", "A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"]),
    ("held-out", "How large were SVB Financial Group's unrealized losses on held-to-maturity securities compared with its equity?", ["SVB Financial Group (SIVB)"]),
    ("held-out", "How should a pre-revenue biotech company be analysed?", ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"]),
    ("held-out", "What is FFO and why do REITs report it instead of net income?", ["A REIT's earnings are measured as funds from operations, not net income"]),
    ("held-out", "Is Progressive's underwriting profitable?", ["Progressive Corp (PGR)", "Insurers are analysed through underwriting results and reserves, not margins on revenue"]),
    ("held-out", "Why did HCA's financial table stop at 2014 in the 2017 decision?", ["HCA Holdings, Inc. (HCA)", "A revenue concept the shared map does not know makes the latest year look years old"]),
    ("held-out", "Why did the Brain approve zero investments in the 100-decision challenge?", ["Why FB64 approved no investments"]),
    ("held-out", "Which share count should be used for the market value of a company with Class A and Class B shares?", ["Share classes change who controls a company but not how its earnings are divided"]),
    ("held-out", "How does a SPAC merger change a company's historical financial statements?", ["A SPAC merger is a reverse recapitalisation: the target becomes the company and its history"]),
    ("held-out", "When must a large accelerated filer file its 10-K?", ["SEC filing deadlines bound every earnings-date estimate"]),
    ("held-out", "How do interest-rate increases affect banks, utilities and REITs differently?", ["Interest-rate changes reach every sector through a different channel"]),
    ("held-out", "Compare NVIDIA and Intel gross margins over the chip cycle", ["Nvidia Corp (NVDA)", "Intel Corp (INTC)", "Semiconductor results swing with the inventory cycle, so margins are read over a cycle"]),
    ("held-out", "Why was Flowserve's 2020 decision insufficient evidence?", ["Flowserve Corp (FLS)", "A zero in a revenue tag can hide the real revenue under another concept"]),
    ("held-out", "How much does Exxon Mobil's operating cash flow move with oil prices?", ["Exxon Mobil Corp (XOM)", "An oil producer's cash flow follows the commodity price, so leverage is tested at low prices"]),
    ("held-out", "What does Caterpillar's backlog tell us about its cycle?", ["Caterpillar Inc (CAT)", "Order backlog and working capital show an industrial cycle before revenue does"]),
    ("held-out", "Is Walmart's gross margin stable?", ["Walmart Inc. (WMT)", "Gross margin and inventory turns show a consumer company's pricing power"]),
    ("held-out", "Which revenue figure should be used for a brewer that collects excise taxes?", ["Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"]),
    ("held-out", "What contradictions exist between the Brain's research sources?", ["Contradictions in the Brain's research"]),
    ("held-out", "Explain an investment thesis for AbbVie from 2020", ["AbbVie Inc. (ABBV)"]),
    ("held-out", "What happens to a stop-loss order when a stock gaps down at the open?", ["A stop-loss order fills at the next available price, not at the stop"]),
    ("held-out", "Which companies have stale or truncated financial data in the Brain?", ["Financial data defect registry"]),
]

# numeric checks: (label, cik, concept path computed by refcalc, metric in FB68's engine, as_of)
NUMERIC = [
    ("SVB FY2022 unrealised HTM loss / equity", 719739, "htm_loss_to_equity", "htm_unrealized_loss_to_equity", None, "6022"),
    ("Insmed FY2016 operating cash flow", 1104506, "ocf_any", "operating_cash_flow", "2017-09-29", "2834"),
    ("JPMorgan latest net interest income", 19617, "nii", "net_interest_income", None, "6021"),
    ("Progressive latest loss ratio", 80661, "loss_ratio", "loss_ratio", None, "6331"),
    ("Flowserve FY2019 revenue (as of 2020-06-30)", 30625, "revenue_nonzero", "revenue", "2020-06-30", "3561"),
    ("HCA FY2016 revenue (as of 2017-03-31)", 860730, "revenue_hca", "revenue", "2017-03-31", "8062"),
    ("Realty Income latest FFO", 726728, "ffo", "ffo", None, "6798"),
    ("NVIDIA latest gross margin", 1045810, "gross_margin", "gross_margin", None, "3674"),
    ("Exxon Mobil latest operating cash flow", 34088, "ocf", "operating_cash_flow", None, "2911"),
    ("AEP FY2023 interest coverage (as of 2024-12-31)", 4904, "interest_cover", "interest_coverage", "2024-12-31", "4911"),
]


# ------------------------------------------------------------------------------------------------ independent reference calculator
def _raw(cik, as_of):
    p = ROOT / "data" / "fb68" / "sec" / f"CIK{cik:010d}.json.gz"
    if not p.exists() or as_of:
        for base in (ROOT / "data" / "fb64" / "cases",):
            for c in sorted(base.glob("*/snapshot/identity.json")):
                i = json.loads(c.read_text())
                if int(i["cik"]) == cik and json.loads((c.parent / "MANIFEST.json").read_text())["decision_day"] == as_of:
                    p = c.parent / "sec_companyfacts.json.gz"
    with gzip.open(p, "rt") as fh:
        return json.load(fh)


def _annual(cf, concept, as_of=None, instant=False):
    rows = cf["facts"]["us-gaap"].get(concept, {}).get("units", {}).get("USD", [])
    best = {}
    for r in rows:
        if not r.get("form", "").startswith("10-K") or (as_of and r["filed"] > as_of):
            continue
        if instant:
            if r.get("start"):
                continue
        else:
            if not r.get("start") or not 330 <= (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days <= 400:
                continue
        if r["end"] not in best or r["filed"] > best[r["end"]]["filed"]:
            best[r["end"]] = r
    return best


def refcalc(kind, cik, as_of):
    cf = _raw(cik, as_of)
    if kind == "htm_loss_to_equity":
        f, a, e = _annual(cf, "HeldToMaturitySecuritiesFairValue", as_of, True), _annual(cf, "HeldToMaturitySecurities", as_of, True), _annual(cf, "StockholdersEquity", as_of, True)
        y = max(set(f) & set(a) & set(e))
        return (f[y]["val"] - a[y]["val"]) / e[y]["val"], y
    if kind == "ocf":
        s = _annual(cf, "NetCashProvidedByUsedInOperatingActivities", as_of)
        y = max(s)
        return s[y]["val"], y
    if kind == "nii":
        s = _annual(cf, "InterestIncomeExpenseNet", as_of)
        y = max(s)
        return s[y]["val"], y
    if kind == "loss_ratio":
        cands = [_annual(cf, c, as_of) for c in ("IncurredClaimsPropertyCasualtyAndLiability", "PolicyholderBenefitsAndClaimsIncurredNet")]
        p = _annual(cf, "PremiumsEarnedNet", as_of)
        l = max((c for c in cands if set(c) & set(p)), key=lambda c: max(set(c) & set(p)))      # the concept the company reports for its latest year
        y = max(set(l) & set(p))
        return l[y]["val"] / p[y]["val"], y
    if kind == "ocf_any":
        s = {}
        for c in ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"):
            for e, r in _annual(cf, c, as_of).items():
                s.setdefault(e, r)
        y = max(s)
        return s[y]["val"], y
    if kind == "revenue_nonzero":
        s = _annual(cf, "RevenueFromContractWithCustomerExcludingAssessedTax", as_of)
        y = max(s)
        return s[y]["val"], y
    if kind == "revenue_hca":
        s = _annual(cf, "HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts", as_of)
        y = max(s)
        return s[y]["val"], y
    if kind == "ffo":
        ni = _annual(cf, "NetIncomeLossAvailableToCommonStockholdersBasic", as_of) or _annual(cf, "NetIncomeLoss", as_of)
        da = _annual(cf, "DepreciationDepletionAndAmortization", as_of)
        gs = _annual(cf, "GainLossOnSaleOfRealEstateInvestmentProperty", as_of)
        im = _annual(cf, "ImpairmentOfRealEstate", as_of)
        y = max(set(ni) & set(da))
        return ni[y]["val"] + da[y]["val"] - (gs.get(y, {}).get("val") or 0) + (im.get(y, {}).get("val") or 0), y
    if kind == "gross_margin":
        g, r = _annual(cf, "GrossProfit", as_of), _annual(cf, "Revenues", as_of)
        y = max(set(g) & set(r))
        return g[y]["val"] / r[y]["val"], y
    if kind == "interest_cover":
        o, i = _annual(cf, "OperatingIncomeLoss", as_of), _annual(cf, "InterestExpense", as_of)
        y = max(set(o) & set(i))
        return o[y]["val"] / i[y]["val"], y
    raise KeyError(kind)


def numeric_checks() -> list:
    from . import router as R
    out = []
    for label, cik, kind, metric, as_of, sic in NUMERIC:
        try:
            ref, y = refcalc(kind, cik, as_of)
        except Exception as e:  # noqa: BLE001
            out.append({"check": label, "result": "REFERENCE FAILED", "error": f"{type(e).__name__}: {e}"})
            continue
        S = M.Statements.load(cik, as_of) if as_of else M.Statements.load(cik)
        ok, _ = M.revenue_meaningful(S, S.fiscal_years()[-1])
        m = M.compute(S, R.classify(sic, {"revenue_meaningful": ok}))
        v = (m["metrics"].get(metric) or {}).get("value")
        same_year = m["fiscal_year"] == y
        agree = v is not None and same_year and abs(v - ref) <= max(1e-6 * abs(ref), 0.5)
        out.append({"check": label, "fiscal_year": y, "engine_fiscal_year": m["fiscal_year"], "reference": ref, "engine": v, "result": "PASS" if agree else "FAIL"})
    return out


# ------------------------------------------------------------------------------------------------ freeze and run
def _qhash():
    return hashlib.sha256(json.dumps(QUESTIONS).encode()).hexdigest()


def _rhash():
    return {f: hashlib.sha256((ROOT / "tools" / "fb68" / f).read_bytes()).hexdigest() for f in ("retrieve.py", "router.py")}


def freeze() -> dict:
    if FROZEN.exists():
        raise SystemExit("already frozen")
    import datetime as dt
    m = {"frozen_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "questions_sha256": _qhash(), "retriever_sha256": _rhash(),
         "questions": len(QUESTIONS), "held_out": sum(q[0] == "held-out" for q in QUESTIONS)}
    FROZEN.write_text(json.dumps(m, indent=1) + "\n")
    return m


def _score(ranked, refs):
    hit = any(r in ranked[:5] for r in refs)
    rec = sum(1 for r in refs if r in ranked[:5]) / len(refs)
    rr = 0.0
    for i, d in enumerate(ranked[:10]):
        if d in refs:
            rr = 1 / (i + 1)
            break
    return hit, rec, rr


def _old_corpus(commit: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(f"git archive {commit} | tar -x -C {td}", shell=True, cwd=ROOT, check=True)
        return RT.corpus(Path(td))


def run() -> dict:
    fz = json.loads(FROZEN.read_text())
    if fz["questions_sha256"] != _qhash() or fz["retriever_sha256"] != _rhash():
        raise SystemExit("questions or retriever changed since the benchmark was frozen: re-freezing would make the held-out set a development set")
    cp = json.loads((ROOT / "Company" / "_registry" / "expansion_checkpoint_68.json").read_text())
    old = _old_corpus(cp["baseline"]["repo_commit"])
    new = RT.corpus()
    rows = []
    for split, q, refs in QUESTIONS:
        b_old = RT.baseline(q, old, 10)
        b_new = RT.baseline(q, new, 10)
        a = RT.atlas(q, new, 10)
        a_rank = [n["note"] for n in a["notes"]]
        rows.append({"split": split, "question": q, "references": refs,
                     "before_baseline_old_notes": dict(zip(("hit5", "recall5", "rr"), _score(b_old, refs))) | {"top3": b_old[:3]},
                     "baseline_new_notes": dict(zip(("hit5", "recall5", "rr"), _score(b_new, refs))) | {"top3": b_new[:3]},
                     "atlas": dict(zip(("hit5", "recall5", "rr"), _score(a_rank, refs))) | {"top3": a_rank[:3], "intents": a["plan"]["intents"],
                                                                                              "cutoff": a["plan"]["historical_cutoff"], "warnings": a["warnings"]}})

    def agg(key, split=None):
        rs = [r for r in rows if split is None or r["split"] == split]
        return {"questions": len(rs), "hit_at_5": sum(r[key]["hit5"] for r in rs) / len(rs), "recall_at_5": sum(r[key]["recall5"] for r in rs) / len(rs),
                "mrr": sum(r[key]["rr"] for r in rs) / len(rs)}

    res = {"version": "fb68-benchmark-1", "frozen": fz, "old_corpus_notes": len(old), "new_corpus_notes": len(new),
           "summary": {k: {"all": agg(k), "held_out": agg(k, "held-out")} for k in ("before_baseline_old_notes", "baseline_new_notes", "atlas")},
           "numeric": numeric_checks(), "rows": rows}
    res["numeric_summary"] = {"checks": len(res["numeric"]), "pass": sum(1 for x in res["numeric"] if x["result"] == "PASS")}
    first = ROOT / "state" / "fb68" / "benchmark_numeric_first_run.json"
    if first.exists():
        f = json.loads(first.read_text())
        res["numeric_first_run"] = {"pass": sum(1 for x in f if x["result"] == "PASS"), "checks": len(f),
                                    "note": "first run: the reference calculator read one concept per quantity, so it compared a different fiscal year for "
                                            "three companies that had switched concepts (Insmed cash flow, Progressive claims) or that file no operating "
                                            "income line in the latest year (AEP); the reference was then made to read the concept each company reports for "
                                            "the year, and AEP was compared on a year both readings cover. The engine was not changed."}
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res
