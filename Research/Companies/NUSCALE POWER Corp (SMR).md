---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1822966
ticker: SMR
sic: "3443"
research_profile: INDUSTRIAL
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb68/sec/CIK0001822966.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001822966.json
---

# NUSCALE POWER Corp (SMR)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001822966.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NUSCALE POWER Corp; CIK 1822966; SIC 3443 (Fabricated Plate Work (Boiler Shops)); fiscal year ends 12-31
- ticker used here: SMR; tickers on file now: SMR
- names on file over time: SPRING VALLEY ACQUISITION CORP. (2020-09-02 to 2022-04-29). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- former SPAC or shell (combined): closing 2022-04-29, public 2022-05-05 (BOT 1 contract FD-691, `state/fb691/registry.json`). 4 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **INDUSTRIAL** (SIC 3443 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $31.5m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |
| Net income | -$355.8m | net_income | `NetIncomeLoss` 0001822966-26-000018 |
| Operating cash flow | -$459.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001822966-26-000018 |
| Capital expenditure | $508,000 | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001822966-26-000018 |
| Total assets | $1.41bn | assets | `Assets` 0001822966-26-000018 |
| Equity | $1.17bn | equity | `StockholdersEquity` 0001822966-26-000018 |
| Cash | $836.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001822966-26-000018 |
| Free cash flow | -$460.1m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001822966-26-000018; `PaymentsToAcquirePropertyPlantAndEquipment` 0001822966-26-000018 |
| Net margin | -1130.3% | net income / revenue | `NetIncomeLoss` 0001822966-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |
| Gross margin | 36.3% | gross profit / revenue | `GrossProfit` 0001822966-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |
| Operating margin | -2190.6% | operating income / revenue | `OperatingIncomeLoss` 0001822966-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |
| Revenue growth | -15.0% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |
| EBITDA | -$688.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001822966-26-000018; `Depreciation` 0001822966-26-000018 |
| Capex / depreciation | 0.51x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001822966-26-000018; `Depreciation` 0001822966-26-000018 |
| Capex / operating cash flow | -0.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001822966-26-000018; `NetCashProvidedByUsedInOperatingActivities` 0001822966-26-000018 |
| Capex / revenue | 1.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001822966-26-000018; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001822966-26-000018 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Inventory days: UNAVAILABLE: missing inventory (concepts ['InventoryNet'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2025-12-31
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $2.9m | $11.8m | $22.8m | $37.0m | $31.5m |
| Net income | -$102.5m | -$25.9m | -$58.4m | -$136.6m | -$355.8m |
| Operating cash flow | -$99.2m | -$148.6m | -$183.3m | -$108.7m | -$459.6m |
| Capex | $2.0m | $2.3m | $1.7m | $44,000 | $508,000 |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +82.1% a year from fiscal 2021 to 2025 ($2.9m to $31.5m).
- Free cash flow was -$460.1m against net income of -$355.8m: cash earnings fell short of accounting earnings.
- Gross margin of 36.3% is at the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[Financial data defect registry]]
