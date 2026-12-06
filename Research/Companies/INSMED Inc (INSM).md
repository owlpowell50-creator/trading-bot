---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1104506
ticker: INSM
sic: "2834"
research_profile: BIOPHARMA
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb68/sec/CIK0001104506.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001104506.json
---

# INSMED Inc (INSM)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001104506.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: INSMED Inc; CIK 1104506; SIC 2834 (Pharmaceutical Preparations); fiscal year ends 12-31
- ticker used here: INSM; tickers on file now: INSM
- research profile: **BIOPHARMA** (SIC 2834 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $606.4m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009 |
| Net income | -$1.28bn | net_income | `NetIncomeLoss` 0001104506-26-000009 |
| Operating cash flow | -$935.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001104506-26-000009 |
| Capital expenditure | $32.6m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104506-26-000009 |
| Total assets | $2.26bn | assets | `Assets` 0001104506-26-000009 |
| Equity | $739.0m | equity | `StockholdersEquity` 0001104506-26-000009 |
| Cash | $510.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104506-26-000009 |
| Free cash flow | -$967.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001104506-26-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0001104506-26-000009 |
| Total debt | $546.8m | LongTermDebt | `LongTermDebt` 0001104506-26-000009 |
| Net margin | -210.5% | net income / revenue | `NetIncomeLoss` 0001104506-26-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009 |
| Gross margin | 79.7% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009; `CostOfGoodsAndServicesSold` 0001104506-26-000009 |
| Operating margin | -205.6% | operating income / revenue | `OperatingIncomeLoss` 0001104506-26-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009 |
| Revenue growth | 66.7% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009 |
| EBITDA | -$1.24bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001104506-26-000009; `Depreciation` 0001104506-26-000009 |
| Operating cash flow / debt | -171.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001104506-26-000009; `LongTermDebt` 0001104506-26-000009 |
| Long-term debt / equity | 0.74x | total debt / equity | `LongTermDebt` 0001104506-26-000009; `StockholdersEquity` 0001104506-26-000009 |
| R&D expense | $771.1m | rnd | `ResearchAndDevelopmentExpense` 0001104506-26-000009 |
| R&D / revenue | 127.2% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001104506-26-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001104506-26-000009 |
| Shares outstanding (cover page) | 215.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001104506-26-000009 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $188.5m | $245.4m | $305.2m | $363.7m | $606.4m |
| Net income | -$434.7m | -$481.5m | -$749.6m | -$913.8m | -$1.28bn |
| Operating cash flow | -$363.3m | -$400.4m | -$536.2m | -$683.9m | -$935.0m |
| Capex | $7.3m | $9.9m | $13.3m | $21.9m | $32.6m |
| Long-term debt | $566.6m | $1.13bn | $1.16bn | $1.10bn | $541.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +33.9% a year from fiscal 2021 to 2025 ($188.5m to $606.4m).
- Free cash flow was -$967.6m against net income of -$1.28bn: cash earnings exceeded accounting earnings.
- R&D / revenue of 127.2% is at the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- **NO_REVENUE_REPORTED**: no revenue concept for the year ending 2016-12-31 (last on the map: 2013-12-31); operating expenses 173400000: a pre-revenue or no-sales company; margins are undefined
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLV | 2017-09-29 | ERROR | G0 engine error | None / None |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
