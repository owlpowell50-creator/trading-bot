---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1830081
ticker: RUM
sic: "7370"
research_profile: SOFTWARE_INTERNET
as_of: 2024-03-28
fiscal_year: 2023-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb631/cases/FB631-2024-03-28-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001830081.json
---

# Rumble Inc. (RUM)

> [!info] Built only from SEC filings filed on or before 2024-03-28 (source: `data/fb631/cases/FB631-2024-03-28-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Rumble Inc.; CIK 1830081; SIC 7370
- ticker used here: RUM
- former SPAC or shell (combined): closing 2022-09-16, public 2022-09-22 (BOT 1 contract FD-691, `state/fb691/registry.json`). 7 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **SOFTWARE_INTERNET** (SIC 7370 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2023-12-31 (10-K filed 2024-03-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $81.0m | revenue | `Revenues` 0001213900-24-026599 |
| Net income | -$116.4m | net_income | `NetIncomeLoss` 0001213900-24-026599 |
| Operating cash flow | -$92.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001213900-24-026599 |
| Capital expenditure | $14.6m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001213900-24-026599 |
| Total assets | $295.7m | assets | `Assets` 0001213900-24-026599 |
| Equity | $251.6m | equity | `StockholdersEquity` 0001213900-24-026599 |
| Cash | $218.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001213900-24-026599 |
| Free cash flow | -$107.5m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001213900-24-026599; `PaymentsToAcquirePropertyPlantAndEquipment` 0001213900-24-026599 |
| Net margin | -143.8% | net income / revenue | `NetIncomeLoss` 0001213900-24-026599; `Revenues` 0001213900-24-026599 |
| Operating margin | -167.4% | operating income / revenue | `OperatingIncomeLoss` 0001213900-24-026599; `Revenues` 0001213900-24-026599 |
| Revenue growth | 105.6% | revenue / prior-year revenue - 1 | `Revenues` 0001213900-24-026599; `Revenues` 0001213900-24-026599 |
| EBITDA | -$130.7m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001213900-24-026599; `DepreciationDepletionAndAmortization` 0001213900-24-026599 |
| R&D expense | $15.7m | rnd | `ResearchAndDevelopmentExpense` 0001213900-24-026599 |
| R&D / revenue | 19.4% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001213900-24-026599; `Revenues` 0001213900-24-026599 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2021 | 2022 | 2023 |
|---|---|---|---|
| Revenue | $9.5m | $39.4m | $81.0m |
| Net income | -$13.4m | -$11.4m | -$116.4m |
| Operating cash flow | -$5.3m | -$32.3m | -$92.9m |
| Capex | $1.3m | $8.5m | $14.6m |
| Long-term debt | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +192.5% a year from fiscal 2021 to 2023 ($9.5m to $81.0m).
- Free cash flow was -$107.5m against net income of -$116.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 3 classes and no trading symbol per class on this cover page: the class of RUM cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-03-28-S4 | 2024-03-28 | NO TRADE | FB63.1 case | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
