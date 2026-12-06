---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1326801
ticker: META
sic: "7370"
research_profile: SOFTWARE_INTERNET
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb68/sec/CIK0001326801.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001326801.json
---

# Meta Platforms, Inc. (META)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001326801.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Meta Platforms, Inc.; CIK 1326801; SIC 7370 (Services-Computer Programming, Data Processing, Etc.); fiscal year ends 12-31
- ticker used here: META; tickers on file now: META, METAM
- names on file over time: Facebook Inc (2005-05-06 to 2021-10-27). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **SOFTWARE_INTERNET** (SIC 7370 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-01-29)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $200.97bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942 |
| Net income | $60.46bn | net_income | `NetIncomeLoss` 0001628280-26-003942 |
| Operating cash flow | $115.80bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-003942 |
| Capital expenditure | $69.69bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-26-003942 |
| Total assets | $366.02bn | assets | `Assets` 0001628280-26-003942 |
| Equity | $217.24bn | equity | `StockholdersEquity` 0001628280-26-003942 |
| Cash | $35.87bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-26-003942 |
| Free cash flow | $46.11bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-003942; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-26-003942 |
| Total debt | $58.74bn | LongTermDebt | `LongTermDebt` 0001628280-26-003942 |
| Net margin | 30.1% | net income / revenue | `NetIncomeLoss` 0001628280-26-003942; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942 |
| Gross margin | 82.0% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942; `CostOfRevenue` 0001628280-26-003942 |
| Operating margin | 41.4% | operating income / revenue | `OperatingIncomeLoss` 0001628280-26-003942; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942 |
| Revenue growth | 22.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942 |
| EBITDA | $101.89bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-26-003942; `DepreciationDepletionAndAmortization` 0001628280-26-003942 |
| Debt / EBITDA | 0.58x | total debt / EBITDA | `LongTermDebt` 0001628280-26-003942; `OperatingIncomeLoss` 0001628280-26-003942 |
| Interest coverage | 71.48x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-26-003942; `InterestExpenseNonoperating` 0001628280-26-003942 |
| Operating cash flow / debt | 197.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-003942; `LongTermDebt` 0001628280-26-003942 |
| Long-term debt / equity | 0.27x | total debt / equity | `LongTermDebt` 0001628280-26-003942; `StockholdersEquity` 0001628280-26-003942 |
| R&D expense | $57.37bn | rnd | `ResearchAndDevelopmentExpense` 0001628280-26-003942 |
| R&D / revenue | 28.5% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001628280-26-003942; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-003942 |

Not reported as a number, with the reason:

- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $117.93bn | $116.61bn | $134.90bn | $164.50bn | $200.97bn |
| Net income | $39.37bn | $23.20bn | $39.10bn | $62.36bn | $60.46bn |
| Operating cash flow | $57.68bn | $50.48bn | $71.11bn | $91.33bn | $115.80bn |
| Capex | $18.69bn | $31.19bn | $27.05bn | $37.26bn | $69.69bn |
| Long-term debt | $0 | $9.92bn | $18.39bn | $28.83bn | $58.74bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +14.3% a year from fiscal 2021 to 2025 ($117.93bn to $200.97bn).
- Free cash flow was $46.11bn against net income of $60.46bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[Financial data defect registry]]
