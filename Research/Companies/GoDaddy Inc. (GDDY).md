---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1609711
ticker: GDDY
sic: "7373"
research_profile: SOFTWARE_INTERNET
as_of: 2018-12-31
fiscal_year: 2017-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001609711.json
---

# GoDaddy Inc. (GDDY)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: GoDaddy Inc.; CIK 1609711; SIC 7373
- ticker used here: GDDY
- research profile: **SOFTWARE_INTERNET** (SIC 7373 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2017-12-31 (10-K filed 2018-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.23bn | revenue | `SalesRevenueServicesNet` 0001609711-18-000035 |
| Net income | $136.4m | net_income | `NetIncomeLoss` 0001609711-18-000035 |
| Operating cash flow | $475.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001609711-18-000035 |
| Capital expenditure | $83.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001609711-18-000035 |
| Total assets | $5.74bn | assets | `Assets` 0001609711-18-000035 |
| Equity | $486.5m | equity | `StockholdersEquity` 0001609711-18-000035 |
| Cash | $582.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001609711-18-000035 |
| Free cash flow | $392.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001609711-18-000035; `PaymentsToAcquirePropertyPlantAndEquipment` 0001609711-18-000035 |
| Total debt | $2.43bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001609711-18-000035; `LongTermDebtCurrent` 0001609711-18-000035 |
| Net margin | 6.1% | net income / revenue | `NetIncomeLoss` 0001609711-18-000035; `SalesRevenueServicesNet` 0001609711-18-000035 |
| Operating margin | 3.0% | operating income / revenue | `OperatingIncomeLoss` 0001609711-18-000035; `SalesRevenueServicesNet` 0001609711-18-000035 |
| Revenue growth | 20.8% | revenue / prior-year revenue - 1 | `SalesRevenueServicesNet` 0001609711-18-000035; `SalesRevenueServicesNet` 0001609711-18-000035 |
| EBITDA | $272.7m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001609711-18-000035; `DepreciationDepletionAndAmortization` 0001609711-18-000035 |
| Debt / EBITDA | 8.90x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001609711-18-000035; `LongTermDebtCurrent` 0001609711-18-000035 |
| Interest coverage | 0.81x | operating income / interest expense | `OperatingIncomeLoss` 0001609711-18-000035; `InterestExpense` 0001609711-18-000035 |
| Operating cash flow / debt | 19.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001609711-18-000035; `LongTermDebtNoncurrent` 0001609711-18-000035 |
| Long-term debt / equity | 4.99x | total debt / equity | `LongTermDebtNoncurrent` 0001609711-18-000035; `LongTermDebtCurrent` 0001609711-18-000035 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2017-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| Revenue | $1.13bn | $1.39bn | $1.61bn | $1.85bn | $2.23bn |
| Net income | -$199.9m | -$143.3m | -$75.6m | -$16.5m | $136.4m |
| Operating cash flow | $153.3m | $180.6m | $259.2m | $386.5m | $475.6m |
| Capex | $9.4m | $16.0m | $55.8m | $61.5m | $83.2m |
| Long-term debt | n/a | $1.41bn | $1.04bn | $1.04bn | $2.41bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +18.5% a year from fiscal 2013 to 2017 ($1.13bn to $2.23bn).
- Free cash flow was $392.4m against net income of $136.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of GDDY cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLK | 2018-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
