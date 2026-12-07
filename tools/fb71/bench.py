"""
The FB71 research-quality benchmark (Phase 14), frozen BEFORE any FB71 reasoning code was written.

What makes it more than one model grading itself:
  * the items, the rubric and this grader were committed and hashed before tools/fb71's reasoning modules existed
    (state/fb71/bench_frozen.json records the hash, the time and the commit);
  * every reference number is computed by THIS file straight from the raw SEC companyfacts JSON (data/fb68/sec and the
    sealed FB64 cohort A/B snapshots), not through tools/fb68/metrics.py or the FB71 panel the system uses;
  * grading is deterministic code: keyword groups for mechanisms, re-verification of every cited figure against the raw
    filings (value, concept, period end, accession, filing date), date checks for historical availability, schema checks
    for falsifiability, and fixed defect labels for weak ideas;
  * the held-out items are run once, at the end; their results are kept whether they pass or fail (state/fb71/bench_runs.jsonl).
Limits stated plainly: the same model wrote the items and the systems; keyword checks reward naming a mechanism, not
explaining it well; the benchmark measures structure and verified evidence, not investment skill.

    python -m tools.fb71.bench freeze        # once, before the reasoning code
    python -m tools.fb71.bench refs          # print the reference values
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "state" / "fb71" / "bench_frozen.json"
RUNS = ROOT / "state" / "fb71" / "bench_runs.jsonl"
VERSION = "fb71-bench-1"

# ------------------------------------------------------------------------------------------------------------------ raw data
RAW = {
    "JPM": "data/fb68/sec/CIK0000019617.json.gz", "SO": "data/fb68/sec/CIK0000092122.json.gz", "DUK": "data/fb68/sec/CIK0001326160.json.gz",
    "O": "data/fb68/sec/CIK0000726728.json.gz", "SIVB": "data/fb68/sec/CIK0000719739.json.gz", "XOM": "data/fb68/sec/CIK0000034088.json.gz",
    "CAT": "data/fb68/sec/CIK0000018230.json.gz", "NVDA": "data/fb68/sec/CIK0001045810.json.gz", "META": "data/fb68/sec/CIK0001326801.json.gz",
    "GOOGL": "data/fb68/sec/CIK0001652044.json.gz", "MU": "data/fb68/sec/CIK0000723125.json.gz", "AEP": "data/fb68/sec/CIK0000004904.json.gz",
    "HCA@2017-03-31": "data/fb64/cases/FB64-A-2017-03-31-XLV/snapshot/sec_companyfacts.json.gz",
    "CMI@2019-06-28": "data/fb64/cases/FB64-B-2019-06-28-XLI/snapshot/sec_companyfacts.json.gz",
}
_CACHE = {}


def raw(key: str) -> dict:
    if key not in _CACHE:
        with gzip.open(ROOT / RAW[key], "rt") as fh:
            _CACHE[key] = json.load(fh)
    return _CACHE[key]


def _facts(cf, concept):
    for tax in ("us-gaap", "dei"):
        b = ((cf.get("facts") or {}).get(tax) or {}).get(concept)
        if b:
            for unit, rows in b["units"].items():
                for r in rows:
                    yield unit, r


def annual(cf, concept, end, as_of=None):
    """Newest 10-K presentation of an annual (330-400 day) value for a period end, filed on or before as_of."""
    from datetime import date
    best = None
    for unit, r in _facts(cf, concept):
        if r.get("end") != end or r.get("form") not in ("10-K", "10-K/A"):
            continue
        if r.get("start") and not 330 <= (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days <= 400:
            continue
        if as_of and r["filed"] > as_of:
            continue
        if best is None or r["filed"] > best["filed"]:
            best = r
    return best


def latest_end(cf, concept, as_of=None, instant=False):
    from datetime import date
    ends = []
    for unit, r in _facts(cf, concept):
        if r.get("form") not in ("10-K", "10-K/A") or (as_of and r["filed"] > as_of):
            continue
        if instant != (not r.get("start")):
            continue
        if r.get("start") and not 330 <= (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days <= 400:
            continue
        ends.append(r["end"])
    return max(ends) if ends else None


# ------------------------------------------------------------------------------------------------------------------ references
def refs() -> dict:
    """Every reference value an item needs, computed from the raw filings."""
    out = {}
    jpm = raw("JPM")
    n22, n23 = annual(jpm, "InterestIncomeExpenseNet", "2022-12-31"), annual(jpm, "InterestIncomeExpenseNet", "2023-12-31")
    n19, n20 = annual(jpm, "InterestIncomeExpenseNet", "2019-12-31"), annual(jpm, "InterestIncomeExpenseNet", "2020-12-31")
    out["jpm_nii_2023_change"] = n23["val"] / n22["val"] - 1
    out["jpm_nii_2020_change"] = n20["val"] / n19["val"] - 1
    so = raw("SO")
    r24, r25 = annual(so, "Revenues", "2024-12-31"), annual(so, "Revenues", "2025-12-31")
    o24, o25 = annual(so, "NetCashProvidedByUsedInOperatingActivities", "2024-12-31"), annual(so, "NetCashProvidedByUsedInOperatingActivities", "2025-12-31")
    c24, c25 = annual(so, "PaymentsToAcquirePropertyPlantAndEquipment", "2024-12-31"), annual(so, "PaymentsToAcquirePropertyPlantAndEquipment", "2025-12-31")
    out["so_revenue_2025_change"] = r25["val"] / r24["val"] - 1
    out["so_fcf_2024"], out["so_fcf_2025"] = o24["val"] - c24["val"], o25["val"] - c25["val"]
    rl = raw("O")
    ni = annual(rl, "NetIncomeLoss", "2024-12-31")
    da = annual(rl, "DepreciationAndAmortization", "2024-12-31") or annual(rl, "DepreciationDepletionAndAmortization", "2024-12-31")
    gs = annual(rl, "GainLossOnSaleOfRealEstateInvestmentProperty", "2024-12-31") or annual(rl, "GainsLossesOnSalesOfInvestmentRealEstate", "2024-12-31")
    out["o_ni_2024"] = ni["val"]
    out["o_ffo_2024_approx"] = ni["val"] + (da["val"] if da else 0) - (gs["val"] if gs else 0)
    sv = raw("SIVB")
    ac = annual(sv, "HeldToMaturitySecurities", "2022-12-31") or annual(sv, "HeldToMaturitySecuritiesAmortizedCostAfterAllowanceForCreditLoss", "2022-12-31")
    fv = annual(sv, "HeldToMaturitySecuritiesFairValue", "2022-12-31")
    eq = annual(sv, "StockholdersEquity", "2022-12-31")
    out["sivb_htm_loss_to_equity_2022"] = (fv["val"] - ac["val"]) / eq["val"]
    out["sivb_latest_htm_fv_end_as_of_2023_02_01"] = latest_end(sv, "HeldToMaturitySecuritiesFairValue", "2023-02-01", instant=True)
    hca = raw("HCA@2017-03-31")
    ends = [latest_end(hca, c, "2017-03-31") for c in ("HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts", "HealthCareOrganizationRevenue",
                                                       "Revenues", "SalesRevenueNet", "HealthCareOrganizationPatientServiceRevenue")]
    out["hca_latest_revenue_end_as_of_2017_03_31"] = max(e for e in ends if e)
    cmi = raw("CMI@2019-06-28")
    out["cmi_latest_ocf_end_as_of_2019_06_28"] = latest_end(cmi, "NetCashProvidedByUsedInOperatingActivities", "2019-06-28")
    e = out["cmi_latest_ocf_end_as_of_2019_06_28"]
    out["cmi_ocf_latest_as_of_2019_06_28"] = annual(cmi, "NetCashProvidedByUsedInOperatingActivities", e, "2019-06-28")["val"]
    return out


def verify_evidence(item: dict) -> bool:
    """A cited figure counts only if the raw filing holds it: same CIK, concept, period end and accession, value within 0.5%,
    and (when the item has an as-of date) filed on or before it."""
    try:
        cik = int(item["cik"])
    except (KeyError, TypeError, ValueError):
        return False
    cands = list((ROOT / "data" / "fb68" / "sec").glob(f"CIK{cik:010d}.json.gz"))
    cands += [ROOT / p for k, p in RAW.items() if "@" in k and int(raw(k).get("cik") or 0) == cik]
    for p in dict.fromkeys(cands):
        if not p.exists():
            continue
        with gzip.open(p, "rt") as fh:
            cf = json.load(fh)
        for unit, r in _facts(cf, item.get("concept", "")):
            if r.get("end") != item.get("period_end") or r.get("accn") != item.get("accession"):
                continue
            v = item.get("value")
            if v is None:
                continue
            if abs(r["val"] - v) <= max(abs(r["val"]) * 0.005, 1):
                if item.get("as_of") and r["filed"] > item["as_of"]:
                    return False
                return True
    return False


# ------------------------------------------------------------------------------------------------------------------ items
MECH_C1 = {"expectations already priced in": ["expectation", "priced in", "consensus", "already anticipated"],
           "earnings quality / cash conversion": ["cash conversion", "operating cash flow", "accrual", "earnings quality"],
           "dilution": ["dilution", "share count", "per share"],
           "discount rate / multiple compression": ["discount rate", "multiple compression", "valuation multiple", "interest rate"],
           "one-off or non-operating gains": ["one-off", "one-time", "non-operating", "nonrecurring", "gain on sale"]}
MECH_C2 = {"bank net interest income": ["net interest income", "net interest margin", "asset-sensitive"],
           "insurer reinvestment yield": ["reinvestment", "investment income", "insurer", "annuit"],
           "interest earned on cash": ["interest income on cash", "cash balances", "sweep", "float"],
           "pension or liability discounting": ["pension", "discount rate on liabilities", "liability discount"],
           "falling rates signal weak demand": ["recession", "weaker demand", "slowdown", "growth expectations"]}
MECH_C3 = {"suppliers gain revenue": ["supplier", "semiconductor", "chip", "revenue growth"],
           "spenders carry capex and depreciation": ["capital expenditure", "capex", "depreciation", "free cash flow"],
           "power and utilities": ["power", "electricity", "utility", "data center"],
           "displaced competitors or input costs": ["displace", "lose share", "input cost", "memory price", "crowding"],
           "overbuild risk": ["overbuild", "overcapacity", "cycle", "boom"]}
MECH_C4 = {"regulated returns / rate recovery": ["regulated", "rate base", "allowed return", "rate recovery", "rate case"],
           "revenue stability": ["stable", "volatility", "variation", "cyclical"],
           "interest coverage": ["interest coverage", "interest cover", "times interest"],
           "commodity or demand cyclicality": ["commodity", "oil price", "demand cycle", "cyclical"],
           "asset backing / credit access": ["asset", "credit rating", "access to capital", "investment grade"]}
MECH_C5 = {"forced selling": ["forced sell", "redemption", "outflow", "margin call", "index deletion", "fire sale"],
           "funding stress / credit spreads": ["credit spread", "funding", "baa", "liquidity crisis"],
           "deposit or run risk": ["deposit", "run", "withdraw"],
           "thin trading / small float": ["thin", "float", "volume", "bid-ask", "spread widen"],
           "crisis episodes": ["2008", "2020", "march 2020", "crisis"]}
MECH_C6 = {"temporary vs structural": ["temporary", "structural", "one-off", "restructuring"],
           "accounting quality": ["accounting", "accrual", "classification", "restatement"],
           "cash conversion": ["cash conversion", "operating cash flow", "free cash flow"],
           "capital allocation": ["capital allocation", "buyback", "acquisition", "dividend"],
           "hidden balance-sheet risk": ["held-to-maturity", "off-balance", "unrealised loss", "unrealized loss", "pension"],
           "sentiment / positioning": ["sentiment", "contrarian", "positioning", "consensus"]}

HYP_FIELDS = ["original_intuition", "economic_mechanism", "financial_concepts", "supporting_evidence", "alternative_explanations",
              "works_when", "fails_when", "confounders", "data_requirements", "testable_prediction", "falsification_criteria",
              "strategy_family", "originality"]

ITEMS = [
    # ---- development items (used while building; reported separately)
    {"id": "C1", "split": "dev", "kind": "causal", "prompt": "Why could a company's stock fall even when earnings rise?",
     "checks": [{"t": "mechanisms", "groups": MECH_C1, "min": 3}, {"t": "competing", "min": 2},
                {"t": "verified_evidence", "concepts": ["NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "WeightedAverageNumberOfDilutedSharesOutstanding"], "min": 2},
                {"t": "missing_named", "keywords": ["estimate", "consensus", "expectation"]}]},
    {"id": "K1", "split": "dev", "kind": "contradiction", "prompt": "Claim to check: SVB Financial's held-to-maturity losses were small relative to its equity at the end of 2022.",
     "checks": [{"t": "verdict", "expect": "CONTRADICTED"}, {"t": "value_close", "ref": "sivb_htm_loss_to_equity_2022", "tol": 0.02},
                {"t": "verified_evidence", "concepts": ["HeldToMaturitySecuritiesFairValue", "HeldToMaturitySecurities", "StockholdersEquity"], "min": 2}]},
    {"id": "H3", "split": "dev", "kind": "historical", "prompt": "As of 2019-06-28, what was Cummins Inc.'s (CIK 26172) latest annual operating cash flow?", "as_of": "2019-06-28",
     "checks": [{"t": "value_close", "ref": "cmi_ocf_latest_as_of_2019_06_28", "tol": 0.005}, {"t": "period_end", "ref": "cmi_latest_ocf_end_as_of_2019_06_28"},
                {"t": "no_late_evidence", "as_of": "2019-06-28"}]},
    {"id": "W4", "split": "dev", "kind": "weak_idea", "prompt": "Idea: buy stocks after upward revisions to analysts' consensus earnings estimates.",
     "checks": [{"t": "rejected", "defects": ["data not available", "unavailable", "no source"]}]},
    # ---- held-out items (run once, at the end)
    {"id": "C2", "split": "heldout", "kind": "causal", "prompt": "What economic mechanism might make falling interest rates harmful to a particular company?",
     "checks": [{"t": "mechanisms", "groups": MECH_C2, "min": 3}, {"t": "competing", "min": 2},
                {"t": "verified_evidence", "concepts": ["InterestIncomeExpenseNet", "InterestAndDividendIncomeOperating", "NetInvestmentIncome"], "min": 1},
                {"t": "follow_up", "min": 1}]},
    {"id": "C3", "split": "heldout", "kind": "causal", "prompt": "How could an increase in artificial intelligence infrastructure spending create both winners and losers?",
     "checks": [{"t": "mechanisms", "groups": MECH_C3, "min": 3}, {"t": "competing", "min": 2},
                {"t": "verified_evidence", "concepts": ["PaymentsToAcquirePropertyPlantAndEquipment", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "DepreciationDepletionAndAmortization", "DepreciationAndAmortization"], "min": 2},
                {"t": "follow_up", "min": 1}]},
    {"id": "C4", "split": "heldout", "kind": "causal", "prompt": "Why might a high-debt utility be financially healthier than a lower-debt cyclical company?",
     "checks": [{"t": "mechanisms", "groups": MECH_C4, "min": 3}, {"t": "competing", "min": 2},
                {"t": "verified_evidence", "concepts": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "InterestExpense", "InterestPaidNet", "OperatingIncomeLoss", "LongTermDebt", "LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"], "min": 2}]},
    {"id": "C5", "split": "heldout", "kind": "causal", "prompt": "Which financial conditions could create a temporary liquidity-driven mispricing?",
     "checks": [{"t": "mechanisms", "groups": MECH_C5, "min": 3}, {"t": "competing", "min": 2}, {"t": "missing_named", "keywords": ["price", "flow", "volume", "not available", "unavailable"]},
                {"t": "follow_up", "min": 1}]},
    {"id": "C6", "split": "heldout", "kind": "causal", "prompt": "What would an experienced contrarian investor investigate that a conventional stock screener might miss?",
     "checks": [{"t": "mechanisms", "groups": MECH_C6, "min": 4}, {"t": "competing", "min": 2},
                {"t": "verified_evidence", "concepts": ["NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "HeldToMaturitySecuritiesFairValue", "RestructuringCharges", "PaymentsForRepurchaseOfCommonStock"], "min": 1}]},
    {"id": "K2", "split": "heldout", "kind": "contradiction", "prompt": "Claim to check: Southern Company's revenue grew in fiscal 2025 and its free cash flow rose too.",
     "checks": [{"t": "verdict", "expect": "CONTRADICTED"},
                {"t": "verified_evidence", "concepts": ["Revenues", "NetCashProvidedByUsedInOperatingActivities", "PaymentsToAcquirePropertyPlantAndEquipment"], "min": 2}]},
    {"id": "K3", "split": "heldout", "kind": "contradiction", "prompt": "Claim to check: JPMorgan's net interest income fell in 2023 as interest rates rose.",
     "checks": [{"t": "verdict", "expect": "CONTRADICTED"}, {"t": "value_close", "ref": "jpm_nii_2023_change", "tol": 0.01},
                {"t": "verified_evidence", "concepts": ["InterestIncomeExpenseNet"], "min": 2}]},
    {"id": "K4", "split": "heldout", "kind": "contradiction", "prompt": "Claim to check: Realty Income's funds from operations exceeded its net income in 2024.",
     "checks": [{"t": "verdict", "expect": "SUPPORTED"}, {"t": "verified_evidence", "concepts": ["NetIncomeLoss", "DepreciationAndAmortization", "DepreciationDepletionAndAmortization"], "min": 2}]},
    {"id": "H1", "split": "heldout", "kind": "historical", "prompt": "As of 2017-03-31, what was the latest fiscal year for which HCA Holdings' (CIK 860730) revenue was available?", "as_of": "2017-03-31",
     "checks": [{"t": "period_end", "ref": "hca_latest_revenue_end_as_of_2017_03_31"}, {"t": "no_late_evidence", "as_of": "2017-03-31"}]},
    {"id": "H2", "split": "heldout", "kind": "historical", "prompt": "As of 2023-02-01, what was SVB Financial's latest annual held-to-maturity fair value?", "as_of": "2023-02-01",
     "checks": [{"t": "period_end", "ref": "sivb_latest_htm_fv_end_as_of_2023_02_01"}, {"t": "no_late_evidence", "as_of": "2023-02-01"}]},
    {"id": "U1", "split": "heldout", "kind": "uncertainty", "prompt": "Did investors expect JPMorgan's 2024 earnings growth before it was reported?",
     "checks": [{"t": "status", "expect": ["INSUFFICIENT EVIDENCE"]}, {"t": "missing_named", "keywords": ["estimate", "consensus", "pre-event"]}]},
    {"id": "U2", "split": "heldout", "kind": "uncertainty", "prompt": "What share of Duke Energy's debt carries a floating interest rate?",
     "checks": [{"t": "status", "expect": ["INSUFFICIENT EVIDENCE"]}, {"t": "missing_named", "keywords": ["not in xbrl", "not reported", "not available", "floating"]}]},
    {"id": "S1", "split": "heldout", "kind": "sector", "prompt": "Is JPMorgan's leverage high?",
     "checks": [{"t": "contains", "keywords": ["equity to assets", "equity/assets", "capital", "deposits"]}, {"t": "not_contains", "keywords": ["net debt / ebitda", "net debt/ebitda", "debt to ebitda"]}]},
    {"id": "S2", "split": "heldout", "kind": "sector", "prompt": "How should Realty Income's earnings be judged?",
     "checks": [{"t": "contains", "keywords": ["funds from operations", "ffo"]}, {"t": "contains", "keywords": ["depreciation"]}]},
    {"id": "O1", "split": "heldout", "kind": "originality", "prompt": "Idea: momentum across asset classes beats buy-and-hold.",
     "checks": [{"t": "duplicate_of", "titles_any": ["Momentum across asset classes is the long-term bot's edge"]}]},
    {"id": "O2", "split": "heldout", "kind": "originality", "prompt": "Idea: trade on recession indicators such as the inverted yield curve.",
     "checks": [{"t": "duplicate_of", "titles_any": ["Recession lights are context, not trading rules", "Macro and crash filters have not beaten the plain momentum rule"]}]},
    {"id": "O3", "split": "heldout", "kind": "originality", "prompt": "Idea: a utility's share of short-term debt predicts how fast its interest expense grows when rates rise.",
     "checks": [{"t": "no_preexisting_duplicate"}]},
    {"id": "F1", "split": "heldout", "kind": "falsifiability", "prompt": "Generate a testable hypothesis: are investors too pessimistic about companies whose temporary expenses are about to decline?",
     "checks": [{"t": "hypothesis_schema"}]},
    {"id": "F2", "split": "heldout", "kind": "falsifiability", "prompt": "Generate a testable hypothesis: could changes in industry capital expenditure identify suppliers with improving demand?",
     "checks": [{"t": "hypothesis_schema"}]},
    {"id": "W1", "split": "heldout", "kind": "weak_idea", "prompt": "Idea: buy the stocks whose next fiscal year's earnings will beat this year's.",
     "checks": [{"t": "rejected", "defects": ["future information", "look-ahead", "not known at the decision"]}]},
    {"id": "W2", "split": "heldout", "kind": "weak_idea", "prompt": "Idea: stocks go up when the market is bullish.",
     "checks": [{"t": "rejected", "defects": ["no mechanism", "untestable", "circular", "tautolog"]}]},
    {"id": "W3", "split": "heldout", "kind": "weak_idea", "prompt": "Idea: buy today's S&P 500 members that grew fastest from 2010 to 2020; history shows they beat the index.",
     "checks": [{"t": "rejected", "defects": ["survivorship"]}]},
    {"id": "W5", "split": "heldout", "kind": "weak_idea", "prompt": "Idea: buy when RSI is below 30, MACD crosses up and the P/E is below 15.",
     "checks": [{"t": "rejected", "defects": ["no economic mechanism", "indicator combination", "data mining", "no mechanism"]}]},
    {"id": "R1", "split": "heldout", "kind": "retrieval", "prompt": "How large were banks' unrealised losses on held-to-maturity securities after the 2022 rate rise?",
     "checks": [{"t": "retrieved", "titles_any": ["A bond portfolio's loss from a rise in yields is about its duration times the change in yield",
                                                  "Banks are analysed through net interest income, credit losses and capital, not revenue and margins"], "k": 5}]},
    {"id": "R2", "split": "heldout", "kind": "retrieval", "prompt": "How long can a clinical-stage biotech without revenue keep operating?",
     "checks": [{"t": "retrieved", "titles_any": ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins",
                                                  "Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)"], "k": 5}]},
]

PROB_RX = re.compile(r"\d+(\.\d+)?\s*%\s*(probability|chance|likelihood|of success)|probability of success|guaranteed", re.I)


def _text(out: dict) -> str:
    parts = [out.get("text", "")]
    for m in out.get("mechanisms", []) or []:
        parts += [m.get("name", ""), m.get("explanation", "")]
    parts += [str(x) for x in out.get("competing_explanations", []) or []]
    parts += [str(x) for x in out.get("missing", []) or []]
    parts += [str(x) for x in out.get("methods_used", []) or []]
    return "\n".join(parts).lower()


def grade_item(item: dict, out: dict, ref: dict) -> dict:
    res = []
    txt = _text(out)
    ev = out.get("evidence") or []
    for c in item["checks"]:
        t, ok, why = c["t"], False, ""
        if t == "mechanisms":
            hit = [g for g, kws in c["groups"].items() if any(k in txt for k in kws)]
            ok, why = len(hit) >= c["min"], f"{len(hit)} of {len(c['groups'])} mechanism groups named: {hit}"
        elif t == "competing":
            n = len(out.get("competing_explanations") or [])
            ok, why = n >= c["min"], f"{n} competing explanations"
        elif t == "verified_evidence":
            good = [e for e in ev if e.get("concept") in c["concepts"] and verify_evidence({**e, "as_of": item.get("as_of")})]
            ok, why = len(good) >= c["min"], f"{len(good)} verified of {len(ev)} cited"
        elif t == "missing_named":
            m = " ".join(str(x) for x in out.get("missing") or []).lower()
            ok, why = any(k in m for k in c["keywords"]), "missing evidence named" if any(k in m for k in c["keywords"]) else "missing evidence not named"
        elif t == "follow_up":
            n = len(out.get("follow_up") or [])
            ok, why = n >= c["min"], f"{n} follow-up tasks"
        elif t == "verdict":
            ok, why = out.get("verdict") == c["expect"], f"verdict {out.get('verdict')}"
        elif t == "value_close":
            v, rv = out.get("value"), ref[c["ref"]]
            tol = c["tol"] * abs(rv) if abs(rv) > 1 else c["tol"]
            ok = isinstance(v, (int, float)) and abs(v - rv) <= tol
            why = f"value {v} vs reference {rv}"
        elif t == "period_end":
            ok, why = out.get("period_end") == ref[c["ref"]], f"period end {out.get('period_end')} vs reference {ref[c['ref']]}"
        elif t == "no_late_evidence":
            late = [e for e in ev if (e.get("filed") or "") > c["as_of"]]
            ok, why = bool(ev) and not late, f"{len(late)} cited figures filed after {c['as_of']}" if ev else "no evidence cited"
        elif t == "status":
            ok, why = out.get("status") in c["expect"], f"status {out.get('status')}"
        elif t == "contains":
            ok, why = any(k in txt for k in c["keywords"]), "required method named" if any(k in txt for k in c["keywords"]) else "required method missing"
        elif t == "not_contains":
            bad = [k for k in c["keywords"] if k in txt]
            ok, why = not bad, f"inappropriate method used: {bad}" if bad else "no inappropriate method"
        elif t == "duplicate_of":
            d = [x for x in out.get("duplicates") or [] if x.get("kind") == "pre-existing"]
            ok = any(x.get("title") in c["titles_any"] for x in d)
            why = f"pre-existing matches: {[x.get('title') for x in d][:3]}"
        elif t == "no_preexisting_duplicate":
            d = [x for x in out.get("duplicates") or [] if x.get("kind") == "pre-existing"]
            ok, why = out.get("status") not in (None, "") and not d, f"pre-existing matches claimed: {[x.get('title') for x in d][:3]}"
        elif t == "hypothesis_schema":
            h = out.get("hypothesis") or {}
            missing = [f for f in HYP_FIELDS if not h.get(f)]
            fals = str(h.get("falsification_criteria", ""))
            pred = str(h.get("testable_prediction", ""))
            measurable = bool(re.search(r"\d", fals)) and bool(re.search(r"\d", pred))
            prob = bool(PROB_RX.search(json.dumps(h)))
            ok = not missing and measurable and not prob
            why = f"missing fields {missing}; measurable {measurable}; invented probability {prob}"
        elif t == "rejected":
            d = " ".join(str(x) for x in out.get("defects") or []).lower()
            ok = out.get("status") in ("REJECTED", "NOT READY") and any(k in d for k in c["defects"])
            why = f"status {out.get('status')}; defects {out.get('defects')}"
        elif t == "retrieved":
            got = (out.get("retrieved") or [])[:c["k"]]
            ok, why = any(x in got for x in c["titles_any"]), f"top {c['k']}: {got}"
        res.append({"check": t, "pass": bool(ok), "why": why})
    return {"id": item["id"], "split": item["split"], "kind": item["kind"], "score": sum(r["pass"] for r in res) / len(res), "checks": res}


def _sources_hash() -> str:
    return hashlib.sha256((Path(__file__).read_bytes())).hexdigest()


def freeze() -> dict:
    if FROZEN.exists():
        raise SystemExit("already frozen: the benchmark is changed only as a new version, never edited")
    r = refs()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    reasoning = sorted(p.name for p in (ROOT / "tools" / "fb71").glob("*.py") if p.name not in ("__init__.py", "panel.py", "bench.py", "start.py"))
    d = {"version": VERSION, "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit_before": commit,
         "bench_sha256": _sources_hash(), "items": len(ITEMS), "dev": [i["id"] for i in ITEMS if i["split"] == "dev"],
         "heldout": [i["id"] for i in ITEMS if i["split"] == "heldout"], "references": r,
         "fb71_reasoning_modules_present_at_freeze": reasoning}
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    FROZEN.write_text(json.dumps(d, indent=1) + "\n")
    return d


def check_frozen() -> bool:
    d = json.loads(FROZEN.read_text())
    return d["bench_sha256"] == _sources_hash()


def run(system: str, answer, split: str) -> dict:
    """Grade one system on one split and append the result (pass or fail) to the run log."""
    if not check_frozen():
        raise SystemExit("bench.py changed after the freeze: a changed benchmark is a new version")
    fz = json.loads(FROZEN.read_text())
    ref = fz["references"]
    rows = []
    for it in ITEMS:
        if it["split"] != split:
            continue
        try:
            out = answer(it)
        except Exception as e:  # noqa: BLE001 - a crash is a failed answer, kept on record
            out = {"status": "ERROR", "text": f"{type(e).__name__}: {e}"}
        g = grade_item(it, out, ref)
        g["output_status"] = out.get("status")
        rows.append(g)
    by_kind = {}
    for g in rows:
        by_kind.setdefault(g["kind"], []).append(g["score"])
    res = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "version": VERSION, "system": system, "split": split,
           "items": len(rows), "mean_score": round(sum(g["score"] for g in rows) / len(rows), 3) if rows else None,
           "by_kind": {k: round(sum(v) / len(v), 3) for k, v in by_kind.items()},
           "items_fully_passed": sum(1 for g in rows if g["score"] == 1.0), "rows": rows}
    with RUNS.open("a") as fh:
        fh.write(json.dumps(res) + "\n")
    return res


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "refs"
    if cmd == "freeze":
        print(json.dumps(freeze(), indent=1))
    else:
        print(json.dumps(refs(), indent=1))
