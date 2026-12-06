---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1144215
ticker: AYI
sic: "3640"
research_profile: INDUSTRIAL
as_of: 2020-06-30
fiscal_year: 2019-08-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001144215.json
---

# Acuity Brands Inc (AYI)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ACUITY BRANDS INC; CIK 1144215; SIC 3640
- ticker used here: AYI
- research profile: **INDUSTRIAL** (SIC 3640 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2019-08-31 (10-K filed 2019-10-29)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.67bn | revenue | `Revenues` 0001144215-19-000114 |
| Net income | $330.4m | net_income | `NetIncomeLoss` 0001144215-19-000114 |
| Operating cash flow | $494.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001144215-19-000114 |
| Capital expenditure | $53.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001144215-19-000114 |
| Total assets | $3.17bn | assets | `Assets` 0001144215-19-000114 |
| Equity | $1.92bn | equity | `StockholdersEquity` 0001144215-19-000114 |
| Cash | $461.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001144215-19-000114 |
| Free cash flow | $441.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001144215-19-000114; `PaymentsToAcquirePropertyPlantAndEquipment` 0001144215-19-000114 |
| Total debt | $356.6m | LongTermDebt | `LongTermDebt` 0001144215-19-000114 |
| Net margin | 9.0% | net income / revenue | `NetIncomeLoss` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| Gross margin | 40.3% | gross profit / revenue | `GrossProfit` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| Operating margin | 12.6% | operating income / revenue | `OperatingIncomeLoss` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| Revenue growth | -0.2% | revenue / prior-year revenue - 1 | `Revenues` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| EBITDA | $551.2m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001144215-19-000114; `DepreciationDepletionAndAmortization` 0001144215-19-000114 |
| Debt / EBITDA | 0.65x | total debt / EBITDA | `LongTermDebt` 0001144215-19-000114; `OperatingIncomeLoss` 0001144215-19-000114 |
| Interest coverage | 12.72x | operating income / interest expense | `OperatingIncomeLoss` 0001144215-19-000114; `InterestExpense` 0001144215-19-000114 |
| Operating cash flow / debt | 138.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001144215-19-000114; `LongTermDebt` 0001144215-19-000114 |
| Long-term debt / equity | 0.19x | total debt / equity | `LongTermDebt` 0001144215-19-000114; `StockholdersEquity` 0001144215-19-000114 |
| Capex / depreciation | 0.60x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001144215-19-000114; `DepreciationDepletionAndAmortization` 0001144215-19-000114 |
| Capex / operating cash flow | 10.7% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001144215-19-000114; `NetCashProvidedByUsedInOperatingActivities` 0001144215-19-000114 |
| Capex / revenue | 1.4% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| Inventory days | 57 days | inventory / cost of revenue x 365 | `InventoryNet` 0001144215-19-000114; `CostOfGoodsAndServicesSold` 0001144215-19-000114 |
| Receivable days | 56 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001144215-19-000114; `Revenues` 0001144215-19-000114 |
| Shares outstanding (cover page) | 39.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001144215-19-000114 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2019-08-31

## Five fiscal years

| Item | 2015-08-31 | 2016-08-31 | 2017-08-31 | 2018-08-31 | 2019-08-31 |
|---|---|---|---|---|---|
| Revenue | $2.71bn | $3.29bn | $3.51bn | $3.68bn | $3.67bn |
| Net income | $222.1m | $290.8m | $321.7m | $349.6m | $330.4m |
| Operating cash flow | $288.9m | $387.9m | $336.6m | $351.5m | $494.7m |
| Capex | $56.5m | $83.7m | $67.3m | $43.6m | $53.0m |
| Long-term debt | $352.4m | $355.0m | $356.5m | $356.4m | $347.5m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.9% a year from fiscal 2015 to 2019 ($2.71bn to $3.67bn).
- Free cash flow was $441.7m against net income of $330.4m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 0.65x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 12.72x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 40.3% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLK | 2020-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
