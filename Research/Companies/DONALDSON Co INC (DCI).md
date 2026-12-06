---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 29644
ticker: DCI
sic: "3564"
research_profile: INDUSTRIAL
as_of: 2017-09-29
fiscal_year: 2017-07-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000029644.json
---

# DONALDSON Co INC (DCI)

> [!info] Built only from SEC filings filed on or before 2017-09-29 (source: `data/fb64/cases/FB64-A-2017-09-29-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DONALDSON Co INC; CIK 29644; SIC 3564
- ticker used here: DCI
- research profile: **INDUSTRIAL** (SIC 3564 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2017-07-31 (10-K filed 2017-09-22)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.37bn | revenue | `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Net income | $232.8m | net_income | `NetIncomeLoss` 0000029644-17-000019 |
| Operating cash flow | $310.3m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000029644-17-000019 |
| Capital expenditure | $65.9m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000029644-17-000019 |
| Total assets | $1.98bn | assets | `Assets` 0000029644-17-000019 |
| Equity | $854.5m | equity | `StockholdersEquity` 0000029644-17-000019 |
| Cash | $308.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000029644-17-000019 |
| Free cash flow | $244.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000029644-17-000019; `PaymentsToAcquirePropertyPlantAndEquipment` 0000029644-17-000019 |
| Total debt | $611.2m | LongTermDebt + short-term borrowings | `LongTermDebt` 0000029644-17-000019; `ShortTermBorrowings` 0000029644-17-000019 |
| Net margin | 9.8% | net income / revenue | `NetIncomeLoss` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Gross margin | 34.7% | gross profit / revenue | `GrossProfit` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Operating margin | 13.9% | operating income / revenue | `OperatingIncomeLoss` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Revenue growth | 6.8% | revenue / prior-year revenue - 1 | `SalesRevenueGoodsNet` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| EBITDA | $403.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000029644-17-000019; `DepreciationDepletionAndAmortization` 0000029644-17-000019 |
| Debt / EBITDA | 1.51x | total debt / EBITDA | `LongTermDebt` 0000029644-17-000019; `ShortTermBorrowings` 0000029644-17-000019 |
| Interest coverage | 16.85x | operating income / interest expense | `OperatingIncomeLoss` 0000029644-17-000019; `InterestExpense` 0000029644-17-000019 |
| Operating cash flow / debt | 50.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000029644-17-000019; `LongTermDebt` 0000029644-17-000019 |
| Long-term debt / equity | 0.72x | total debt / equity | `LongTermDebt` 0000029644-17-000019; `ShortTermBorrowings` 0000029644-17-000019 |
| Capex / depreciation | 0.88x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000029644-17-000019; `DepreciationDepletionAndAmortization` 0000029644-17-000019 |
| Capex / operating cash flow | 21.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000029644-17-000019; `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000029644-17-000019 |
| Capex / revenue | 2.8% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Inventory days | 69 days | inventory / cost of revenue x 365 | `InventoryNet` 0000029644-17-000019; `CostOfGoodsSold` 0000029644-17-000019 |
| Receivable days | 77 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000029644-17-000019; `SalesRevenueGoodsNet` 0000029644-17-000019 |
| Shares outstanding (cover page) | 129.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000029644-17-000019 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-07-31

## Five fiscal years

| Item | 2013-07-31 | 2014-07-31 | 2015-07-31 | 2016-07-31 | 2017-07-31 |
|---|---|---|---|---|---|
| Revenue | $2.44bn | $2.47bn | $2.37bn | $2.22bn | $2.37bn |
| Net income | $247.4m | $260.2m | $208.1m | $190.8m | $232.8m |
| Operating cash flow | $315.9m | $317.8m | $212.8m | $286.1m | $310.3m |
| Capex | $94.9m | $97.2m | $93.8m | $72.9m | $65.9m |
| Long-term debt | $201.4m | $245.5m | $391.0m | $403.0m | $587.9m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -0.7% a year from fiscal 2013 to 2017 ($2.44bn to $2.37bn).
- Free cash flow was $244.4m against net income of $232.8m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 1.51x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 16.85x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 34.7% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLI | 2017-09-29 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
