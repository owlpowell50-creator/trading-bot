---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 723125
ticker: MU
sic: "3674"
research_profile: SEMICONDUCTOR
as_of: 2026-12-06
fiscal_year: 2026-09-03
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0000723125.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000723125.json
---

# Micron Technology Inc (MU)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000723125.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: MICRON TECHNOLOGY INC; CIK 723125; SIC 3674 (Semiconductors & Related Devices); fiscal year ends 09-02
- ticker used here: MU; tickers on file now: MU
- research profile: **SEMICONDUCTOR** (SIC 3674 -> SEMICONDUCTOR)
- methods: [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]

## Fiscal year ending 2026-09-03 (10-K filed 2026-10-09)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $133.19bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Net income | $84.97bn | net_income | `NetIncomeLoss` 0000723125-26-000023 |
| Operating cash flow | $89.67bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000723125-26-000023 |
| Capital expenditure | $30.71bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000723125-26-000023 |
| Total assets | $195.89bn | assets | `Assets` 0000723125-26-000023 |
| Equity | $138.38bn | equity | `StockholdersEquity` 0000723125-26-000023 |
| Cash | $38.36bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000723125-26-000023 |
| Free cash flow | $58.96bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000723125-26-000023; `PaymentsToAcquirePropertyPlantAndEquipment` 0000723125-26-000023 |
| Total debt | $5.18bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0000723125-26-000023 |
| Net margin | 63.8% | net income / revenue | `NetIncomeLoss` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Gross margin | 80.7% | gross profit / revenue | `GrossProfit` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Operating margin | 74.6% | operating income / revenue | `OperatingIncomeLoss` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Revenue growth | 256.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| EBITDA | $108.84bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000723125-26-000023; `DepreciationDepletionAndAmortization` 0000723125-26-000023 |
| Debt / EBITDA | 0.05x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0000723125-26-000023; `OperatingIncomeLoss` 0000723125-26-000023 |
| Interest coverage | 937.17x | operating income / interest expense | `OperatingIncomeLoss` 0000723125-26-000023; `InterestExpenseNonoperating` 0000723125-26-000023 |
| Operating cash flow / debt | 1731.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000723125-26-000023; `DebtAndCapitalLeaseObligations` 0000723125-26-000023 |
| Long-term debt / equity | 0.04x | total debt / equity | `DebtAndCapitalLeaseObligations` 0000723125-26-000023; `StockholdersEquity` 0000723125-26-000023 |
| Capex / depreciation | 3.23x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000723125-26-000023; `DepreciationDepletionAndAmortization` 0000723125-26-000023 |
| Capex / operating cash flow | 34.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000723125-26-000023; `NetCashProvidedByUsedInOperatingActivities` 0000723125-26-000023 |
| Capex / revenue | 23.1% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| R&D expense | $5.65bn | rnd | `ResearchAndDevelopmentExpense` 0000723125-26-000023 |
| R&D / revenue | 4.2% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Inventory days | 147 days | inventory / cost of revenue x 365 | `InventoryNet` 0000723125-26-000023; `CostOfGoodsAndServicesSold` 0000723125-26-000023 |
| Receivable days | 87 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000723125-26-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000723125-26-000023 |
| Remaining performance obligations (backlog) | $134.00bn | backlog | `RevenueRemainingPerformanceObligation` 0000723125-26-000023 |
| Shares outstanding (cover page) | 1,131.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000723125-26-000023 |

## Five fiscal years

| Item | 2022-09-01 | 2023-08-31 | 2024-08-29 | 2025-08-28 | 2026-09-03 |
|---|---|---|---|---|---|
| Revenue | $30.76bn | $15.54bn | $25.11bn | $37.38bn | $133.19bn |
| Net income | $8.69bn | -$5.83bn | $778.0m | $8.54bn | $84.97bn |
| Operating cash flow | $15.18bn | $1.56bn | $8.51bn | $17.52bn | $89.67bn |
| Capex | $12.07bn | $7.68bn | $8.39bn | $15.86bn | $30.71bn |
| Long-term debt | $6.02bn | $12.05bn | $11.34bn | $11.53bn | $2.79bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +44.3% a year from fiscal 2022 to 2026 ($30.76bn to $133.19bn).
- Free cash flow was $58.96bn against net income of $84.97bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 0.05x is below the median of the 4 semiconductor companies in this set (0.41x).
- Interest coverage of 937.17x is above the median of the 3 semiconductor companies in this set (503.42x).
- Gross margin of 80.7% is above the median of the 4 semiconductor companies in this set (60.3%).
- R&D / revenue of 4.2% is below the median of the 4 semiconductor companies in this set (16.0%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]] · [[Financial data defect registry]]
