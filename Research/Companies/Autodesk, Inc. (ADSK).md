---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 769397
ticker: ADSK
sic: "7372"
research_profile: SOFTWARE_INTERNET
as_of: 2021-12-31
fiscal_year: 2021-01-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000769397.json
---

# Autodesk, Inc. (ADSK)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Autodesk, Inc.; CIK 769397; SIC 7372
- ticker used here: ADSK
- research profile: **SOFTWARE_INTERNET** (SIC 7372 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2021-01-31 (10-K filed 2021-03-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.79bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| Net income | $1.21bn | net_income | `NetIncomeLoss` 0000769397-21-000014 |
| Operating cash flow | $1.44bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000769397-21-000014 |
| Capital expenditure | $91.1m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000769397-21-000014 |
| Total assets | $7.28bn | assets | `Assets` 0000769397-21-000014 |
| Equity | $965.5m | equity | `StockholdersEquity` 0000769397-21-000014 |
| Cash | $1.77bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000769397-21-000014 |
| Free cash flow | $1.35bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000769397-21-000014; `PaymentsToAcquirePropertyPlantAndEquipment` 0000769397-21-000014 |
| Total debt | $1.65bn | LongTermDebt | `LongTermDebt` 0000769397-21-000014 |
| Net margin | 31.9% | net income / revenue | `NetIncomeLoss` 0000769397-21-000014; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| Gross margin | 91.1% | gross profit / revenue | `GrossProfit` 0000769397-21-000014; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| Operating margin | 16.6% | operating income / revenue | `OperatingIncomeLoss` 0000769397-21-000014; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| Revenue growth | 15.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| EBITDA | $752.9m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000769397-21-000014; `DepreciationAndAmortization` 0000769397-21-000014 |
| Debt / EBITDA | 2.19x | total debt / EBITDA | `LongTermDebt` 0000769397-21-000014; `OperatingIncomeLoss` 0000769397-21-000014 |
| Interest coverage | 10.03x | operating income / interest expense | `OperatingIncomeLoss` 0000769397-21-000014; `InterestPaidNet` 0000769397-21-000014 |
| Operating cash flow / debt | 87.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000769397-21-000014; `LongTermDebt` 0000769397-21-000014 |
| Long-term debt / equity | 1.71x | total debt / equity | `LongTermDebt` 0000769397-21-000014; `StockholdersEquity` 0000769397-21-000014 |
| R&D expense | $932.5m | rnd | `ResearchAndDevelopmentExpense` 0000769397-21-000014 |
| R&D / revenue | 24.6% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000769397-21-000014; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000769397-21-000014 |
| Shares outstanding (cover page) | 219.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000769397-21-000014 |

## Five fiscal years

| Item | 2017-01-31 | 2018-01-31 | 2019-01-31 | 2020-01-31 | 2021-01-31 |
|---|---|---|---|---|---|
| Revenue | $2.03bn | $2.06bn | $2.57bn | $3.27bn | $3.79bn |
| Net income | -$582.1m | -$566.9m | -$80.8m | $214.5m | $1.21bn |
| Operating cash flow | $169.7m | $900,000 | $377.1m | $1.42bn | $1.44bn |
| Capex | $76.0m | $50.7m | $67.0m | $53.2m | $91.1m |
| Long-term debt | $1.09bn | $1.59bn | $2.09bn | $2.10bn | $1.65bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +16.9% a year from fiscal 2017 to 2021 ($2.03bn to $3.79bn).
- Free cash flow was $1.35bn against net income of $1.21bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLK | 2021-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
