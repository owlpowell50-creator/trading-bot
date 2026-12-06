---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 50863
ticker: INTC
sic: "3674"
research_profile: SEMICONDUCTOR
as_of: 2026-12-06
fiscal_year: 2025-12-27
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0000050863.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000050863.json
---

# Intel Corp (INTC)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000050863.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: INTEL CORP; CIK 50863; SIC 3674 (Semiconductors & Related Devices); fiscal year ends 12-26
- ticker used here: INTC; tickers on file now: INTC
- research profile: **SEMICONDUCTOR** (SIC 3674 -> SEMICONDUCTOR)
- methods: [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]

## Fiscal year ending 2025-12-27 (10-K filed 2026-01-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $52.85bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Net income | -$267.0m | net_income | `NetIncomeLoss` 0000050863-26-000011 |
| Operating cash flow | $9.70bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000050863-26-000011 |
| Capital expenditure | $14.65bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000050863-26-000011 |
| Total assets | $211.43bn | assets | `Assets` 0000050863-26-000011 |
| Equity | $114.28bn | equity | `StockholdersEquity` 0000050863-26-000011 |
| Cash | $14.27bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000050863-26-000011 |
| Free cash flow | -$4.95bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000050863-26-000011; `PaymentsToAcquirePropertyPlantAndEquipment` 0000050863-26-000011 |
| Total debt | $46.59bn | LongTermDebt | `LongTermDebt` 0000050863-26-000011 |
| Net margin | -0.5% | net income / revenue | `NetIncomeLoss` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Gross margin | 34.8% | gross profit / revenue | `GrossProfit` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Operating margin | -4.2% | operating income / revenue | `OperatingIncomeLoss` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Revenue growth | -0.5% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| EBITDA | $8.54bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000050863-26-000011; `Depreciation` 0000050863-26-000011 |
| Debt / EBITDA | 5.45x | total debt / EBITDA | `LongTermDebt` 0000050863-26-000011; `OperatingIncomeLoss` 0000050863-26-000011 |
| Operating cash flow / debt | 20.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000050863-26-000011; `LongTermDebt` 0000050863-26-000011 |
| Long-term debt / equity | 0.41x | total debt / equity | `LongTermDebt` 0000050863-26-000011; `StockholdersEquity` 0000050863-26-000011 |
| Capex / depreciation | 1.36x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000050863-26-000011; `Depreciation` 0000050863-26-000011 |
| Capex / operating cash flow | 151.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000050863-26-000011; `NetCashProvidedByUsedInOperatingActivities` 0000050863-26-000011 |
| Capex / revenue | 27.7% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| R&D expense | $13.77bn | rnd | `ResearchAndDevelopmentExpense` 0000050863-26-000011 |
| R&D / revenue | 26.1% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Inventory days | 123 days | inventory / cost of revenue x 365 | `InventoryNet` 0000050863-26-000011; `CostOfGoodsAndServicesSold` 0000050863-26-000011 |
| Receivable days | 27 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000050863-26-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000050863-26-000011 |
| Shares outstanding (cover page) | 4,995.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000050863-26-000011 |

Not reported as a number, with the reason:

- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2025-12-27

## Five fiscal years

| Item | 2021-12-25 | 2022 | 2023-12-30 | 2024-12-28 | 2025-12-27 |
|---|---|---|---|---|---|
| Revenue | $79.02bn | $63.05bn | $54.23bn | $53.10bn | $52.85bn |
| Net income | $19.87bn | $8.01bn | $1.69bn | -$18.76bn | -$267.0m |
| Operating cash flow | $29.46bn | $15.43bn | $11.47bn | $8.29bn | $9.70bn |
| Capex | $18.73bn | $24.84bn | $25.75bn | $23.94bn | $14.65bn |
| Long-term debt | $33.51bn | $37.68bn | $46.98bn | $46.28bn | $44.09bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -9.6% a year from fiscal 2021 to 2025 ($79.02bn to $52.85bn).
- Free cash flow was -$4.95bn against net income of -$267.0m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 5.45x is above the median of the 4 semiconductor companies in this set (0.41x).
- Gross margin of 34.8% is below the median of the 4 semiconductor companies in this set (60.3%).
- R&D / revenue of 26.1% is above the median of the 4 semiconductor companies in this set (16.0%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]] · [[Financial data defect registry]]
