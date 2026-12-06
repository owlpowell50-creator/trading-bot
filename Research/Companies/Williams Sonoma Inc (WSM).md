---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 719955
ticker: WSM
sic: "5700"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2017-09-29
fiscal_year: 2017-01-29
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000719955.json
---

# Williams Sonoma Inc (WSM)

> [!info] Built only from SEC filings filed on or before 2017-09-29 (source: `data/fb64/cases/FB64-A-2017-09-29-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: WILLIAMS SONOMA INC; CIK 719955; SIC 5700
- ticker used here: WSM
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5700 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2017-01-29 (10-K filed 2017-03-30)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.08bn | revenue | `SalesRevenueNet` 0001193125-17-104341 |
| Net income | $305.4m | net_income | `NetIncomeLoss` 0001193125-17-104341 |
| Operating cash flow | $524.7m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-104341 |
| Capital expenditure | $197.4m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-104341 |
| Total assets | $2.48bn | assets | `Assets` 0001193125-17-104341 |
| Equity | $1.25bn | equity | `StockholdersEquity` 0001193125-17-104341 |
| Cash | $213.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-17-104341 |
| Free cash flow | $327.3m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-104341; `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-104341 |
| Total debt | $0 | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `LineOfCredit` 0001193125-17-104341 |
| Net margin | 6.0% | net income / revenue | `NetIncomeLoss` 0001193125-17-104341; `SalesRevenueNet` 0001193125-17-104341 |
| Gross margin | 37.0% | gross profit / revenue | `GrossProfit` 0001193125-17-104341; `SalesRevenueNet` 0001193125-17-104341 |
| Operating margin | 9.3% | operating income / revenue | `OperatingIncomeLoss` 0001193125-17-104341; `SalesRevenueNet` 0001193125-17-104341 |
| Revenue growth | 2.2% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0001193125-17-104341; `SalesRevenueNet` 0001193125-17-104341 |
| EBITDA | $645.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-17-104341; `DepreciationDepletionAndAmortization` 0001193125-17-104341 |
| Debt / EBITDA | 0.00x | total debt / EBITDA | `LineOfCredit` 0001193125-17-104341; `OperatingIncomeLoss` 0001193125-17-104341 |
| Long-term debt / equity | 0.00x | total debt / equity | `LineOfCredit` 0001193125-17-104341; `StockholdersEquity` 0001193125-17-104341 |
| Shares outstanding (cover page) | 86.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-17-104341 |

Not reported as a number, with the reason:

- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-01-29

## Five fiscal years

| Item | 2013-02-03 | 2014-02-02 | 2015-02-01 | 2016-01-31 | 2017-01-29 |
|---|---|---|---|---|---|
| Revenue | $4.04bn | $4.39bn | $4.70bn | $4.98bn | $5.08bn |
| Net income | $256.7m | $278.9m | $308.9m | $310.1m | $305.4m |
| Operating cash flow | $364.1m | $453.8m | $461.7m | $544.0m | $524.7m |
| Capex | $205.4m | $194.0m | $204.8m | $202.9m | $197.4m |
| Long-term debt | $3.8m | $2.0m | $0 | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.9% a year from fiscal 2013 to 2017 ($4.04bn to $5.08bn).
- Free cash flow was $327.3m against net income of $305.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLY | 2017-09-29 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
