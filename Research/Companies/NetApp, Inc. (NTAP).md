---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1002047
ticker: NTAP
sic: "3572"
research_profile: SOFTWARE_INTERNET
as_of: 2024-09-30
fiscal_year: 2024-04-26
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb631/cases/FB631-2024-09-30-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001002047.json
---

# NetApp, Inc. (NTAP)

> [!info] Built only from SEC filings filed on or before 2024-09-30 (source: `data/fb631/cases/FB631-2024-09-30-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NetApp, Inc.; CIK 1002047; SIC 3572
- ticker used here: NTAP
- research profile: **SOFTWARE_INTERNET** (SIC 3572 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2024-04-26 (10-K filed 2024-06-10)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.27bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| Net income | $986.0m | net_income | `NetIncomeLoss` 0000950170-24-071327 |
| Operating cash flow | $1.69bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-24-071327 |
| Capital expenditure | $155.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-24-071327 |
| Total assets | $9.89bn | assets | `Assets` 0000950170-24-071327 |
| Equity | $1.15bn | equity | `StockholdersEquity` 0000950170-24-071327 |
| Cash | $1.90bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-24-071327 |
| Free cash flow | $1.53bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-24-071327; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-24-071327 |
| Total debt | $2.39bn | LongTermDebt | `LongTermDebt` 0000950170-24-071327 |
| Net margin | 15.7% | net income / revenue | `NetIncomeLoss` 0000950170-24-071327; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| Gross margin | 70.7% | gross profit / revenue | `GrossProfit` 0000950170-24-071327; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| Operating margin | 19.4% | operating income / revenue | `OperatingIncomeLoss` 0000950170-24-071327; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| Revenue growth | -1.5% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| EBITDA | $1.41bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-24-071327; `DepreciationDepletionAndAmortization` 0000950170-24-071327 |
| Debt / EBITDA | 1.69x | total debt / EBITDA | `LongTermDebt` 0000950170-24-071327; `OperatingIncomeLoss` 0000950170-24-071327 |
| Interest coverage | 18.97x | operating income / interest expense | `OperatingIncomeLoss` 0000950170-24-071327; `InterestExpense` 0000950170-24-071327 |
| Operating cash flow / debt | 70.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-24-071327; `LongTermDebt` 0000950170-24-071327 |
| Long-term debt / equity | 2.09x | total debt / equity | `LongTermDebt` 0000950170-24-071327; `StockholdersEquity` 0000950170-24-071327 |
| R&D expense | $1.03bn | rnd | `ResearchAndDevelopmentExpense` 0000950170-24-071327 |
| R&D / revenue | 16.4% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000950170-24-071327; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-24-071327 |
| Shares outstanding (cover page) | 205.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-24-071327 |

## Five fiscal years

| Item | 2020-04-24 | 2021-04-30 | 2022-04-29 | 2023-04-28 | 2024-04-26 |
|---|---|---|---|---|---|
| Revenue | $5.41bn | $5.74bn | $6.32bn | $6.36bn | $6.27bn |
| Net income | $819.0m | $730.0m | $937.0m | $1.27bn | $986.0m |
| Operating cash flow | $1.06bn | $1.33bn | $1.21bn | $1.11bn | $1.69bn |
| Capex | $124.0m | $162.0m | $226.0m | $239.0m | $155.0m |
| Long-term debt | $1.15bn | $2.63bn | $2.39bn | $2.39bn | $1.99bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.7% a year from fiscal 2020 to 2024 ($5.41bn to $6.27bn).
- Free cash flow was $1.53bn against net income of $986.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-09-30-S2 | 2024-09-30 | NO TRADE | FB63.1 case | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
