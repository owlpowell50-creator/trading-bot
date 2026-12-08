"""protocol.py - FB69.2's rules, fixed and registered before the first real run."""
from __future__ import annotations

PROTOCOL_ID = "FB692-PROTOCOL-1"

SCOPE = ("filers held in FB69.1's v2-spac universe (all of their own trading counted) in a month where v2.1 does not hold "
         "them: the point-in-time operating test keeps them out (FB69.1: 296 filers, 2,687 stock-months)")
CLASSES = {
    "VERIFIED SUCCESSOR": "a predecessor CIK whose first-filed annual figures equal the successor's own comparative figures "
                          "for the same fiscal years: the same reporting entity under a new registrant (holding-company "
                          "reorganisation, redomicile, merger into a new parent where the old parent is the accounting acquirer)",
    "DIFFERENT REPORTING ENTITY": "(amendment 2: name similarity at least 0.5, so one shared word is not a 'match') a name-matched earlier registrant whose figures do NOT equal the successor's comparatives "
                                  "(a merger of equals with another accounting acquirer, a spin-off, a new entity): not mapped",
    "EARLIER TRADING, NO PREDECESSOR": "the symbol traded long before the filer's first report and no predecessor's figures "
                                       "match: another issuer's trading under a reused ticker (LandBridge on L Brands' LB), or a "
                                       "merger whose accounting acquirer is not an SEC 10-K filer (Smurfit Westrock): correctly "
                                       "excluded (amendment 1; was 'TICKER REUSE', which claimed more than the evidence shows)",
    "PRE-REVENUE COMPANY": "the filer reported for more than a year before its first revenue and no revenue concept of any "
                           "kind appears earlier: FB69.1's operating test (revenue AND assets) keeps it out by design; whether "
                           "pre-revenue companies belong in FB40's universe is a policy question, not a data defect (amendment 1)",
    "FOREIGN-FILER YEARS": "the filer itself reported on 20-F / 40-F before switching to 10-K: FB40 counts annual 10-K forms only",
    "REVENUE CONCEPT OUTSIDE FB40'S MAP": "the filer reported annual revenue earlier under a concept FB40's list lacks: a coverage "
                                         "gap, reported (FB69.1 v2.1's verified equivalents are the repair path)",
    "NEW ISSUER": "the filer's first 10-K is its first report and no earlier registrant matches (an IPO or spin-off whose "
                  "pre-listing trading is when-issued or another line)",
    "UNRESOLVED": "none of the above could be established from the evidence fetched",
}
NAME_STOP = ["inc", "incorporated", "corp", "corporation", "co", "company", "companies", "ltd", "limited", "plc", "sa",
             "nv", "ag", "se", "llc", "lp", "l p", "holdings", "holding", "group", "the", "de", "new", "global", "trust",
             "partners", "international", "intl", "enterprises", "finance", "18"]
CANDIDATE_RULES = {
    "name": "the predecessor's current or any former name shares the successor's first significant name token "
            "(after removing NAME_STOP words and punctuation)",
    "timing": "the predecessor filed a 10-K or 10-Q before the successor's first periodic report, and its last one is no "
              "more than 18 months before it (amendment 1: no upper bound - a predecessor that keeps filing as a subsidiary, "
              "Sinclair Broadcast Group, still counts)",
    "tokens": "amendment 1: every significant token (4+ letters, not a generic industry word) of the successor's names, not "
              "only the first, is looked up (HF Sinclair -> Sinclair)",
    "max_candidates": 12,
    "different_entity_min_similarity": 0.5,
    "succession_forms": ["8-K12B", "8-K12G3", "8-K12B/A", "8-K12G3/A"],
}
OVERLAP = {"labels": ["revenue", "net_income", "assets", "equity_total"], "rel_tol": 0.005, "contradict": 0.05,
           "min_equal": 2,
           "rule": "for fiscal years the successor reports as comparatives (ending before its first periodic report), the "
                   "successor's own earliest-filed value and the predecessor's first-filed value. Amendment 1: a label is "
                   "EQUAL when at least one of its years agrees within 0.5%. 3 or more labels equal -> VERIFIED SUCCESSOR "
                   "(year-label pairs beyond 5% are recorded as reporting differences: restatements or a different concept "
                   "tagged); 2 equal and no pair beyond 5% -> VERIFIED SUCCESSOR; 2 equal with a pair beyond 5% -> "
                   "UNRESOLVED; at most 1 equal and a pair beyond 5% -> DIFFERENT REPORTING ENTITY. (A different reporting "
                   "entity changes every statement; a difference confined to one or two labels while the others match "
                   "to the dollar is tagging or restatement.)"}
