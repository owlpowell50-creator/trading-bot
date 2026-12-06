---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1260221
ticker: TDG
sic: "3728"
research_profile: INDUSTRIAL
as_of: 2024-03-28
fiscal_year: 2023-09-30
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2024-03-28-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001260221.json
---

# TransDigm Group INC (TDG)

> [!info] Built only from SEC filings filed on or before 2024-03-28 (source: `data/fb631/cases/FB631-2024-03-28-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TransDigm Group INC; CIK 1260221; SIC 3728
- ticker used here: TDG
- research profile: **INDUSTRIAL** (SIC 3728 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2023-09-30 (10-K filed 2023-11-09)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.58bn | revenue | `Revenues` 0001260221-23-000081 |
| Net income | $1.30bn | net_income | `NetIncomeLoss` 0001260221-23-000081 |
| Operating cash flow | $1.38bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001260221-23-000081 |
| Capital expenditure | $139.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001260221-23-000081 |
| Total assets | $19.97bn | assets | `Assets` 0001260221-23-000081 |
| Equity | -$1.98bn | equity | `StockholdersEquity` 0001260221-23-000081 |
| Cash | $3.47bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001260221-23-000081 |
| Free cash flow | $1.24bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001260221-23-000081; `PaymentsToAcquirePropertyPlantAndEquipment` 0001260221-23-000081 |
| Total debt | $19.47bn | long-term debt (non-current) + current debt | `LongTermDebt` 0001260221-23-000081; `LongTermDebtCurrent` 0001260221-23-000081 |
| Net margin | 19.7% | net income / revenue | `NetIncomeLoss` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| Gross margin | 58.3% | gross profit / revenue | `GrossProfit` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| Operating margin | 44.4% | operating income / revenue | `OperatingIncomeLoss` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| Revenue growth | 21.3% | revenue / prior-year revenue - 1 | `Revenues` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| EBITDA | $3.19bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001260221-23-000081; `DepreciationDepletionAndAmortization` 0001260221-23-000081 |
| Debt / EBITDA | 6.10x | total debt / EBITDA | `LongTermDebt` 0001260221-23-000081; `LongTermDebtCurrent` 0001260221-23-000081 |
| Interest coverage | 2.52x | operating income / interest expense | `OperatingIncomeLoss` 0001260221-23-000081; `InterestPaidNet` 0001260221-23-000081 |
| Operating cash flow / debt | 7.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001260221-23-000081; `LongTermDebt` 0001260221-23-000081 |
| Capex / depreciation | 0.52x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001260221-23-000081; `DepreciationDepletionAndAmortization` 0001260221-23-000081 |
| Capex / operating cash flow | 10.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001260221-23-000081; `NetCashProvidedByUsedInOperatingActivities` 0001260221-23-000081 |
| Capex / revenue | 2.1% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| Inventory days | 215 days | inventory / cost of revenue x 365 | `InventoryNet` 0001260221-23-000081; `CostOfGoodsAndServicesSold` 0001260221-23-000081 |
| Receivable days | 68 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001260221-23-000081; `Revenues` 0001260221-23-000081 |
| Shares outstanding (cover page) | 55.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001260221-23-000081 |

Not reported as a number, with the reason:

- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2023-09-30

## Five fiscal years

| Item | 2019-09-30 | 2020-09-30 | 2021-09-30 | 2022-09-30 | 2023-09-30 |
|---|---|---|---|---|---|
| Revenue | $5.22bn | $5.10bn | $4.80bn | $5.43bn | $6.58bn |
| Net income | $890.0m | $699.0m | $680.0m | $866.0m | $1.30bn |
| Operating cash flow | $1.01bn | $1.21bn | $913.0m | $948.0m | $1.38bn |
| Capex | $102.0m | $105.0m | $105.0m | $119.0m | $139.0m |
| Long-term debt | $16.47bn | $19.38bn | $19.65bn | $19.45bn | $19.40bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.0% a year from fiscal 2019 to 2023 ($5.22bn to $6.58bn).
- Free cash flow was $1.24bn against net income of $1.30bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 6.10x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 2.52x is below the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 58.3% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-03-28-S1 | 2024-03-28 | NO TRADE | FB63.1 case | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
