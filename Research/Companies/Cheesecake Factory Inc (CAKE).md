---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 887596
ticker: CAKE
sic: "5812"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2017-03-31
fiscal_year: 2017-01-03
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000887596.json
---

# Cheesecake Factory Inc (CAKE)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CHEESECAKE FACTORY INC; CIK 887596; SIC 5812
- ticker used here: CAKE
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5812 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2017-01-03 (10-K filed 2017-03-02)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.28bn | revenue | `SalesRevenueNet` 0001104659-17-013246 |
| Net income | $139.5m | net_income | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001104659-17-013246 |
| Operating cash flow | $302.5m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001104659-17-013246 |
| Capital expenditure | $115.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-17-013246 |
| Total assets | $1.29bn | assets | `Assets` 0001104659-17-013246 |
| Equity | $603.2m | equity | `StockholdersEquity` 0001104659-17-013246 |
| Cash | $53.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104659-17-013246 |
| Free cash flow | $186.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001104659-17-013246; `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-17-013246 |
| Total debt | $0 | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `LineOfCredit` 0001104659-17-013246 |
| Net margin | 6.1% | net income / revenue | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001104659-17-013246; `SalesRevenueNet` 0001104659-17-013246 |
| Gross margin | 76.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `SalesRevenueNet` 0001104659-17-013246; `CostOfGoodsAndServicesSold` 0001104659-17-013246 |
| Operating margin | 8.8% | operating income / revenue | `OperatingIncomeLoss` 0001104659-17-013246; `SalesRevenueNet` 0001104659-17-013246 |
| Revenue growth | 8.3% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0001104659-17-013246; `SalesRevenueNet` 0001104659-17-013246 |
| EBITDA | $289.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001104659-17-013246; `DepreciationDepletionAndAmortization` 0001104659-17-013246 |
| Debt / EBITDA | 0.00x | total debt / EBITDA | `LineOfCredit` 0001104659-17-013246; `OperatingIncomeLoss` 0001104659-17-013246 |
| Long-term debt / equity | 0.00x | total debt / equity | `LineOfCredit` 0001104659-17-013246; `StockholdersEquity` 0001104659-17-013246 |
| Inventory days | 24 days | inventory / cost of revenue x 365 | `InventoryNet` 0001104659-17-013246; `CostOfGoodsAndServicesSold` 0001104659-17-013246 |
| Receivable days | 3 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001104659-17-013246; `SalesRevenueNet` 0001104659-17-013246 |
| Shares outstanding (cover page) | 47.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001104659-17-013246 |

Not reported as a number, with the reason:

- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-01-03

## Five fiscal years

| Item | 2013-01-01 | 2013 | 2014-12-30 | 2015-12-29 | 2017-01-03 |
|---|---|---|---|---|---|
| Revenue | $1.81bn | $1.88bn | $1.98bn | $2.10bn | $2.28bn |
| Net income | $98.4m | $114.4m | $101.3m | $116.5m | $139.5m |
| Operating cash flow | $195.4m | $204.8m | $239.6m | $235.4m | $302.5m |
| Capex | $86.4m | $106.3m | $114.0m | $153.9m | $115.8m |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.9% a year from fiscal 2013 to 2017 ($1.81bn to $2.28bn).
- Free cash flow was $186.7m against net income of $139.5m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLY | 2017-03-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
