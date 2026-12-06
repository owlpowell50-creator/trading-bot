---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1180262
ticker: HLF
sic: "5122"
research_profile: HEALTH_CARE
as_of: 2020-12-31
fiscal_year: 2019-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001180262.json
---

# Herbalife Nutrition Ltd. (HLF)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HERBALIFE NUTRITION LTD.; CIK 1180262; SIC 5122
- ticker used here: HLF
- research profile: **HEALTH_CARE** (SIC 5122 -> HEALTH_CARE)

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $4.88bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| Net income | $311.0m | net_income | `NetIncomeLoss` 0001564590-20-005039 |
| Operating cash flow | $457.5m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005039 |
| Capital expenditure | $106.1m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005039 |
| Total assets | $2.68bn | assets | `Assets` 0001564590-20-005039 |
| Equity | -$390.0m | equity | `StockholdersEquity` 0001564590-20-005039 |
| Cash | $839.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-20-005039 |
| Free cash flow | $351.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005039; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005039 |
| Total debt | $1.80bn | LongTermDebt | `LongTermDebt` 0001564590-20-005039 |
| Net margin | 6.4% | net income / revenue | `NetIncomeLoss` 0001564590-20-005039; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| Gross margin | 80.4% | gross profit / revenue | `GrossProfit` 0001564590-20-005039; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| Operating margin | 11.6% | operating income / revenue | `OperatingIncomeLoss` 0001564590-20-005039; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| Revenue growth | -0.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| EBITDA | $665.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001564590-20-005039; `DepreciationAndAmortization` 0001564590-20-005039 |
| Debt / EBITDA | 2.71x | total debt / EBITDA | `LongTermDebt` 0001564590-20-005039; `OperatingIncomeLoss` 0001564590-20-005039 |
| Interest coverage | 3.71x | operating income / interest expense | `OperatingIncomeLoss` 0001564590-20-005039; `InterestExpense` 0001564590-20-005039 |
| Operating cash flow / debt | 25.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005039; `LongTermDebt` 0001564590-20-005039 |
| Capex / depreciation | 1.09x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005039; `DepreciationAndAmortization` 0001564590-20-005039 |
| Capex / operating cash flow | 23.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005039; `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005039 |
| Capex / revenue | 2.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005039; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-20-005039 |
| Shares outstanding (cover page) | 147.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001564590-20-005039 |

Not reported as a number, with the reason:

- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless
- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2019-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $4.47bn | $4.49bn | $4.43bn | $4.89bn | $4.88bn |
| Net income | $339.1m | $260.0m | $213.9m | $296.6m | $311.0m |
| Operating cash flow | $628.7m | $367.3m | $590.8m | $648.4m | $457.5m |
| Capex | $79.0m | $143.4m | $95.5m | $84.0m | $106.1m |
| Long-term debt | $1.39bn | $1.44bn | $2.17bn | $1.77bn | $1.78bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.2% a year from fiscal 2015 to 2019 ($4.47bn to $4.88bn).
- Free cash flow was $351.4m against net income of $311.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLY | 2020-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
