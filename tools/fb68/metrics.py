"""
Sector-appropriate financial metrics from SEC companyfacts, point in time, every number with its provenance
(FB68 Parts 3, 5, 7, 14).

    S = Statements.load(cik, as_of="2019-06-28")      # facts filed on or before the as-of day only
    m = compute(S, profile)                            # profile from tools/fb68/router.classify
    m["metrics"]["net_interest_income"]  -> {"value", "year", "concepts": [...], "accessions": [...], "formula"}

Rules:
  * Annual figures only: 10-K presentations lasting 330-400 days, the newest presentation filed on or before the as-of day
    (a restatement filed before the cutoff wins; one filed after it is invisible).
  * A metric whose inputs are missing is reported as UNAVAILABLE with the concepts looked for, never estimated.
  * A ratio on a meaningless denominator is SUPPRESSED with the reason (revenue margins for a company whose revenue is under
    1% of its operating expenses; payout on a loss).
  * Concepts that SEC XBRL does not carry (CET1, occupancy, rate base, backlog by segment) are named as such.
"""
from __future__ import annotations

import gzip
import json
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
VERSION = "fb68-metrics-1"
ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT", "10-KT/A")

C = {  # concept lists, in priority order (first available wins; each pick is recorded)
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue",
                "ElectricUtilityRevenue", "OilAndGasRevenue", "HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts",
                "HealthCareOrganizationRevenue", "OperatingLeaseLeaseIncome", "OperatingLeasesIncomeStatementLeaseRevenue", "RealEstateRevenueNet"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "net_income_common": ["NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLoss"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsToAcquireRealEstate",
              "PaymentsForCapitalImprovements"],
    "operating_income": ["OperatingIncomeLoss"],
    "gross_profit": ["GrossProfit"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "rnd": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "opex": ["OperatingExpenses", "CostsAndExpenses"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestPaidNet"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet", "Depreciation"],
    "income_tax": ["IncomeTaxExpenseBenefit"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "dividends_paid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "stock_comp": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    # balance sheet (instants)
    "assets": ["Assets"], "liabilities": ["Liabilities"], "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "short_investments": ["ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "MarketableSecuritiesCurrent"],
    "lt_debt": ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations", "SeniorLongTermNotes"],
    "debt_total_combined": ["DebtLongtermAndShorttermCombinedAmount", "DebtAndCapitalLeaseObligations", "LongTermDebt"],
    "notes_unsecured": ["SeniorNotes", "UnsecuredDebt", "NotesPayable", "SeniorLongTermNotes"],
    "debt_secured": ["SecuredDebt", "SecuredLongTermDebt", "MortgageLoansOnRealEstate"],
    "credit_line": ["LineOfCredit", "LongTermLineOfCredit"],
    "st_debt": ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper"],
    "inventory": ["InventoryNet"], "receivables": ["AccountsReceivableNetCurrent"], "payables": ["AccountsPayableCurrent"],
    "current_assets": ["AssetsCurrent"], "current_liabilities": ["LiabilitiesCurrent"],
    "ppe": ["PropertyPlantAndEquipmentNet", "PublicUtilitiesPropertyPlantAndEquipmentNet"],
    "backlog": ["RevenueRemainingPerformanceObligation"],
    # banks
    "nii": ["InterestIncomeExpenseNet", "InterestIncomeExpenseAfterProvisionForLoanLoss"],
    "interest_income": ["InterestAndDividendIncomeOperating", "InterestIncome"],
    "bank_interest_expense": ["InterestExpense", "InterestExpenseDeposits"],
    "noninterest_income": ["NoninterestIncome"], "noninterest_expense": ["NoninterestExpense"],
    "provision": ["ProvisionForLoanLeaseAndOtherLosses", "ProvisionForLoanAndLeaseLosses", "ProvisionForCreditLosses",
                  "FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal",
                  "FinancingReceivableCreditLossExpenseReversal", "ProvisionForLoanLossesExpensed"],
    "deposits": ["Deposits"], "loans": ["LoansAndLeasesReceivableNetReportedAmount", "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
                                         "LoansAndLeasesReceivableNetOfDeferredIncome", "NotesReceivableNet"],
    "allowance": ["FinancingReceivableAllowanceForCreditLossExcludingAccruedInterest", "FinancingReceivableAllowanceForCreditLosses",
                  "LoansAndLeasesReceivableAllowance"],
    "htm_amortized": ["HeldToMaturitySecurities", "HeldToMaturitySecuritiesAmortizedCostAfterAllowanceForCreditLoss",
                      "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLoss",
                      # CECL-era names (2020 on) used by JPMorgan, Bank of America, Wells Fargo, PNC: without them those banks' HTM losses were UNAVAILABLE
                      "DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss",
                      "DebtSecuritiesHeldToMaturityExcludingAccruedInterestBeforeAllowanceForCreditLoss"],
    "htm_fair": ["HeldToMaturitySecuritiesFairValue", "DebtSecuritiesHeldToMaturityFairValue"],
    # insurers
    "premiums_earned": ["PremiumsEarnedNet", "PremiumsEarnedNetPropertyAndCasualty"],
    "losses_incurred": ["PolicyholderBenefitsAndClaimsIncurredNet", "IncurredClaimsPropertyCasualtyAndLiability", "BenefitsLossesAndExpenses"],
    "acquisition_costs": ["AmortizationOfDeferredPolicyAcquisitionCosts", "DeferredPolicyAcquisitionCostAmortizationExpense"],
    "other_underwriting": ["OtherUnderwritingExpense", "GeneralAndAdministrativeExpense"],
    "investment_income": ["NetInvestmentIncome"],
    "claim_reserves": ["LiabilityForClaimsAndClaimsAdjustmentExpense", "LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseNet"],
    # REITs
    "real_estate_da": ["DepreciationAndAmortizationRealEstate", "RealEstateDepreciation", "DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
                       "Depreciation", "SECScheduleIIIRealEstateAccumulatedDepreciationDepreciationExpense"],
    "gain_on_sale_re": ["GainLossOnSaleOfRealEstateInvestmentProperty", "GainsLossesOnSalesOfInvestmentRealEstate", "GainLossOnDispositionOfAssets1",
                        "GainLossOnSaleOfPropertyPlantEquipment"],
    "re_impairment": ["ImpairmentOfRealEstate"],
    "real_estate_gross": ["RealEstateInvestmentPropertyAtCost"], "real_estate_net": ["RealEstateInvestmentPropertyNet"],
    # shares
    "shares_diluted": ["WeightedAverageNumberOfDilutedSharesOutstanding"], "shares_basic": ["WeightedAverageNumberOfSharesOutstandingBasic"],
}
INSTANT = {"assets", "liabilities", "equity", "cash", "short_investments", "lt_debt", "st_debt", "debt_total_combined", "notes_unsecured",
           "debt_secured", "credit_line", "inventory", "receivables", "payables",
           "current_assets", "current_liabilities", "ppe", "backlog", "deposits", "loans", "allowance", "htm_amortized", "htm_fair",
           "claim_reserves", "real_estate_gross", "real_estate_net"}
NOT_IN_XBRL = {"cet1_ratio": "regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts",
               "occupancy": "REIT occupancy is a text or table disclosure, not a us-gaap fact",
               "rate_base": "a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact",
               "allowed_roe": "the allowed return on equity is in rate orders, not in XBRL",
               "combined_ratio_reported": "insurers report the combined ratio in text; here it is approximated from the income statement"}


_FD691 = None


def _fd691() -> dict:
    """CIK -> (closing date, the moment the closing was public) from BOT 1's FD-691 registry; empty when absent."""
    global _FD691
    if _FD691 is None:
        _FD691 = {}
        p = ROOT / "state" / "fb691" / "registry.json"
        if p.exists():
            for e in json.loads(p.read_text()).get("entries", []):
                if e.get("merger_date"):
                    _FD691[int(e["cik"])] = (e["merger_date"], (e.get("merger_public") or e["merger_date"])[:10], e.get("kind"))
    return _FD691


def shell_accessions(cf: dict, as_of: Optional[str]) -> Optional[dict]:
    """FD-691 (BOT 1): a value in a report whose period ended before the closing is a shell value, never used for the
    operating company. Applied only once the closing was public (8-K item 5.06 acceptance) before the as-of day; the report's
    period end is the latest period end among the facts it carries."""
    cik = int(cf.get("cik") or 0)
    reg = _fd691().get(cik)
    if not reg:
        return None
    closing, public, kind = reg
    if as_of and as_of < public:
        return None
    ends: Dict[str, str] = {}
    for tax in (cf.get("facts") or {}).values():
        for body in tax.values():
            for rows in (body.get("units") or {}).values():
                for r in rows:
                    a = r.get("accn")
                    if a and r.get("end", "") > ends.get(a, ""):
                        ends[a] = r["end"]
    ex = sorted(a for a, e in ends.items() if e < closing)
    return {"contract": "FD-691", "closing": closing, "closing_public": public, "kind": kind, "excluded_accessions": set(ex),
            "excluded": len(ex)} if ex else None


class Statements:
    """One company's annual facts as known on `as_of` (filing date on or before as_of)."""

    def __init__(self, cf: dict, as_of: Optional[str] = None, source: str = ""):
        self.cf, self.as_of, self.source = cf, as_of, source
        self.cik = int(cf.get("cik") or 0)
        self.name = cf.get("entityName")
        g = (cf.get("facts") or {}).get("us-gaap", {})
        self.dei = (cf.get("facts") or {}).get("dei", {})
        self.g = g
        self.dur: Dict[str, Dict[str, dict]] = {}
        self.inst: Dict[str, Dict[str, dict]] = {}
        shell = shell_accessions(cf, as_of)                      # BOT 1's FD-691 class rule (state/fb691/registry.json)
        self.fd691 = shell
        for concept, body in g.items():
            for unit, rows in (body.get("units") or {}).items():
                if unit not in ("USD", "shares", "USD/shares"):
                    continue
                for r in rows:
                    if r.get("form") not in ANNUAL_FORMS or (as_of and (r.get("filed") or "9999") > as_of):
                        continue
                    if shell and r.get("accn") in shell["excluded_accessions"]:
                        continue
                    if r.get("start"):
                        d = (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days
                        if not 330 <= d <= 400:
                            continue
                        tgt = self.dur.setdefault(concept, {})
                    else:
                        tgt = self.inst.setdefault(concept, {})
                    if r["end"] not in tgt or r["filed"] > tgt[r["end"]]["filed"]:
                        tgt[r["end"]] = r

    @classmethod
    def load(cls, cik: int, as_of: Optional[str] = None) -> "Statements":
        p = ROOT / "data" / "fb68" / "sec" / f"CIK{cik:010d}.json.gz"
        if p.exists():
            with gzip.open(p, "rt") as fh:
                return cls(json.load(fh), as_of, str(p.relative_to(ROOT)))
        for base in (ROOT / "data" / "fb64" / "cases", ROOT / "data" / "fb631" / "cases"):
            best = None
            for c in sorted(base.glob("*/snapshot/identity.json")) if base.exists() else []:
                ident = json.loads(c.read_text())
                if int(ident["cik"]) == cik:
                    day = json.loads((c.parent / "MANIFEST.json").read_text())["decision_day"]
                    if as_of is None or day >= as_of:
                        if best is None or day < best[0]:
                            best = (day, c.parent)
            if best:
                with gzip.open(best[1] / "sec_companyfacts.json.gz", "rt") as fh:
                    return cls(json.load(fh), as_of or best[0], str((best[1] / "sec_companyfacts.json.gz").relative_to(ROOT)))
        raise FileNotFoundError(f"no SEC snapshot for CIK {cik}" + (f" covering {as_of}" if as_of else ""))

    def fiscal_years(self) -> List[str]:
        ys = set()
        for k in ("revenue", "net_income", "ocf"):
            for c in C[k]:
                ys |= set(self.dur.get(c, {}))
        return sorted(ys)

    def get(self, key: str, year: str) -> Optional[dict]:
        """The value of `key` for the fiscal year ending `year` (instants: the balance at that date), with provenance.
        A zero is skipped when a later concept in the list holds a non-zero value for the same period (the FB64 Flowserve trap)."""
        src = self.inst if key in INSTANT else self.dur
        zero = None
        for c in C[key]:
            r = src.get(c, {}).get(year)
            if r is None:
                continue
            if r["val"] == 0 and zero is None:
                zero = (c, r)
                continue
            return {"value": r["val"], "concept": f"us-gaap:{c}", "accession": r["accn"], "filed": r["filed"], "period_end": year, "form": r["form"]}
        if zero:
            c, r = zero
            return {"value": 0, "concept": f"us-gaap:{c}", "accession": r["accn"], "filed": r["filed"], "period_end": year, "form": r["form"]}
        return None

    def shares_outstanding(self, annual: bool = True) -> Optional[dict]:
        """The cover-page count of the latest 10-K (annual=True, consistent with the fiscal-year metrics) or of any report."""
        rows = []
        for u, rs in ((self.dei.get("EntityCommonStockSharesOutstanding") or {}).get("units") or {}).items():
            rows += [r for r in rs if (not self.as_of or (r.get("filed") or "9999") <= self.as_of) and (not annual or str(r.get("form", "")).startswith("10-K"))]
        if not rows:
            return None
        last = max(r["end"] for r in rows)
        same = [r for r in rows if r["end"] == last]
        latest_filed = max(r["filed"] for r in same)
        vals = [r for r in same if r["filed"] == latest_filed]
        return {"as_of": last, "values": [r["val"] for r in vals], "total": sum(r["val"] for r in vals), "accession": vals[0]["accn"],
                "classes_reported": len(vals),
                "note": "cover-page count per class; companyfacts drops the class name, so several values on one date mean several classes"}


def _m(name, value, year, parts: List[dict], formula: str, status: str = "OK", why: str = "") -> dict:
    return {"metric": name, "value": value, "year": year, "status": status, "formula": formula, "why": why,
            "inputs": [{k: p[k] for k in ("concept", "value", "accession", "filed", "period_end")} for p in parts if p]}


def ratio(S: Statements, name: str, num: str, den: str, year: str, formula: str, scale: float = 1.0, min_den: float = None) -> dict:
    a, b = S.get(num, year), S.get(den, year)
    if not a or not b:
        return _m(name, None, year, [a, b], formula, "UNAVAILABLE", f"missing {', '.join(k for k, v in ((num, a), (den, b)) if not v)} (concepts {C[num if not a else den][:3]})")
    if not b["value"] or (min_den is not None and abs(b["value"]) < min_den):
        return _m(name, None, year, [a, b], formula, "SUPPRESSED", f"denominator {den} is {b['value']}: the ratio is meaningless")
    return _m(name, a["value"] / b["value"] * scale, year, [a, b], formula)


def value(S: Statements, name: str, key: str, year: str) -> dict:
    v = S.get(key, year)
    return _m(name, v["value"] if v else None, year, [v], key, "OK" if v else "UNAVAILABLE", "" if v else f"none of {C[key][:4]} filed for {year}")


def _sum(parts):
    return sum(p["value"] for p in parts)


def total_debt(S: "Statements", y: str) -> tuple:
    """Companies tag debt in different shapes. Three readings, each internally free of double counting; the largest is used
    (each reading can only miss debt, not add it twice), and the others are recorded."""
    st = S.get("st_debt", y)
    readings = []
    comb = S.get("debt_total_combined", y)
    if comb:
        extra = [x for x in (S.get("credit_line", y),) if x and comb["concept"].endswith("LongTermDebt")]
        cp = S.get("st_debt", y) if comb["concept"].endswith("LongTermDebt") and st and st["concept"].split(":")[1] in ("ShortTermBorrowings", "CommercialPaper") else None
        readings.append(([comb] + ([cp] if cp else []), f"{comb['concept'].split(':')[1]}" + (" + short-term borrowings" if cp else "")))
    lt = S.get("lt_debt", y)
    if lt or st:
        readings.append(([x for x in (lt, st) if x], "long-term debt (non-current) + current debt"))
    parts = [x for x in (S.get("notes_unsecured", y), S.get("debt_secured", y), S.get("credit_line", y), st) if x]
    if parts:
        readings.append((parts, "notes + secured debt + credit line + short-term borrowings (REIT-style tagging)"))
    if not readings:
        return [], "total debt", ""
    readings.sort(key=lambda r: -_sum(r[0]))
    best = readings[0]
    alts = "; ".join(f"{h}: {_sum(p) / 1e9:,.2f}bn" for p, h in readings[1:])
    return best[0], best[1], alts


def revenue_meaningful(S: Statements, year: str) -> tuple:
    rev, opx, rnd = S.get("revenue", year), S.get("opex", year), S.get("rnd", year)
    base = opx or rnd
    if rev is None or rev["value"] == 0:
        return False, f"no revenue reported for the year ending {year}"
    if base and base["value"] and rev["value"] < 0.01 * base["value"]:
        return False, f"revenue {rev['value']:,.0f} is under 1% of {base['concept'].split(':')[1]} {base['value']:,.0f}"
    return True, ""


def compute(S: Statements, profile: dict, years: int = 5) -> dict:
    ys = S.fiscal_years()[-years:]
    if not ys:
        return {"version": VERSION, "status": "NO ANNUAL DATA", "as_of": S.as_of, "source": S.source}
    y = ys[-1]
    out: Dict[str, dict] = {}
    meaningful, why_not = revenue_meaningful(S, y)
    fam = set(profile.get("families", []))
    # common to all
    for k, key in (("revenue", "revenue"), ("net_income", "net_income"), ("operating_cash_flow", "ocf"), ("capital_expenditure", "capex"),
                   ("total_assets", "assets"), ("equity", "equity"), ("cash", "cash")):
        out[k] = value(S, k, key, y)
    o, cx = S.get("ocf", y), S.get("capex", y)
    out["free_cash_flow"] = _m("free_cash_flow", (o["value"] - (cx["value"] if cx else 0)) if o else None, y, [o, cx], "ocf - capex",
                               "OK" if o else "UNAVAILABLE", "" if o else "no operating cash flow")
    debt_parts, debt_how, debt_alts = total_debt(S, y)
    out["total_debt"] = _m("total_debt", _sum(debt_parts) if debt_parts else None, y, debt_parts, debt_how,
                           "OK" if debt_parts else "UNAVAILABLE", ("other readings: " + debt_alts) if debt_parts and debt_alts else ("" if debt_parts else "no debt concepts filed"))
    if "margins" in fam:
        if meaningful:
            out["net_margin"] = ratio(S, "net_margin", "net_income", "revenue", y, "net income / revenue")
            out["gross_margin"] = ratio(S, "gross_margin", "gross_profit", "revenue", y, "gross profit / revenue")
            if out["gross_margin"]["status"] != "OK":
                rv, cr = S.get("revenue", y), S.get("cost_of_revenue", y)
                if rv and cr and rv["value"]:
                    out["gross_margin"] = _m("gross_margin", (rv["value"] - cr["value"]) / rv["value"], y, [rv, cr], "(revenue - cost of revenue) / revenue (no gross profit line filed)")
            out["operating_margin"] = ratio(S, "operating_margin", "operating_income", "revenue", y, "operating income / revenue")
        else:
            for k in ("net_margin", "gross_margin", "operating_margin"):
                out[k] = _m(k, None, y, [], "x / revenue", "SUPPRESSED", why_not)
    if "growth" in fam:
        prev = [yy for yy in ys if yy < y]
        r0, r1 = (S.get("revenue", prev[-1]) if prev else None), S.get("revenue", y)
        if r0 and r1 and r0["value"] and meaningful:
            out["revenue_growth"] = _m("revenue_growth", r1["value"] / r0["value"] - 1, y, [r0, r1], "revenue / prior-year revenue - 1")
        else:
            out["revenue_growth"] = _m("revenue_growth", None, y, [r0, r1], "revenue / prior-year revenue - 1", "SUPPRESSED" if not meaningful else "UNAVAILABLE",
                                       why_not or "fewer than two revenue years")
    if "leverage" in fam:
        oi, da, ie = S.get("operating_income", y), S.get("da", y), S.get("interest_expense", y)
        ebit_formula = "operating income"
        if not oi:                      # companies that report no operating income line (oil majors, many utilities): EBIT = pre-tax income + interest
            pt = S.get("pretax", y)
            if pt and ie:
                oi = {"value": pt["value"] + ie["value"], "concept": f"derived: {pt['concept']} + {ie['concept']}", "accession": pt["accession"],
                      "filed": pt["filed"], "period_end": y}
                ebit_formula = "pre-tax income + interest expense (no operating income line filed)"
        ebitda = (oi["value"] + (da["value"] if da else 0)) if oi else None
        out["ebitda"] = _m("ebitda", ebitda, y, [oi, da], f"{ebit_formula} + depreciation and amortisation", "OK" if oi else "UNAVAILABLE", "" if oi else "no operating income")
        td = out["total_debt"]["value"]
        out["debt_to_ebitda"] = _m("debt_to_ebitda", td / ebitda if td is not None and ebitda and ebitda > 0 else None, y, debt_parts + [oi, da],
                                   "total debt / EBITDA", "OK" if td is not None and ebitda and ebitda > 0 else "UNAVAILABLE",
                                   "" if td is not None and ebitda and ebitda > 0 else "debt or positive EBITDA missing")
        if oi and ie and ie["value"] and oi["value"] <= 0:
            out["interest_coverage"] = _m("interest_coverage", None, y, [oi, ie], "operating income / interest expense", "SUPPRESSED",
                                          "operating loss: there is no operating profit to cover interest")
        else:
            out["interest_coverage"] = _m("interest_coverage", oi["value"] / ie["value"] if oi and ie and ie["value"] else None, y, [oi, ie],
                                          f"{ebit_formula} / interest expense", "OK" if oi and ie and ie["value"] else "UNAVAILABLE",
                                          "" if oi and ie else "no interest expense or operating income")
        out["ocf_to_debt"] = _m("ocf_to_debt", o["value"] / td if o and td else None, y, [o] + debt_parts,
                                "operating cash flow / total debt (an approximation of the agencies' FFO / debt)", "OK" if o and td else "UNAVAILABLE",
                                "" if o and td else "no debt or no operating cash flow")
        eqv = S.get("equity", y)
        if eqv and eqv["value"] <= 0:
            out["debt_to_equity"] = _m("debt_to_equity", None, y, [eqv], "total debt / equity", "SUPPRESSED", "negative equity (buybacks or losses): the ratio is meaningless")
        else:
            out["debt_to_equity"] = _m("debt_to_equity", td / eqv["value"] if td is not None and eqv else None, y, debt_parts + [eqv], "total debt / equity",
                                       "OK" if td is not None and eqv else "UNAVAILABLE", "" if td is not None and eqv else "debt or equity missing")
    if "capital_intensity" in fam:
        out["capex_to_da"] = ratio(S, "capex_to_da", "capex", "da", y, "capex / depreciation (above 1: the asset base, for a utility the rate base, grows)")
        out["capex_to_ocf"] = ratio(S, "capex_to_ocf", "capex", "ocf", y, "capex / operating cash flow")
        if meaningful:
            out["capex_to_revenue"] = ratio(S, "capex_to_revenue", "capex", "revenue", y, "capex / revenue")
    if "payout" in fam:
        ni = S.get("net_income", y)
        dv = S.get("dividends_paid", y)
        if ni and ni["value"] > 0 and dv:
            out["dividend_payout"] = _m("dividend_payout", dv["value"] / ni["value"], y, [dv, ni], "dividends paid / net income")
        else:
            out["dividend_payout"] = _m("dividend_payout", None, y, [dv, ni], "dividends paid / net income", "SUPPRESSED" if ni and ni["value"] <= 0 else "UNAVAILABLE",
                                        "a payout ratio on a loss is meaningless" if ni and ni["value"] <= 0 else "no dividends or net income")
    if "rnd" in fam:
        out["rnd_expense"] = value(S, "rnd_expense", "rnd", y)
        if meaningful:
            out["rnd_to_revenue"] = ratio(S, "rnd_to_revenue", "rnd", "revenue", y, "R&D / revenue")
    if "working_capital" in fam:
        out["inventory_days"] = ratio(S, "inventory_days", "inventory", "cost_of_revenue", y, "inventory / cost of revenue x 365", 365)
        out["receivable_days"] = ratio(S, "receivable_days", "receivables", "revenue", y, "receivables / revenue x 365", 365) if meaningful else \
            _m("receivable_days", None, y, [], "receivables / revenue x 365", "SUPPRESSED", why_not)
        out["backlog"] = value(S, "backlog", "backlog", y)
    if "runway" in fam:
        ca = [p for p in (S.get("cash", y), S.get("short_investments", y)) if p]
        liquid = _sum(ca) if ca else None
        burn = -o["value"] if o and o["value"] < 0 else None
        out["cash_and_short_investments"] = _m("cash_and_short_investments", liquid, y, ca, "cash + short-term investments", "OK" if ca else "UNAVAILABLE")
        out["operating_cash_burn"] = _m("operating_cash_burn", burn, y, [o], "- operating cash flow, when negative",
                                        "OK" if burn else "NOT APPLICABLE", "" if burn else "operating cash flow is not negative")
        out["runway_years"] = _m("runway_years", liquid / burn if liquid and burn else None, y, ca + [o], "(cash + short-term investments) / operating cash burn",
                                 "OK" if liquid and burn else "NOT APPLICABLE", "" if liquid and burn else "no burn or no cash figure")
        sb = [S.get("shares_basic", yy) for yy in ys]
        sb = [x for x in sb if x]
        if len(sb) >= 2 and sb[0]["value"]:
            out["share_count_growth"] = _m("share_count_growth", (sb[-1]["value"] / sb[0]["value"]) ** (1 / max(1, len(sb) - 1)) - 1, y, [sb[0], sb[-1]],
                                           "annualised growth of weighted-average basic shares (dilution from equity financing)")
    if "bank" in fam:
        nii = S.get("nii", y)
        if not nii:
            ii, ie = S.get("interest_income", y), S.get("bank_interest_expense", y)
            if ii and ie:
                nii = {"value": ii["value"] - ie["value"], "concept": "derived: interest income - interest expense", "accession": ii["accession"],
                       "filed": ii["filed"], "period_end": y}
        out["net_interest_income"] = _m("net_interest_income", nii["value"] if nii else None, y, [nii], "interest income - interest expense", "OK" if nii else "UNAVAILABLE")
        out["provision_for_credit_losses"] = value(S, "provision_for_credit_losses", "provision", y)
        out["deposits"] = value(S, "deposits", "deposits", y)
        out["loans"] = value(S, "loans", "loans", y)
        out["loans_to_deposits"] = ratio(S, "loans_to_deposits", "loans", "deposits", y, "loans / deposits")
        out["equity_to_assets"] = ratio(S, "equity_to_assets", "equity", "assets", y, "equity / total assets (a simple leverage measure; not CET1)")
        out["roa"] = ratio(S, "roa", "net_income", "assets", y, "net income / year-end total assets")
        out["roe"] = ratio(S, "roe", "net_income", "equity", y, "net income / year-end equity", min_den=1.0)
        nx, ni_ = S.get("noninterest_expense", y), S.get("noninterest_income", y)
        if nx and nii and ni_ and (nii["value"] + ni_["value"]):
            out["efficiency_ratio"] = _m("efficiency_ratio", nx["value"] / (nii["value"] + ni_["value"]), y, [nx, nii, ni_],
                                         "noninterest expense / (net interest income + noninterest income)")
        else:
            out["efficiency_ratio"] = _m("efficiency_ratio", None, y, [nx, nii, ni_], "noninterest expense / revenue", "UNAVAILABLE", "inputs missing")
        pv, ln = S.get("provision", y), S.get("loans", y)
        out["provision_to_loans"] = _m("provision_to_loans", pv["value"] / ln["value"] if pv and ln and ln["value"] else None, y, [pv, ln],
                                       "provision / loans", "OK" if pv and ln else "UNAVAILABLE")
        ha, hf, eq = S.get("htm_amortized", y), S.get("htm_fair", y), S.get("equity", y)
        if ha and hf and eq and eq["value"]:
            out["htm_unrealized_loss_to_equity"] = _m("htm_unrealized_loss_to_equity", (hf["value"] - ha["value"]) / eq["value"], y, [ha, hf, eq],
                                                      "(held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show")
        else:
            out["htm_unrealized_loss_to_equity"] = _m("htm_unrealized_loss_to_equity", None, y, [ha, hf, eq], "(HTM fair value - amortised cost) / equity", "UNAVAILABLE",
                                                      "no held-to-maturity fair value or cost filed")
        out["cet1_ratio"] = _m("cet1_ratio", None, y, [], "common equity tier 1 / risk-weighted assets", "NOT IN XBRL", NOT_IN_XBRL["cet1_ratio"])
    if "insurer" in fam:
        pe, li = S.get("premiums_earned", y), S.get("losses_incurred", y)
        ac, ou = S.get("acquisition_costs", y), S.get("other_underwriting", y)
        out["premiums_earned"] = value(S, "premiums_earned", "premiums_earned", y)
        out["loss_ratio"] = ratio(S, "loss_ratio", "losses_incurred", "premiums_earned", y, "losses and loss adjustment expenses / premiums earned")
        if pe and li and (ac or ou) and pe["value"]:
            ex = (ac["value"] if ac else 0) + (ou["value"] if ou else 0)
            out["expense_ratio_approx"] = _m("expense_ratio_approx", ex / pe["value"], y, [ac, ou, pe], "(acquisition cost amortisation + other underwriting) / premiums earned")
            out["combined_ratio_approx"] = _m("combined_ratio_approx", (li["value"] + ex) / pe["value"], y, [li, ac, ou, pe],
                                              "loss ratio + expense ratio, from the income statement (companies report their own definition in text)")
        else:
            out["combined_ratio_approx"] = _m("combined_ratio_approx", None, y, [pe, li, ac, ou], "loss ratio + expense ratio", "UNAVAILABLE", "inputs missing")
        out["investment_income"] = value(S, "investment_income", "investment_income", y)
        out["claim_reserves_to_equity"] = ratio(S, "claim_reserves_to_equity", "claim_reserves", "equity", y, "claim reserves / equity")
    if "reit" in fam:
        ni = S.get("net_income_common", y) or S.get("net_income", y)
        da = S.get("real_estate_da", y)
        gs = S.get("gain_on_sale_re", y)
        im = S.get("re_impairment", y)
        if ni and da:
            ffo = ni["value"] + da["value"] - (gs["value"] if gs else 0) + (im["value"] if im else 0)
            out["ffo"] = _m("ffo", ffo, y, [ni, da, gs, im], "Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments "
                            "(from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests)")
            sh = S.get("shares_diluted", y)
            out["ffo_per_share"] = _m("ffo_per_share", ffo / sh["value"] if sh and sh["value"] else None, y, [sh], "FFO / diluted weighted shares",
                                      "OK" if sh else "UNAVAILABLE")
            dv = S.get("dividends_paid", y)
            out["dividends_to_ffo"] = _m("dividends_to_ffo", dv["value"] / ffo if dv and ffo > 0 else None, y, [dv], "dividends paid / FFO",
                                         "OK" if dv and ffo > 0 else "UNAVAILABLE")
        else:
            out["ffo"] = _m("ffo", None, y, [ni, da], "net income + real estate D&A - gains on sale", "UNAVAILABLE", "net income or depreciation missing")
        reg = S.get("real_estate_gross", y)
        tdv = out["total_debt"]["value"]
        out["debt_to_real_estate_gross"] = _m("debt_to_real_estate_gross", tdv / reg["value"] if tdv and reg and reg["value"] else None, y, debt_parts + [reg],
                                              "total debt / real estate at cost", "OK" if tdv and reg else "UNAVAILABLE", "" if tdv and reg else "debt or real estate at cost missing")
        out["occupancy"] = _m("occupancy", None, y, [], "leased area / total area", "NOT IN XBRL", NOT_IN_XBRL["occupancy"])
    if "utility" in fam:
        out["rate_base"] = _m("rate_base", None, y, [], "regulated asset base", "NOT IN XBRL", NOT_IN_XBRL["rate_base"])
        out["allowed_roe"] = _m("allowed_roe", None, y, [], "allowed return on equity", "NOT IN XBRL", NOT_IN_XBRL["allowed_roe"])
    sh = S.shares_outstanding()
    out["shares_outstanding_cover"] = _m("shares_outstanding_cover", sh["total"] if sh else None, sh["as_of"] if sh else y,
                                         [{"concept": "dei:EntityCommonStockSharesOutstanding", "value": sh["total"], "accession": sh["accession"], "filed": None,
                                           "period_end": sh["as_of"]}] if sh else [],
                                         "sum of the 10-K cover-page counts per class (dated after the fiscal year end)", "OK" if sh else "UNAVAILABLE",
                                         (f"{sh['classes_reported']} classes reported" if sh and sh["classes_reported"] > 1 else "") if sh else "no cover-page count")
    return {"version": VERSION, "cik": S.cik, "name": S.name, "as_of": S.as_of, "source": S.source, "fiscal_year": y, "years": ys,
            "revenue_meaningful": meaningful, "revenue_note": why_not, "profile": profile.get("profile"), "metrics": out}


def history(S: Statements, keys: List[str]) -> Dict[str, Dict[str, Optional[float]]]:
    """Plain annual series for a few keys (for trends in notes)."""
    ys = S.fiscal_years()
    return {k: {y: (S.get(k, y) or {}).get("value") for y in ys} for k in keys}
