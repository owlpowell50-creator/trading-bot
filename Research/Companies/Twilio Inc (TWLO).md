---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1447669
ticker: TWLO
sic: "7372"
research_profile: SOFTWARE_INTERNET
as_of: 2025-09-30
fiscal_year: 2024-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb631/cases/FB631-2025-09-30-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001447669.json
---

# Twilio Inc (TWLO)

> [!info] Built only from SEC filings filed on or before 2025-09-30 (source: `data/fb631/cases/FB631-2025-09-30-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TWILIO INC; CIK 1447669; SIC 7372
- ticker used here: TWLO
- research profile: **SOFTWARE_INTERNET** (SIC 7372 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $4.46bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| Net income | -$109.4m | net_income | `NetIncomeLoss` 0001447669-25-000035 |
| Operating cash flow | $716.2m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001447669-25-000035 |
| Total assets | $9.87bn | assets | `Assets` 0001447669-25-000035 |
| Equity | $7.95bn | equity | `StockholdersEquity` 0001447669-25-000035 |
| Cash | $421.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001447669-25-000035 |
| Free cash flow | $716.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001447669-25-000035 |
| Total debt | $990.6m | LongTermDebt | `LongTermDebt` 0001447669-25-000035 |
| Net margin | -2.5% | net income / revenue | `NetIncomeLoss` 0001447669-25-000035; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| Gross margin | 51.1% | gross profit / revenue | `GrossProfit` 0001447669-25-000035; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| Operating margin | -1.2% | operating income / revenue | `OperatingIncomeLoss` 0001447669-25-000035; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| Revenue growth | 7.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| EBITDA | $152.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001447669-25-000035; `DepreciationDepletionAndAmortization` 0001447669-25-000035 |
| Debt / EBITDA | 6.51x | total debt / EBITDA | `LongTermDebt` 0001447669-25-000035; `OperatingIncomeLoss` 0001447669-25-000035 |
| Operating cash flow / debt | 72.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001447669-25-000035; `LongTermDebt` 0001447669-25-000035 |
| Long-term debt / equity | 0.12x | total debt / equity | `LongTermDebt` 0001447669-25-000035; `StockholdersEquity` 0001447669-25-000035 |
| R&D expense | $1.01bn | rnd | `ResearchAndDevelopmentExpense` 0001447669-25-000035 |
| R&D / revenue | 22.6% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001447669-25-000035; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001447669-25-000035 |
| Shares outstanding (cover page) | 152.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001447669-25-000035 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2024-12-31
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | $1.76bn | $2.84bn | $3.83bn | $4.15bn | $4.46bn |
| Net income | -$491.0m | -$949.9m | -$1.26bn | -$1.02bn | -$109.4m |
| Operating cash flow | $32.7m | -$58.2m | -$254.4m | $414.8m | $716.2m |
| Capex | $25.8m | $46.0m | n/a | n/a | n/a |
| Long-term debt | $302.1m | $985.9m | $987.4m | $989.0m | $990.6m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +26.1% a year from fiscal 2020 to 2024 ($1.76bn to $4.46bn).
- Free cash flow was $716.2m against net income of -$109.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-09-30-S1 | 2025-09-30 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
