---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1045810
ticker: NVDA
sic: "3674"
research_profile: SEMICONDUCTOR
as_of: 2026-12-06
fiscal_year: 2026-01-25
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0001045810.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001045810.json
---

# Nvidia Corp (NVDA)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001045810.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NVIDIA CORP; CIK 1045810; SIC 3674 (Semiconductors & Related Devices); fiscal year ends 01-31
- ticker used here: NVDA; tickers on file now: NVDA
- names on file over time: NVIDIA CORP/CA (1998-05-07 to 2002-06-04). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **SEMICONDUCTOR** (SIC 3674 -> SEMICONDUCTOR)
- methods: [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]

## Fiscal year ending 2026-01-25 (10-K filed 2026-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $215.94bn | revenue | `Revenues` 0001045810-26-000021 |
| Net income | $120.07bn | net_income | `NetIncomeLoss` 0001045810-26-000021 |
| Operating cash flow | $102.72bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001045810-26-000021 |
| Capital expenditure | $6.04bn | capex | `PaymentsToAcquireProductiveAssets` 0001045810-26-000021 |
| Total assets | $206.80bn | assets | `Assets` 0001045810-26-000021 |
| Equity | $157.29bn | equity | `StockholdersEquity` 0001045810-26-000021 |
| Cash | $10.61bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001045810-26-000021 |
| Free cash flow | $96.68bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001045810-26-000021; `PaymentsToAcquireProductiveAssets` 0001045810-26-000021 |
| Total debt | $8.47bn | LongTermDebt | `LongTermDebt` 0001045810-26-000021 |
| Net margin | 55.6% | net income / revenue | `NetIncomeLoss` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| Gross margin | 71.1% | gross profit / revenue | `GrossProfit` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| Operating margin | 60.4% | operating income / revenue | `OperatingIncomeLoss` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| Revenue growth | 65.5% | revenue / prior-year revenue - 1 | `Revenues` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| EBITDA | $133.23bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001045810-26-000021; `DepreciationDepletionAndAmortization` 0001045810-26-000021 |
| Debt / EBITDA | 0.06x | total debt / EBITDA | `LongTermDebt` 0001045810-26-000021; `OperatingIncomeLoss` 0001045810-26-000021 |
| Interest coverage | 503.42x | operating income / interest expense | `OperatingIncomeLoss` 0001045810-26-000021; `InterestExpenseNonoperating` 0001045810-26-000021 |
| Operating cash flow / debt | 1213.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001045810-26-000021; `LongTermDebt` 0001045810-26-000021 |
| Long-term debt / equity | 0.05x | total debt / equity | `LongTermDebt` 0001045810-26-000021; `StockholdersEquity` 0001045810-26-000021 |
| Capex / depreciation | 2.13x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001045810-26-000021; `DepreciationDepletionAndAmortization` 0001045810-26-000021 |
| Capex / operating cash flow | 5.9% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001045810-26-000021; `NetCashProvidedByUsedInOperatingActivities` 0001045810-26-000021 |
| Capex / revenue | 2.8% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| R&D expense | $18.50bn | rnd | `ResearchAndDevelopmentExpense` 0001045810-26-000021 |
| R&D / revenue | 8.6% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| Inventory days | 125 days | inventory / cost of revenue x 365 | `InventoryNet` 0001045810-26-000021; `CostOfRevenue` 0001045810-26-000021 |
| Receivable days | 65 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001045810-26-000021; `Revenues` 0001045810-26-000021 |
| Remaining performance obligations (backlog) | $2.30bn | backlog | `RevenueRemainingPerformanceObligation` 0001045810-26-000021 |
| Shares outstanding (cover page) | 24,300.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001045810-26-000021 |

## Five fiscal years

| Item | 2022-01-30 | 2023-01-29 | 2024-01-28 | 2025-01-26 | 2026-01-25 |
|---|---|---|---|---|---|
| Revenue | $26.91bn | $26.97bn | $60.92bn | $130.50bn | $215.94bn |
| Net income | $9.75bn | $4.37bn | $29.76bn | $72.88bn | $120.07bn |
| Operating cash flow | $9.11bn | $5.64bn | $28.09bn | $64.09bn | $102.72bn |
| Capex | $976.0m | $1.83bn | $1.07bn | $3.24bn | $6.04bn |
| Long-term debt | $10.95bn | $9.70bn | $8.46bn | $8.46bn | $7.47bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +68.3% a year from fiscal 2022 to 2026 ($26.91bn to $215.94bn).
- Free cash flow was $96.68bn against net income of $120.07bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 0.06x is below the median of the 4 semiconductor companies in this set (0.41x).
- Interest coverage of 503.42x is at the median of the 3 semiconductor companies in this set (503.42x).
- Gross margin of 71.1% is above the median of the 4 semiconductor companies in this set (60.3%).
- R&D / revenue of 8.6% is below the median of the 4 semiconductor companies in this set (16.0%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]] · [[Financial data defect registry]]
