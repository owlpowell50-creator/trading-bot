---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 100493
ticker: TSN
sic: "2015"
research_profile: CONSUMER_STAPLES
as_of: 2017-03-31
fiscal_year: 2016-10-01
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000100493.json
---

# Tyson Foods Inc (TSN)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TYSON FOODS INC; CIK 100493; SIC 2015
- ticker used here: TSN
- research profile: **CONSUMER_STAPLES** (SIC 2015 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2016-10-01 (10-K filed 2016-11-21)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $36.88bn | revenue | `SalesRevenueNet` 0000100493-16-000281 |
| Net income | $1.77bn | net_income | `NetIncomeLoss` 0000100493-16-000281 |
| Operating cash flow | $2.72bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000100493-16-000281 |
| Capital expenditure | $695.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000100493-16-000281 |
| Total assets | $22.37bn | assets | `Assets` 0000100493-16-000281 |
| Equity | $9.61bn | equity | `StockholdersEquity` 0000100493-16-000281 |
| Cash | $349.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000100493-16-000281 |
| Free cash flow | $2.02bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000100493-16-000281; `PaymentsToAcquirePropertyPlantAndEquipment` 0000100493-16-000281 |
| Total debt | $6.28bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0000100493-16-000281 |
| Net margin | 4.8% | net income / revenue | `NetIncomeLoss` 0000100493-16-000281; `SalesRevenueNet` 0000100493-16-000281 |
| Gross margin | 12.7% | gross profit / revenue | `GrossProfit` 0000100493-16-000281; `SalesRevenueNet` 0000100493-16-000281 |
| Operating margin | 7.7% | operating income / revenue | `OperatingIncomeLoss` 0000100493-16-000281; `SalesRevenueNet` 0000100493-16-000281 |
| Revenue growth | -10.9% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0000100493-16-000281; `SalesRevenueNet` 0000100493-16-000281 |
| EBITDA | $3.53bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000100493-16-000281; `DepreciationDepletionAndAmortization` 0000100493-16-000281 |
| Debt / EBITDA | 1.78x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0000100493-16-000281; `OperatingIncomeLoss` 0000100493-16-000281 |
| Interest coverage | 11.71x | operating income / interest expense | `OperatingIncomeLoss` 0000100493-16-000281; `InterestPaidNet` 0000100493-16-000281 |
| Operating cash flow / debt | 43.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000100493-16-000281; `DebtAndCapitalLeaseObligations` 0000100493-16-000281 |
| Long-term debt / equity | 0.65x | total debt / equity | `DebtAndCapitalLeaseObligations` 0000100493-16-000281; `StockholdersEquity` 0000100493-16-000281 |
| Dividend payout | 12.2% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000100493-16-000281; `NetIncomeLoss` 0000100493-16-000281 |
| Inventory days | 31 days | inventory / cost of revenue x 365 | `InventoryNet` 0000100493-16-000281; `CostOfGoodsSold` 0000100493-16-000281 |
| Receivable days | 15 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000100493-16-000281; `SalesRevenueNet` 0000100493-16-000281 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2016-10-01
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2012-09-29 | 2013-09-28 | 2014-09-27 | 2015-10-03 | 2016-10-01 |
|---|---|---|---|---|---|
| Revenue | $33.05bn | $34.37bn | $37.58bn | $41.37bn | $36.88bn |
| Net income | $583.0m | $778.0m | $864.0m | $1.22bn | $1.77bn |
| Operating cash flow | $1.19bn | $1.31bn | $1.18bn | $2.57bn | $2.72bn |
| Capex | $690.0m | $558.0m | $632.0m | $854.0m | $695.0m |
| Long-term debt | $1.92bn | $1.90bn | $7.54bn | $5.97bn | $6.20bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.8% a year from fiscal 2012 to 2016 ($33.05bn to $36.88bn).
- Free cash flow was $2.02bn against net income of $1.77bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of TSN cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLP | 2017-03-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
