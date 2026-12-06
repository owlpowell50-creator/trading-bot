---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1564708
ticker: NWSA
sic: "2711"
research_profile: COMMUNICATION
as_of: 2021-12-31
fiscal_year: 2021-06-30
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001564708.json
---

# News Corp (NWSA)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NEWS CORP; CIK 1564708; SIC 2711
- ticker used here: NWSA
- research profile: **COMMUNICATION** (SIC 2711 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2021-06-30 (10-K filed 2021-08-10)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $9.36bn | revenue | `Revenues` 0001564708-21-000029 |
| Net income | $330.0m | net_income | `NetIncomeLoss` 0001564708-21-000029 |
| Operating cash flow | $1.24bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564708-21-000029 |
| Capital expenditure | $390.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564708-21-000029 |
| Total assets | $16.77bn | assets | `Assets` 0001564708-21-000029 |
| Equity | $8.21bn | equity | `StockholdersEquity` 0001564708-21-000029 |
| Cash | $2.24bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564708-21-000029 |
| Free cash flow | $847.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564708-21-000029; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564708-21-000029 |
| Total debt | $2.31bn | LongTermDebt | `LongTermDebt` 0001564708-21-000029 |
| Net margin | 3.5% | net income / revenue | `NetIncomeLoss` 0001564708-21-000029; `Revenues` 0001564708-21-000029 |
| Revenue growth | 3.9% | revenue / prior-year revenue - 1 | `Revenues` 0001564708-21-000029; `Revenues` 0001564708-21-000029 |
| EBITDA | $1.19bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestPaidNet` 0001564708-21-000029; `DepreciationAndAmortization` 0001564708-21-000029 |
| Debt / EBITDA | 1.95x | total debt / EBITDA | `LongTermDebt` 0001564708-21-000029; `InterestPaidNet` 0001564708-21-000029 |
| Interest coverage | 9.18x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestPaidNet` 0001564708-21-000029; `InterestPaidNet` 0001564708-21-000029 |
| Operating cash flow / debt | 53.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001564708-21-000029; `LongTermDebt` 0001564708-21-000029 |
| Long-term debt / equity | 0.28x | total debt / equity | `LongTermDebt` 0001564708-21-000029; `StockholdersEquity` 0001564708-21-000029 |
| Capex / depreciation | 0.57x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564708-21-000029; `DepreciationAndAmortization` 0001564708-21-000029 |
| Capex / operating cash flow | 31.5% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564708-21-000029; `NetCashProvidedByUsedInOperatingActivities` 0001564708-21-000029 |
| Capex / revenue | 4.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564708-21-000029; `Revenues` 0001564708-21-000029 |
| Dividend payout | 49.4% | dividends paid / net income | `PaymentsOfDividends` 0001564708-21-000029; `NetIncomeLoss` 0001564708-21-000029 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2017-06-30 | 2018-06-30 | 2019-06-30 | 2020-06-30 | 2021-06-30 |
|---|---|---|---|---|---|
| Revenue | $8.14bn | $9.02bn | $10.07bn | $9.01bn | $9.36bn |
| Net income | -$738.0m | -$1.51bn | $155.0m | -$1.27bn | $330.0m |
| Operating cash flow | $494.0m | $757.0m | $928.0m | $780.0m | $1.24bn |
| Capex | $256.0m | $364.0m | $572.0m | $438.0m | $390.0m |
| Long-term debt | $276.0m | $1.49bn | $1.00bn | $1.18bn | $2.29bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.6% a year from fiscal 2017 to 2021 ($8.14bn to $9.36bn).
- Free cash flow was $847.0m against net income of $330.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of NWSA cannot be identified
- **SHARE_CLASSES**: PARTIAL: 2 listed and 0 unlisted classes; market cap of the listed classes priced on the decision day (some listed classes have no price here: PARTIAL)
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLC | 2019-06-28 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |
| FB64-B-2021-12-31-XLC | 2021-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
