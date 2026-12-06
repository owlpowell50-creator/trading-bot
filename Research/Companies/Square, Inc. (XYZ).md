---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1512673
ticker: XYZ
sic: "7372"
research_profile: SOFTWARE_INTERNET
as_of: 2017-03-31
fiscal_year: 2016-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001512673.json
---

# Square, Inc. (XYZ)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Square, Inc.; CIK 1512673; SIC 7372
- ticker used here: XYZ
- research profile: **SOFTWARE_INTERNET** (SIC 7372 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.71bn | revenue | `SalesRevenueNet` 0001628280-17-001754 |
| Net income | -$171.6m | net_income | `NetIncomeLoss` 0001628280-17-001754 |
| Operating cash flow | $23.1m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-17-001754 |
| Capital expenditure | $25.4m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-17-001754 |
| Total assets | $1.21bn | assets | `Assets` 0001628280-17-001754 |
| Equity | $576.2m | equity | `StockholdersEquity` 0001628280-17-001754 |
| Cash | $452.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-17-001754 |
| Free cash flow | -$2.3m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-17-001754; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-17-001754 |
| Total debt | $0 | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001628280-17-001754 |
| Net margin | -10.0% | net income / revenue | `NetIncomeLoss` 0001628280-17-001754; `SalesRevenueNet` 0001628280-17-001754 |
| Gross margin | 33.7% | gross profit / revenue | `GrossProfit` 0001628280-17-001754; `SalesRevenueNet` 0001628280-17-001754 |
| Operating margin | -10.0% | operating income / revenue | `OperatingIncomeLoss` 0001628280-17-001754; `SalesRevenueNet` 0001628280-17-001754 |
| Revenue growth | 34.9% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0001628280-17-001754; `SalesRevenueNet` 0001628280-17-001754 |
| EBITDA | -$132.7m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-17-001754; `DepreciationDepletionAndAmortization` 0001628280-17-001754 |
| Long-term debt / equity | 0.00x | total debt / equity | `LongTermDebtNoncurrent` 0001628280-17-001754; `StockholdersEquity` 0001628280-17-001754 |
| R&D expense | $268.5m | rnd | `ResearchAndDevelopmentExpense` 0001628280-17-001754 |
| R&D / revenue | 15.7% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001628280-17-001754; `SalesRevenueNet` 0001628280-17-001754 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2014 | 2015 | 2016 |
|---|---|---|---|
| Revenue | $850.2m | $1.27bn | $1.71bn |
| Net income | -$154.1m | -$179.8m | -$171.6m |
| Operating cash flow | -$112.4m | $21.1m | $23.1m |
| Capex | $28.8m | $37.4m | $25.4m |
| Long-term debt | n/a | $0 | $0 |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +41.8% a year from fiscal 2014 to 2016 ($850.2m to $1.71bn).
- Free cash flow was -$2.3m against net income of -$171.6m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of XYZ cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLK | 2017-03-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
