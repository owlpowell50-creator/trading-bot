---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1819848
ticker: JOBY
sic: "3721"
research_profile: INDUSTRIAL
as_of: 2025-09-30
fiscal_year: 2024-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2025-09-30-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001819848.json
---

# Joby Aviation, Inc. (JOBY)

> [!info] Built only from SEC filings filed on or before 2025-09-30 (source: `data/fb631/cases/FB631-2025-09-30-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Joby Aviation, Inc.; CIK 1819848; SIC 3721
- ticker used here: JOBY
- former SPAC or shell (combined): closing 2021-08-10, public 2021-08-16 (BOT 1 contract FD-691, `state/fb691/registry.json`). 4 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **INDUSTRIAL** (SIC 3721 -> INDUSTRIAL; revenue is zero or under 1% of operating expenses: routed to cash runway and burn; margins and growth replaced by runway)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]
- not computed on purpose: margins (revenue is zero or negligible)

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $136,000 | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001819848-25-000196 |
| Net income | -$608.0m | net_income | `NetIncomeLoss` 0001819848-25-000196 |
| Operating cash flow | -$436.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001819848-25-000196 |
| Capital expenditure | $40.6m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001819848-25-000196 |
| Total assets | $1.20bn | assets | `Assets` 0001819848-25-000196 |
| Equity | $912.4m | equity | `StockholdersEquity` 0001819848-25-000196 |
| Cash | $199.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001819848-25-000196 |
| Free cash flow | -$476.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001819848-25-000196; `PaymentsToAcquirePropertyPlantAndEquipment` 0001819848-25-000196 |
| EBITDA | -$561.2m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001819848-25-000196; `DepreciationDepletionAndAmortization` 0001819848-25-000196 |
| Capex / depreciation | 1.14x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001819848-25-000196; `DepreciationDepletionAndAmortization` 0001819848-25-000196 |
| Capex / operating cash flow | -9.3% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001819848-25-000196; `NetCashProvidedByUsedInOperatingActivities` 0001819848-25-000196 |
| Cash and short-term investments | $932.9m | cash + short-term investments | `CashAndCashEquivalentsAtCarryingValue` 0001819848-25-000196; `ShortTermInvestments` 0001819848-25-000196 |
| Operating cash burn | $436.3m | - operating cash flow, when negative | `NetCashProvidedByUsedInOperatingActivities` 0001819848-25-000196 |
| Cash runway (years) | 2.14x | (cash + short-term investments) / operating cash burn | `CashAndCashEquivalentsAtCarryingValue` 0001819848-25-000196; `ShortTermInvestments` 0001819848-25-000196 |
| Share count growth (per year) | 61.1% | annualised growth of weighted-average basic shares (dilution from equity financing) | `WeightedAverageNumberOfSharesOutstandingBasic` 0001819848-23-000059; `WeightedAverageNumberOfSharesOutstandingBasic` 0001819848-25-000196 |
| Shares outstanding (cover page) | 787.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001819848-25-000196 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Inventory days: UNAVAILABLE: missing inventory, cost_of_revenue (concepts ['InventoryNet'])
- Receivable days: SUPPRESSED: revenue 136,000 is under 1% of OperatingExpenses 596,890,000
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2024-12-31

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | n/a | $0 | $0 | $1.0m | $136,000 |
| Net income | -$114.2m | -$180.3m | -$258.0m | -$513.0m | -$608.0m |
| Operating cash flow | -$105.9m | -$195.7m | -$235.9m | -$313.8m | -$436.3m |
| Capex | $23.7m | $32.3m | $54.9m | $30.6m | $40.6m |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue is not a meaningful base (revenue 136,000 is under 1% of OperatingExpenses 596,890,000): margins and revenue growth are not computed.
- Free cash flow was -$476.9m against net income of -$608.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **NO_MEANINGFUL_REVENUE**: year ending 2024-12-31: revenue 136000, operating expenses 596890000: revenue margins are meaningless; use cash runway and burn
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-09-30-S4 | 2025-09-30 | INSUFFICIENT EVIDENCE | FB63.1 case | INSUFFICIENT / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
