---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1754301
ticker: FOXA
sic: "4833"
research_profile: COMMUNICATION
as_of: 2020-12-31
fiscal_year: 2020-06-30
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001754301.json
---

# Fox Corp (FOXA)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Fox Corp; CIK 1754301; SIC 4833
- ticker used here: FOXA
- research profile: **COMMUNICATION** (SIC 4833 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2020-06-30 (10-K filed 2020-08-10)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $12.30bn | revenue | `Revenues` 0001564590-20-038975 |
| Net income | $1.06bn | net_income | `ProfitLoss` 0001564590-20-038975 |
| Operating cash flow | $2.37bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-038975 |
| Capital expenditure | $359.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-038975 |
| Total assets | $21.75bn | assets | `Assets` 0001564590-20-038975 |
| Equity | $10.09bn | equity | `StockholdersEquity` 0001564590-20-038975 |
| Cash | $4.64bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0001564590-20-038975 |
| Free cash flow | $2.01bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-038975; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-038975 |
| Total debt | $7.95bn | LongTermDebt | `LongTermDebt` 0001564590-20-038975 |
| Net margin | 8.6% | net income / revenue | `ProfitLoss` 0001564590-20-038975; `Revenues` 0001564590-20-038975 |
| Revenue growth | 8.0% | revenue / prior-year revenue - 1 | `Revenues` 0001564590-20-038975; `Revenues` 0001564590-20-038975 |
| EBITDA | $2.09bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0001564590-20-038975; `DepreciationAndAmortization` 0001564590-20-038975 |
| Debt / EBITDA | 3.80x | total debt / EBITDA | `LongTermDebt` 0001564590-20-038975; `InterestExpense` 0001564590-20-038975 |
| Interest coverage | 4.97x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0001564590-20-038975; `InterestExpense` 0001564590-20-038975 |
| Operating cash flow / debt | 29.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-038975; `LongTermDebt` 0001564590-20-038975 |
| Long-term debt / equity | 0.79x | total debt / equity | `LongTermDebt` 0001564590-20-038975; `StockholdersEquity` 0001564590-20-038975 |
| Capex / depreciation | 1.39x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-038975; `DepreciationAndAmortization` 0001564590-20-038975 |
| Capex / operating cash flow | 15.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-038975; `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-038975 |
| Capex / revenue | 2.9% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-038975; `Revenues` 0001564590-20-038975 |
| Dividend payout | 31.5% | dividends paid / net income | `PaymentsOfDividends` 0001564590-20-038975; `ProfitLoss` 0001564590-20-038975 |
| Shares outstanding (cover page) | 0.0m shares | sum of the cover-page counts per class | `EntityCommonStockSharesOutstanding` 0001564590-19-008308 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])

## Five fiscal years

| Item | 2017-06-30 | 2018-06-30 | 2019-06-30 | 2020-06-30 |
|---|---|---|---|---|
| Revenue | $9.92bn | $10.15bn | $11.39bn | $12.30bn |
| Net income | $1.41bn | $2.23bn | $1.64bn | $1.06bn |
| Operating cash flow | $1.66bn | $1.32bn | $2.52bn | $2.37bn |
| Capex | $191.0m | $215.0m | $235.0m | $359.0m |
| Long-term debt | n/a | $0 | $6.75bn | $7.95bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.4% a year from fiscal 2017 to 2020 ($9.92bn to $12.30bn).
- Free cash flow was $2.01bn against net income of $1.06bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: PARTIAL: 2 listed and 0 unlisted classes; market cap of the listed classes priced on the decision day (some listed classes have no price here: PARTIAL)
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLC | 2020-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
