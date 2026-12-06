---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 2488
ticker: AMD
sic: "3674"
research_profile: SEMICONDUCTOR
as_of: 2026-12-06
fiscal_year: 2025-12-27
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0000002488.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000002488.json
---

# Advanced Micro Devices Inc (AMD)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000002488.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ADVANCED MICRO DEVICES INC; CIK 2488; SIC 3674 (Semiconductors & Related Devices); fiscal year ends 12-26
- ticker used here: AMD; tickers on file now: AMD
- research profile: **SEMICONDUCTOR** (SIC 3674 -> SEMICONDUCTOR)
- methods: [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]

## Fiscal year ending 2025-12-27 (10-K filed 2026-02-04)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $34.64bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Net income | $4.33bn | net_income | `NetIncomeLoss` 0000002488-26-000018 |
| Operating cash flow | $7.71bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000002488-26-000018 |
| Capital expenditure | $974.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000002488-26-000018 |
| Total assets | $76.93bn | assets | `Assets` 0000002488-26-000018 |
| Equity | $63.00bn | equity | `StockholdersEquity` 0000002488-26-000018 |
| Cash | $5.54bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000002488-26-000018 |
| Free cash flow | $6.74bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000002488-26-000018; `PaymentsToAcquirePropertyPlantAndEquipment` 0000002488-26-000018 |
| Total debt | $3.22bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000002488-26-000018 |
| Net margin | 12.5% | net income / revenue | `NetIncomeLoss` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Gross margin | 49.5% | gross profit / revenue | `GrossProfit` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Operating margin | 10.7% | operating income / revenue | `OperatingIncomeLoss` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Revenue growth | 34.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| EBITDA | $4.21bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000002488-26-000018; `Depreciation` 0000002488-26-000018 |
| Debt / EBITDA | 0.76x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0000002488-26-000018; `OperatingIncomeLoss` 0000002488-26-000018 |
| Interest coverage | 28.20x | operating income / interest expense | `OperatingIncomeLoss` 0000002488-26-000018; `InterestExpense` 0000002488-26-000018 |
| Operating cash flow / debt | 239.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000002488-26-000018; `DebtLongtermAndShorttermCombinedAmount` 0000002488-26-000018 |
| Long-term debt / equity | 0.05x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0000002488-26-000018; `StockholdersEquity` 0000002488-26-000018 |
| Capex / depreciation | 1.87x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000002488-26-000018; `Depreciation` 0000002488-26-000018 |
| Capex / operating cash flow | 12.6% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000002488-26-000018; `NetCashProvidedByUsedInOperatingActivities` 0000002488-26-000018 |
| Capex / revenue | 2.8% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| R&D expense | $8.09bn | rnd | `ResearchAndDevelopmentExpense` 0000002488-26-000018 |
| R&D / revenue | 23.4% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Inventory days | 165 days | inventory / cost of revenue x 365 | `InventoryNet` 0000002488-26-000018; `CostOfGoodsAndServicesSold` 0000002488-26-000018 |
| Receivable days | 67 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000002488-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000002488-26-000018 |
| Remaining performance obligations (backlog) | $315.0m | backlog | `RevenueRemainingPerformanceObligation` 0000002488-26-000018 |
| Shares outstanding (cover page) | 3,260.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000002488-26-000018 |

## Five fiscal years

| Item | 2021-12-25 | 2022 | 2023-12-30 | 2024-12-28 | 2025-12-27 |
|---|---|---|---|---|---|
| Revenue | $16.43bn | $23.60bn | $22.68bn | $25.79bn | $34.64bn |
| Net income | $3.16bn | $1.32bn | $854.0m | $1.64bn | $4.33bn |
| Operating cash flow | $3.52bn | $3.56bn | $1.67bn | $3.04bn | $7.71bn |
| Capex | $301.0m | $450.0m | $546.0m | $636.0m | $974.0m |
| Long-term debt | $1.0m | $2.47bn | $1.72bn | $1.72bn | $2.35bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +20.5% a year from fiscal 2021 to 2025 ($16.43bn to $34.64bn).
- Free cash flow was $6.74bn against net income of $4.33bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 0.76x is above the median of the 4 semiconductor companies in this set (0.41x).
- Interest coverage of 28.20x is below the median of the 3 semiconductor companies in this set (503.42x).
- Gross margin of 49.5% is below the median of the 4 semiconductor companies in this set (60.3%).
- R&D / revenue of 23.4% is above the median of the 4 semiconductor companies in this set (16.0%).
- The cover page reports 2 share classes; the total of 3,260.8m shares adds them for market value.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]] · [[Financial data defect registry]]
