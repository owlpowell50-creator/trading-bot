---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1544522
ticker: FRSH
sic: "7372"
research_profile: SOFTWARE_INTERNET
as_of: 2025-03-31
fiscal_year: 2024-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb631/cases/FB631-2025-03-31-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001544522.json
---

# Freshworks Inc. (FRSH)

> [!info] Built only from SEC filings filed on or before 2025-03-31 (source: `data/fb631/cases/FB631-2025-03-31-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Freshworks Inc.; CIK 1544522; SIC 7372
- ticker used here: FRSH
- research profile: **SOFTWARE_INTERNET** (SIC 7372 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $720.4m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |
| Net income | -$95.4m | net_income | `NetIncomeLoss` 0001544522-25-000010 |
| Operating cash flow | $160.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001544522-25-000010 |
| Capital expenditure | $9.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001544522-25-000010 |
| Total assets | $1.61bn | assets | `Assets` 0001544522-25-000010 |
| Equity | $1.14bn | equity | `StockholdersEquity` 0001544522-25-000010 |
| Cash | $620.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001544522-25-000010 |
| Free cash flow | $151.5m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001544522-25-000010; `PaymentsToAcquirePropertyPlantAndEquipment` 0001544522-25-000010 |
| Net margin | -13.2% | net income / revenue | `NetIncomeLoss` 0001544522-25-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |
| Gross margin | 84.3% | gross profit / revenue | `GrossProfit` 0001544522-25-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |
| Operating margin | -19.2% | operating income / revenue | `OperatingIncomeLoss` 0001544522-25-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |
| Revenue growth | 20.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |
| EBITDA | -$119.2m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001544522-25-000010; `DepreciationDepletionAndAmortization` 0001544522-25-000010 |
| R&D expense | $164.6m | rnd | `ResearchAndDevelopmentExpense` 0001544522-25-000010 |
| R&D / revenue | 22.8% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001544522-25-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001544522-25-000010 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | $249.7m | $371.0m | $498.0m | $596.4m | $720.4m |
| Net income | -$57.3m | -$192.0m | -$232.1m | -$137.4m | -$95.4m |
| Operating cash flow | $32.5m | $11.5m | -$2.5m | $86.2m | $160.6m |
| Capex | $4.4m | $5.6m | $7.1m | $2.1m | $9.2m |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +30.3% a year from fiscal 2020 to 2024 ($249.7m to $720.4m).
- Free cash flow was $151.5m against net income of -$95.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-03-31-S3 | 2025-03-31 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
