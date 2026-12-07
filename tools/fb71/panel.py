"""
The FB71 fundamentals panel: annual 10-K figures for the S&P 500 members listed in state/opportunity/universes/sp500.json,
each kept AS FIRST FILED (what an investor could read when the year's 10-K came out) and as LATEST presented, with the
concept, the filing date and the accession. Fetched in GitHub (the chat workspace cannot reach sec.gov); only this derived
panel is committed, not the raw SEC files (public-domain data, but large).

Known bias, stated wherever the panel is used: the universe is TODAY's S&P 500, so every historical test on it is
survivorship-biased (companies that failed or shrank out of the index are missing).

    python -m tools.fb71.panel fetch      # in GitHub (Actions -> FB71 fundamentals panel)
    python -m tools.fb71.panel summary    # local: what the committed panel holds
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNIVERSE = ROOT / "state" / "opportunity" / "universes" / "sp500.json"
OUT = ROOT / "state" / "fb71" / "panel.json.gz"
LOG = ROOT / "state" / "fb71" / "panel_log.json"
VERSION = "fb71-panel-1"
FORMS = ("10-K", "10-K/A", "10-KT", "10-KT/A")

# flows (annual duration) and stocks (instant at fiscal year end), concept lists in priority order
FLOWS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "HealthCareOrganizationRevenue", "HealthCareOrganizationPatientServiceRevenue",
                "OperatingLeasesIncomeStatementLeaseRevenue", "OperatingLeaseLeaseIncome", "RegulatedAndUnregulatedOperatingRevenue",
                "ElectricUtilityRevenue", "InterestAndDividendIncomeOperating"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet", "Depreciation"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "rnd": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "restructuring": ["RestructuringCharges", "RestructuringAndRelatedCostIncurredCost", "RestructuringSettlementAndImpairmentProvisions"],
    "goodwill_impairment": ["GoodwillImpairmentLoss"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"],
    "interest_paid": ["InterestPaidNet", "InterestPaid"],
    "stock_comp": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "dividends_paid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "acquisitions": ["PaymentsToAcquireBusinessesNetOfCashAcquired"],
    "debt_issued": ["ProceedsFromIssuanceOfLongTermDebt", "ProceedsFromIssuanceOfDebt"],
    "debt_repaid": ["RepaymentsOfLongTermDebt", "RepaymentsOfDebt"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "income_tax": ["IncomeTaxExpenseBenefit"],
    "shares_diluted": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
}
STOCKS = {
    "assets": ["Assets"], "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "lt_debt_noncurrent": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"],
    "lt_debt_current": ["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"],
    "short_borrowings": ["ShortTermBorrowings", "CommercialPaper", "DebtCurrent"],
    "lt_debt_total": ["LongTermDebt", "DebtLongtermAndShorttermCombinedAmount"],
    "inventory": ["InventoryNet"], "receivables": ["AccountsReceivableNetCurrent"], "payables": ["AccountsPayableCurrent"],
    "current_assets": ["AssetsCurrent"], "current_liabilities": ["LiabilitiesCurrent"],
    "ppe": ["PropertyPlantAndEquipmentNet", "PublicUtilitiesPropertyPlantAndEquipmentNet"],
    "goodwill": ["Goodwill"], "backlog": ["RevenueRemainingPerformanceObligation"],
}
ANCHORS = ["NetIncomeLoss", "ProfitLoss", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "NetCashProvidedByUsedInOperatingActivities"]


def _days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _rows(cf, concept):
    for tax in ("us-gaap",):
        body = ((cf.get("facts") or {}).get(tax) or {}).get(concept)
        if not body:
            continue
        for unit, rows in (body.get("units") or {}).items():
            if unit not in ("USD", "shares"):
                continue
            for r in rows:
                if r.get("form") in FORMS and r.get("filed") and r.get("end"):
                    yield r


def build_company(cf: dict) -> dict:
    """Fiscal-year rows: for each field, the first-filed and the latest presentation of the chosen concept."""
    ends = set()
    for c in ANCHORS:
        for r in _rows(cf, c):
            if r.get("start") and 330 <= _days(r["start"], r["end"]) <= 400:
                ends.add(r["end"])
    ends = sorted(e for e in ends if e >= "2008-01-01")
    # collapse ends a few days apart (52/53-week years) onto one fiscal year: keep each end, the year key is the end date
    out = {}
    cache = {}
    for field, concepts in list(FLOWS.items()) + list(STOCKS.items()):
        flow = field in FLOWS
        per_concept = {}
        for c in concepts:
            if c not in cache:
                cache[c] = list(_rows(cf, c))
            d = defaultdict(list)
            for r in cache[c]:
                if flow and not (r.get("start") and 330 <= _days(r["start"], r["end"]) <= 400):
                    continue
                if not flow and r.get("start"):
                    continue
                d[r["end"]].append(r)
            per_concept[c] = d
        for e in ends:
            pick = None
            for c in concepts:
                rs = per_concept[c].get(e)
                if not rs:
                    continue
                rs = sorted(rs, key=lambda r: (r["filed"], r.get("accn", "")))
                first, last = rs[0], rs[-1]
                if first["val"] == 0 and any((per_concept[o].get(e) or [{}])[0].get("val") for o in concepts if o != c):
                    continue                                    # a zero that shadows another concept's figure (FB68 lesson)
                pick = {"v": first["val"], "f": first["filed"], "a": first.get("accn"), "c": c,
                        "lv": last["val"], "lf": last["filed"]}
                break
            if pick:
                out.setdefault(e, {})[field] = pick
    return out


def fetch() -> int:
    from tools.fb63 import fetch as FX
    uni = json.loads(UNIVERSE.read_text())
    members = uni["members"]
    panel, failed = {}, []
    for i, m in enumerate(members):
        cik = int(m["cik"])
        try:
            cf = FX.sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
            years = build_company(cf)
            panel[str(cik)] = {"ticker": m["symbol"], "name": m["name"], "sector": m["sector"], "sub_industry": m["sub_industry"],
                               "entity": cf.get("entityName"), "years": years}
            print(f"{i + 1}/{len(members)} {m['symbol']}: {len(years)} fiscal years", flush=True)
        except Exception as e:  # noqa: BLE001
            failed.append({"ticker": m["symbol"], "cik": cik, "error": f"{type(e).__name__}: {str(e)[:160]}"})
            print(f"{m['symbol']}: FAILED {e}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    meta = {"version": VERSION, "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "universe": {"file": str(UNIVERSE.relative_to(ROOT)), "source": uni.get("source"), "retrieved": uni.get("retrieved"), "members": len(members)},
            "source": "https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json (SEC EDGAR, public domain)",
            "rules": ["annual 10-K presentations only (flows 330-400 days; stocks at the fiscal year end)",
                      "v/f/a = value, filing date and accession of the FIRST presentation; lv/lf = the latest presentation",
                      "concept lists in priority order; a zero is skipped when another listed concept holds a figure",
                      "fiscal years keyed by period end date"],
            "known_biases": ["survivorship: today's S&P 500 members only",
                             "fields missing from XBRL (segment data, backlog by product, variable-rate debt share) are absent, never estimated"],
            "companies": len(panel), "failed": failed}
    with gzip.open(OUT, "wt") as fh:
        json.dump({"meta": meta, "companies": panel}, fh, separators=(",", ":"))
    LOG.write_text(json.dumps({k: v for k, v in meta.items()}, indent=1) + "\n")
    return 0 if panel else 1


def load() -> dict:
    with gzip.open(OUT, "rt") as fh:
        return json.load(fh)


def summary() -> dict:
    p = load()
    yrs = sum(len(c["years"]) for c in p["companies"].values())
    return {"companies": len(p["companies"]), "company_years": yrs, "built_at": p["meta"]["built_at"], "failed": len(p["meta"]["failed"])}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "summary"
    if cmd == "fetch":
        sys.exit(fetch())
    print(json.dumps(summary(), indent=1))
