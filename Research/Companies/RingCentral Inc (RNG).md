---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1384905
ticker: RNG
sic: "7374"
research_profile: SOFTWARE_INTERNET
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001384905.json
---

# RingCentral Inc (RNG)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: RingCentral Inc; CIK 1384905; SIC 7374
- ticker used here: RNG
- research profile: **SOFTWARE_INTERNET** (SIC 7374 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $673.6m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |
| Net income | -$26.2m | net_income | `NetIncomeLoss` 0001564590-19-004630 |
| Operating cash flow | $72.1m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004630 |
| Capital expenditure | $27.1m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004630 |
| Total assets | $894.3m | assets | `Assets` 0001564590-19-004630 |
| Equity | $317.6m | equity | `StockholdersEquity` 0001564590-19-004630 |
| Cash | $566.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-19-004630 |
| Free cash flow | $45.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004630; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004630 |
| Net margin | -3.9% | net income / revenue | `NetIncomeLoss` 0001564590-19-004630; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |
| Gross margin | 76.7% | gross profit / revenue | `GrossProfit` 0001564590-19-004630; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |
| Operating margin | -2.4% | operating income / revenue | `OperatingIncomeLoss` 0001564590-19-004630; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |
| Revenue growth | 33.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |
| EBITDA | $6.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001564590-19-004630; `DepreciationAndAmortization` 0001564590-19-004630 |
| R&D expense | $101.0m | rnd | `ResearchAndDevelopmentExpense` 0001564590-19-004630 |
| R&D / revenue | 15.0% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001564590-19-004630; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004630 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $219.9m | $296.2m | $380.4m | $503.6m | $673.6m |
| Net income | -$48.3m | -$32.1m | -$16.2m | -$4.2m | -$26.2m |
| Operating cash flow | -$11.4m | $5.1m | $29.7m | $41.2m | $72.1m |
| Capex | $17.3m | $14.6m | $14.2m | $19.5m | $27.1m |
| Long-term debt | $7.8m | $14.8m | $312,000 | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +32.3% a year from fiscal 2014 to 2018 ($219.9m to $673.6m).
- Free cash flow was $45.0m against net income of -$26.2m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of RNG cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLK | 2019-06-28 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
