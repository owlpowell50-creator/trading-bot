---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 818479
ticker: XRAY
sic: "3843"
research_profile: HEALTH_CARE
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000818479.json
---

# DENTSPLY SIRONA Inc. (XRAY)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DENTSPLY SIRONA Inc.; CIK 818479; SIC 3843
- ticker used here: XRAY
- research profile: **HEALTH_CARE** (SIC 3843 -> HEALTH_CARE)

## Fiscal year ending 2020-12-31 (10-K filed 2021-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.34bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| Net income | -$83.0m | net_income | `NetIncomeLoss` 0000818479-21-000007 |
| Operating cash flow | $635.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000818479-21-000007 |
| Capital expenditure | $87.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000818479-21-000007 |
| Total assets | $9.34bn | assets | `Assets` 0000818479-21-000007 |
| Equity | $4.97bn | equity | `StockholdersEquity` 0000818479-21-000007 |
| Cash | $438.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000818479-21-000007 |
| Free cash flow | $548.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000818479-21-000007; `PaymentsToAcquirePropertyPlantAndEquipment` 0000818479-21-000007 |
| Total debt | $2.28bn | LongTermDebt | `LongTermDebt` 0000818479-21-000007 |
| Net margin | -2.5% | net income / revenue | `NetIncomeLoss` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| Gross margin | 49.6% | gross profit / revenue | `GrossProfit` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| Operating margin | -0.4% | operating income / revenue | `OperatingIncomeLoss` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| Revenue growth | -17.1% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| EBITDA | $322.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000818479-21-000007; `DepreciationDepletionAndAmortization` 0000818479-21-000007 |
| Debt / EBITDA | 7.09x | total debt / EBITDA | `LongTermDebt` 0000818479-21-000007; `OperatingIncomeLoss` 0000818479-21-000007 |
| Operating cash flow / debt | 27.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000818479-21-000007; `LongTermDebt` 0000818479-21-000007 |
| Long-term debt / equity | 0.46x | total debt / equity | `LongTermDebt` 0000818479-21-000007; `StockholdersEquity` 0000818479-21-000007 |
| Capex / depreciation | 0.26x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000818479-21-000007; `DepreciationDepletionAndAmortization` 0000818479-21-000007 |
| Capex / operating cash flow | 13.7% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000818479-21-000007; `NetCashProvidedByUsedInOperatingActivities` 0000818479-21-000007 |
| Capex / revenue | 2.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| R&D expense | $115.0m | rnd | `ResearchAndDevelopmentExpense` 0000818479-21-000007 |
| R&D / revenue | 3.4% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000818479-21-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000818479-21-000007 |
| Shares outstanding (cover page) | 219.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000818479-21-000007 |

Not reported as a number, with the reason:

- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $3.75bn | $3.99bn | $3.99bn | $4.03bn | $3.34bn |
| Net income | $429.9m | -$1.55bn | -$1.01bn | $263.0m | -$83.0m |
| Operating cash flow | $563.4m | $601.9m | $500.0m | $633.0m | $635.0m |
| Capex | $125.0m | $144.3m | $183.0m | $123.0m | $87.0m |
| Long-term debt | $1.51bn | $1.61bn | $1.56bn | $1.43bn | $1.98bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -2.8% a year from fiscal 2016 to 2020 ($3.75bn to $3.34bn).
- Free cash flow was $548.0m against net income of -$83.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLV | 2021-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
