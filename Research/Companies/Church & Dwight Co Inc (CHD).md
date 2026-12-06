---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 313927
ticker: CHD
sic: "2840"
research_profile: CONSUMER_STAPLES
as_of: 2023-09-29
fiscal_year: 2022-12-31
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb631/cases/FB631-2023-09-29-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000313927.json
---

# Church & Dwight Co Inc (CHD)

> [!info] Built only from SEC filings filed on or before 2023-09-29 (source: `data/fb631/cases/FB631-2023-09-29-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CHURCH & DWIGHT CO INC /DE/; CIK 313927; SIC 2840
- ticker used here: CHD
- research profile: **CONSUMER_STAPLES** (SIC 2840 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2022-12-31 (10-K filed 2023-02-16)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.38bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| Net income | $413.9m | net_income | `NetIncomeLoss` 0000950170-23-003066 |
| Operating cash flow | $885.2m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-003066 |
| Capital expenditure | $178.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-003066 |
| Total assets | $8.35bn | assets | `Assets` 0000950170-23-003066 |
| Equity | $3.49bn | equity | `StockholdersEquity` 0000950170-23-003066 |
| Cash | $270.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-23-003066 |
| Free cash flow | $706.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-003066; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-003066 |
| Total debt | $2.67bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000950170-23-003066; `ShortTermBorrowings` 0000950170-23-003066 |
| Net margin | 7.7% | net income / revenue | `NetIncomeLoss` 0000950170-23-003066; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| Gross margin | 41.9% | gross profit / revenue | `GrossProfit` 0000950170-23-003066; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| Operating margin | 11.1% | operating income / revenue | `OperatingIncomeLoss` 0000950170-23-003066; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| Revenue growth | 3.6% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| EBITDA | $816.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-23-003066; `DepreciationDepletionAndAmortization` 0000950170-23-003066 |
| Debt / EBITDA | 3.27x | total debt / EBITDA | `LongTermDebt` 0000950170-23-003066; `ShortTermBorrowings` 0000950170-23-003066 |
| Interest coverage | 6.67x | operating income / interest expense | `OperatingIncomeLoss` 0000950170-23-003066; `InterestExpense` 0000950170-23-003066 |
| Operating cash flow / debt | 33.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-003066; `LongTermDebt` 0000950170-23-003066 |
| Long-term debt / equity | 0.77x | total debt / equity | `LongTermDebt` 0000950170-23-003066; `ShortTermBorrowings` 0000950170-23-003066 |
| Dividend payout | 61.6% | dividends paid / net income | `PaymentsOfDividends` 0000950170-23-003066; `NetIncomeLoss` 0000950170-23-003066 |
| Inventory days | 76 days | inventory / cost of revenue x 365 | `InventoryNet` 0000950170-23-003066; `CostOfRevenue` 0000950170-23-003066 |
| Receivable days | 29 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000950170-23-003066; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-23-003066 |
| Shares outstanding (cover page) | 244.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-23-003066 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2022-12-31

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Revenue | $4.15bn | $4.36bn | $4.90bn | $5.19bn | $5.38bn |
| Net income | $568.6m | $615.9m | $785.9m | $827.5m | $413.9m |
| Operating cash flow | $763.6m | $864.5m | $990.3m | $993.8m | $885.2m |
| Capex | $60.4m | $73.7m | $98.9m | $118.8m | $178.8m |
| Long-term debt | $1.51bn | $1.81bn | $1.81bn | $1.61bn | $2.60bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.7% a year from fiscal 2018 to 2022 ($4.15bn to $5.38bn).
- Free cash flow was $706.4m against net income of $413.9m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-09-29-S2 | 2023-09-29 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
