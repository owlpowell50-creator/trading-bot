---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1652044
ticker: GOOGL
sic: "7370"
research_profile: SOFTWARE_INTERNET
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0001652044.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001652044.json
---

# Alphabet Inc. (GOOGL)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001652044.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Alphabet Inc.; CIK 1652044; SIC 7370 (Services-Computer Programming, Data Processing, Etc.); fiscal year ends 12-31
- ticker used here: GOOGL; tickers on file now: GOOGL, GOOG, GOOGM, GOOGN
- research profile: **SOFTWARE_INTERNET** (SIC 7370 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-05)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $402.84bn | revenue | `Revenues` 0001652044-26-000018 |
| Net income | $132.17bn | net_income | `NetIncomeLoss` 0001652044-26-000018 |
| Operating cash flow | $164.71bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001652044-26-000018 |
| Capital expenditure | $91.45bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001652044-26-000018 |
| Total assets | $595.28bn | assets | `Assets` 0001652044-26-000018 |
| Equity | $415.26bn | equity | `StockholdersEquity` 0001652044-26-000018 |
| Cash | $30.71bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001652044-26-000018 |
| Free cash flow | $73.27bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001652044-26-000018; `PaymentsToAcquirePropertyPlantAndEquipment` 0001652044-26-000018 |
| Total debt | $49.09bn | LongTermDebt | `LongTermDebt` 0001652044-26-000018 |
| Net margin | 32.8% | net income / revenue | `NetIncomeLoss` 0001652044-26-000018; `Revenues` 0001652044-26-000018 |
| Gross margin | 59.7% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001652044-26-000018; `CostOfRevenue` 0001652044-26-000018 |
| Operating margin | 32.0% | operating income / revenue | `OperatingIncomeLoss` 0001652044-26-000018; `Revenues` 0001652044-26-000018 |
| Revenue growth | 15.1% | revenue / prior-year revenue - 1 | `Revenues` 0001652044-26-000018; `Revenues` 0001652044-26-000018 |
| EBITDA | $150.18bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001652044-26-000018; `Depreciation` 0001652044-26-000018 |
| Debt / EBITDA | 0.33x | total debt / EBITDA | `LongTermDebt` 0001652044-26-000018; `OperatingIncomeLoss` 0001652044-26-000018 |
| Interest coverage | 175.32x | operating income / interest expense | `OperatingIncomeLoss` 0001652044-26-000018; `InterestExpenseNonoperating` 0001652044-26-000018 |
| Operating cash flow / debt | 335.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001652044-26-000018; `LongTermDebt` 0001652044-26-000018 |
| Long-term debt / equity | 0.12x | total debt / equity | `LongTermDebt` 0001652044-26-000018; `StockholdersEquity` 0001652044-26-000018 |
| R&D expense | $61.09bn | rnd | `ResearchAndDevelopmentExpense` 0001652044-26-000018 |
| R&D / revenue | 15.2% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001652044-26-000018; `Revenues` 0001652044-26-000018 |

Not reported as a number, with the reason:

- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $257.64bn | $282.84bn | $307.39bn | $350.02bn | $402.84bn |
| Net income | $76.03bn | $59.97bn | $73.80bn | $100.12bn | $132.17bn |
| Operating cash flow | $91.65bn | $91.50bn | $101.75bn | $125.30bn | $164.71bn |
| Capex | $24.64bn | $31.48bn | $32.25bn | $52.53bn | $91.45bn |
| Long-term debt | $15.44bn | $15.31bn | $11.87bn | $10.88bn | $46.55bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +11.8% a year from fiscal 2021 to 2025 ($257.64bn to $402.84bn).
- Free cash flow was $73.27bn against net income of $132.17bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[Financial data defect registry]]
