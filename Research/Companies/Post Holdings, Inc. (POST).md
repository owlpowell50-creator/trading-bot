---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1530950
ticker: POST
sic: "2040"
research_profile: CONSUMER_STAPLES
as_of: 2024-03-28
fiscal_year: 2023-09-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb631/cases/FB631-2024-03-28-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001530950.json
---

# Post Holdings, Inc. (POST)

> [!info] Built only from SEC filings filed on or before 2024-03-28 (source: `data/fb631/cases/FB631-2024-03-28-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Post Holdings, Inc.; CIK 1530950; SIC 2040
- ticker used here: POST
- research profile: **CONSUMER_STAPLES** (SIC 2040 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2023-09-30 (10-K filed 2023-11-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.99bn | revenue | `Revenues` 0001530950-23-000350 |
| Net income | $301.3m | net_income | `NetIncomeLoss` 0001530950-23-000350 |
| Operating cash flow | $750.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001530950-23-000350 |
| Capital expenditure | $303.0m | capex | `PaymentsToAcquireProductiveAssets` 0001530950-23-000350 |
| Total assets | $11.65bn | assets | `Assets` 0001530950-23-000350 |
| Equity | $3.84bn | equity | `StockholdersEquity` 0001530950-23-000350 |
| Cash | $93.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001530950-23-000350 |
| Free cash flow | $447.3m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001530950-23-000350; `PaymentsToAcquireProductiveAssets` 0001530950-23-000350 |
| Total debt | $6.04bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001530950-23-000350; `LongTermDebtCurrent` 0001530950-23-000350 |
| Net margin | 4.3% | net income / revenue | `NetIncomeLoss` 0001530950-23-000350; `Revenues` 0001530950-23-000350 |
| Gross margin | 26.9% | gross profit / revenue | `GrossProfit` 0001530950-23-000350; `Revenues` 0001530950-23-000350 |
| Operating margin | 8.6% | operating income / revenue | `OperatingIncomeLoss` 0001530950-23-000350; `Revenues` 0001530950-23-000350 |
| Revenue growth | 19.5% | revenue / prior-year revenue - 1 | `Revenues` 0001530950-23-000350; `Revenues` 0001530950-23-000350 |
| EBITDA | $1.01bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001530950-23-000350; `DepreciationDepletionAndAmortization` 0001530950-23-000350 |
| Debt / EBITDA | 6.00x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001530950-23-000350; `LongTermDebtCurrent` 0001530950-23-000350 |
| Interest coverage | 2.15x | operating income / interest expense | `OperatingIncomeLoss` 0001530950-23-000350; `InterestExpense` 0001530950-23-000350 |
| Operating cash flow / debt | 12.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001530950-23-000350; `LongTermDebtNoncurrent` 0001530950-23-000350 |
| Long-term debt / equity | 1.57x | total debt / equity | `LongTermDebtNoncurrent` 0001530950-23-000350; `LongTermDebtCurrent` 0001530950-23-000350 |
| Inventory days | 56 days | inventory / cost of revenue x 365 | `InventoryNet` 0001530950-23-000350; `CostOfRevenue` 0001530950-23-000350 |
| Shares outstanding (cover page) | 60.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001530950-23-000350 |

Not reported as a number, with the reason:

- Dividend payout: UNAVAILABLE: no dividends or net income
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2023-09-30

## Five fiscal years

| Item | 2019-09-30 | 2020-09-30 | 2021-09-30 | 2022-09-30 | 2023-09-30 |
|---|---|---|---|---|---|
| Revenue | $5.68bn | $4.71bn | $4.98bn | $5.85bn | $6.99bn |
| Net income | $124.7m | $800,000 | $166.7m | $756.6m | $301.3m |
| Operating cash flow | $688.0m | $625.6m | $588.2m | $382.6m | $750.3m |
| Capex | $273.9m | $232.5m | $190.9m | $255.3m | $303.0m |
| Long-term debt | $7.07bn | $6.96bn | $6.44bn | $5.96bn | $6.04bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.3% a year from fiscal 2019 to 2023 ($5.68bn to $6.99bn).
- Free cash flow was $447.3m against net income of $301.3m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-03-28-S3 | 2024-03-28 | NO TRADE | FB63.1 case | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
