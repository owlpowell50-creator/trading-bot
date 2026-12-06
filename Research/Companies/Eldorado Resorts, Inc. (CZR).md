---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1590895
ticker: CZR
sic: "7011"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2018-12-31
fiscal_year: 2017-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001590895.json
---

# Eldorado Resorts, Inc. (CZR)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Eldorado Resorts, Inc.; CIK 1590895; SIC 7011
- ticker used here: CZR
- research profile: **CONSUMER_DISCRETIONARY** (SIC 7011 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2017-12-31 (10-K filed 2018-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.47bn | revenue | `Revenues` 0001564590-18-003554 |
| Net income | $73.9m | net_income | `NetIncomeLoss` 0001564590-18-003554 |
| Operating cash flow | $130.2m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001564590-18-003554 |
| Capital expenditure | $83.5m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-18-003554 |
| Total assets | $3.55bn | assets | `Assets` 0001564590-18-003554 |
| Equity | $945.1m | equity | `StockholdersEquity` 0001564590-18-003554 |
| Cash | $134.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-18-003554 |
| Free cash flow | $46.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001564590-18-003554; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-18-003554 |
| Total debt | $2.21bn | LongTermDebt | `LongTermDebt` 0001564590-18-003554 |
| Net margin | 5.0% | net income / revenue | `NetIncomeLoss` 0001564590-18-003554; `Revenues` 0001564590-18-003554 |
| Operating margin | 6.4% | operating income / revenue | `OperatingIncomeLoss` 0001564590-18-003554; `Revenues` 0001564590-18-003554 |
| Revenue growth | 65.0% | revenue / prior-year revenue - 1 | `Revenues` 0001564590-18-003554; `Revenues` 0001564590-18-003554 |
| EBITDA | $200.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001564590-18-003554; `DepreciationAndAmortization` 0001564590-18-003554 |
| Debt / EBITDA | 11.01x | total debt / EBITDA | `LongTermDebt` 0001564590-18-003554; `OperatingIncomeLoss` 0001564590-18-003554 |
| Interest coverage | 0.95x | operating income / interest expense | `OperatingIncomeLoss` 0001564590-18-003554; `InterestExpense` 0001564590-18-003554 |
| Operating cash flow / debt | 5.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001564590-18-003554; `LongTermDebt` 0001564590-18-003554 |
| Long-term debt / equity | 2.34x | total debt / equity | `LongTermDebt` 0001564590-18-003554; `StockholdersEquity` 0001564590-18-003554 |
| Receivable days | 11 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001564590-18-003554; `Revenues` 0001564590-18-003554 |
| Shares outstanding (cover page) | 77.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001564590-18-003554 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-12-31

## Five fiscal years

| Item | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| Revenue | $247.2m | $361.8m | $719.8m | $892.9m | $1.47bn |
| Net income | $18.9m | -$14.4m | $114.2m | $24.8m | $73.9m |
| Operating cash flow | $23.5m | $31.6m | $56.7m | $97.6m | $130.2m |
| Capex | $7.4m | $10.6m | $36.8m | $47.4m | $83.5m |
| Long-term debt | $168.0m | $775.1m | $861.7m | $795.9m | $2.19bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +56.3% a year from fiscal 2013 to 2017 ($247.2m to $1.47bn).
- Free cash flow was $46.7m against net income of $73.9m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLY | 2018-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