GENERIC_TOKENS = ["energy", "technologies", "technology", "therapeutics", "pharmaceuticals", "financial", "capital", "systems",
                  "services", "industries", "resources", "brands", "health", "healthcare", "bancorp", "bank", "properties",
                  "realty", "partners", "solutions", "networks", "entertainment", "media", "communications", "holdco",
                  "acquisition", "corp", "america", "american", "national", "united", "first", "north", "south", "group"]
REVENUE_CONCEPT_EXCLUDE = ["ProForma", "EquityMethod", "Summarized", "Deferred", "Unbilled", "RemainingPerformance",
                           "Percentage", "Liability", "Receivable", "Recognized", "Cost", "Expense", "Reduction",
                           "Adjustment", "Increase", "Decrease", "Segment", "Interest", "Investment", "Gain", "Loss"]
MERGE = {"rule": "v2.2 = v2.1 with, for a VERIFIED SUCCESSOR only, the predecessor's v2.1 lists merged in (per label and "
                 "fiscal-year end, the earliest filing wins; every value still usable only from the day after it was "
                 "filed) and the successor's operating date set to the predecessor's when earlier. Former shells (FB69.1 "
                 "'combined' identities) on either side are not merged.",
         "identity_evidence": "the link uses the successor's later comparative figures as IDENTITY evidence (same reporting "
                              "entity); no value from them enters a factor before it was filed"}
TRUNC_MONTHS = ["2018-06", "2020-12", "2021-06", "2021-12", "2022-06", "2022-12", "2023-06", "2024-06"]
INDEPENDENT = {"sample": "every VERIFIED SUCCESSOR link and every DIFFERENT REPORTING ENTITY verdict",
               "method": "tools/fb70/independent.py's first-filed reader on data.sec.gov companyfacts (not FB69.1's "
                         "rawlite pipeline), recomputing the overlap equalities"}
COVERAGE = {
    "working_capital": {"AssetsCurrent": "current assets", "LiabilitiesCurrent": "current liabilities",
                        "AccountsReceivableNetCurrent": "receivables", "InventoryNet": "inventory",
                        "AccountsPayableCurrent": "payables"},
    "debt": {"LongTermDebt": "long-term debt incl. current portion", "LongTermDebtNoncurrent": "long-term debt, non-current",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths": "principal due within 1 year",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo": "principal due in year 2",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearThree": "principal due in year 3",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFour": "principal due in year 4",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFive": "principal due in year 5",
             "LongTermDebtMaturitiesRepaymentsOfPrincipalAfterYearFive": "principal due after year 5",
             "InterestExpense": "interest expense", "InterestPaidNet": "interest paid (cash)"},
    "capital_allocation": {"ShareBasedCompensation": "stock-based compensation (cash-flow add-back)",
                           "PaymentsForRepurchaseOfCommonStock": "share buybacks (cash)",
                           "PaymentsOfDividends": "dividends paid (cash)", "PaymentsOfDividendsCommonStock": "common dividends paid",
                           "PaymentsToAcquireBusinessesNetOfCashAcquired": "acquisitions (cash, net of cash acquired)",
                           "BusinessAcquisitionsProFormaRevenue": "pro forma revenue as if acquisitions closed at the start"},
    "quality": {"IncreaseDecreaseInAccountsReceivable": "change in receivables (cash flow)",
                "IncreaseDecreaseInInventories": "change in inventories (cash flow)",
                "DepreciationDepletionAndAmortization": "depreciation and amortisation",
                "GoodwillImpairmentLoss": "goodwill impairment", "RestructuringCharges": "restructuring charges"},
    "rule": "annual 10-K values, first filed (later amendments kept beside as revisions); no concept substitutes for another; "
            "a missing concept stays missing",
}


def as_dict() -> dict:
    return {"id": PROTOCOL_ID, "scope": SCOPE, "classes": CLASSES, "name_stop": NAME_STOP, "candidates": CANDIDATE_RULES,
            "overlap": OVERLAP, "generic_tokens": GENERIC_TOKENS,
            "revenue_concept_exclude": REVENUE_CONCEPT_EXCLUDE, "merge": MERGE, "trunc_months": TRUNC_MONTHS, "independent": INDEPENDENT, "coverage": COVERAGE}
