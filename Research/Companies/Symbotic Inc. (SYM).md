---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1837240
ticker: SYM
sic: "3569"
research_profile: INDUSTRIAL
as_of: 2024-09-30
fiscal_year: 2023-09-30
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2024-09-30-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001837240.json
---

# Symbotic Inc. (SYM)

> [!info] Built only from SEC filings filed on or before 2024-09-30 (source: `data/fb631/cases/FB631-2024-09-30-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Symbotic Inc.; CIK 1837240; SIC 3569
- ticker used here: SYM
- former SPAC or shell (combined): closing 2022-06-07, public 2022-06-11 (BOT 1 contract FD-691, `state/fb691/registry.json`). 9 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **INDUSTRIAL** (SIC 3569 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2023-09-30 (10-K filed 2023-12-11)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.18bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Net income | -$23.9m | net_income | `NetIncomeLoss` 0001837240-23-000189 |
| Operating cash flow | $230.8m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001837240-23-000189 |
| Capital expenditure | $15.7m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001837240-23-000189 |
| Total assets | $1.05bn | assets | `Assets` 0001837240-23-000189 |
| Equity | $82,000 | equity | `StockholdersEquity` 0001837240-23-000189 |
| Cash | $258.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001837240-23-000189 |
| Free cash flow | $215.1m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001837240-23-000189; `PaymentsToAcquirePropertyPlantAndEquipment` 0001837240-23-000189 |
| Net margin | -2.0% | net income / revenue | `NetIncomeLoss` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Gross margin | 16.1% | gross profit / revenue | `GrossProfit` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Operating margin | -19.0% | operating income / revenue | `OperatingIncomeLoss` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Revenue growth | 98.4% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| EBITDA | -$211.9m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001837240-23-000189; `DepreciationDepletionAndAmortization` 0001837240-23-000189 |
| Capex / depreciation | 1.39x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001837240-23-000189; `DepreciationDepletionAndAmortization` 0001837240-23-000189 |
| Capex / operating cash flow | 6.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001837240-23-000189; `NetCashProvidedByUsedInOperatingActivities` 0001837240-23-000189 |
| Capex / revenue | 1.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Inventory days | 50 days | inventory / cost of revenue x 365 | `InventoryNet` 0001837240-23-000189; `CostOfRevenue` 0001837240-23-000189 |
| Receivable days | 21 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001837240-23-000189; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001837240-23-000189 |
| Remaining performance obligations (backlog) | $23.30bn | backlog | `RevenueRemainingPerformanceObligation` 0001837240-23-000189 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2020-09-26 | 2021-09-25 | 2022-09-24 | 2023-09-30 |
|---|---|---|---|---|
| Revenue | $92.1m | $251.9m | $593.3m | $1.18bn |
| Net income | -$109.5m | -$122.3m | -$6.9m | -$23.9m |
| Operating cash flow | -$124.3m | $109.6m | -$148.2m | $230.8m |
| Capex | $5.1m | $12.2m | $17.9m | $15.7m |
| Long-term debt | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +133.8% a year from fiscal 2020 to 2023 ($92.1m to $1.18bn).
- Free cash flow was $215.1m against net income of -$23.9m: cash earnings exceeded accounting earnings.
- Gross margin of 16.1% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-09-30-S4 | 2024-09-30 | NO TRADE | FB63.1 case | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
