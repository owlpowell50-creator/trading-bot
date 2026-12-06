---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 764622
ticker: PNW
sic: "4911"
research_profile: UTILITY
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLU/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000764622.json
---

# Pinnacle West Capital Corp (PNW)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLU/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: PINNACLE WEST CAPITAL CORP; CIK 764622; SIC 4911
- ticker used here: PNW
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.59bn | revenue | `Revenues` 0000764622-21-000013 |
| Net income | $570.1m | net_income | `ProfitLoss` 0000764622-21-000013 |
| Operating cash flow | $966.4m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000764622-21-000013 |
| Capital expenditure | $1.33bn | capex | `PaymentsToAcquireProductiveAssets` 0000764622-21-000013 |
| Total assets | $20.02bn | assets | `Assets` 0000764622-21-000013 |
| Equity | $5.63bn | equity | `StockholdersEquity` 0000764622-21-000013 |
| Cash | $60.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000764622-21-000013 |
| Free cash flow | -$360.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000764622-21-000013; `PaymentsToAcquireProductiveAssets` 0000764622-21-000013 |
| Total debt | $6.48bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000764622-21-000013; `ShortTermBorrowings` 0000764622-21-000013 |
| Net margin | 15.9% | net income / revenue | `ProfitLoss` 0000764622-21-000013; `Revenues` 0000764622-21-000013 |
| Operating margin | 22.0% | operating income / revenue | `OperatingIncomeLoss` 0000764622-21-000013; `Revenues` 0000764622-21-000013 |
| Revenue growth | 3.3% | revenue / prior-year revenue - 1 | `Revenues` 0000764622-21-000013; `Revenues` 0000764622-21-000013 |
| EBITDA | $1.47bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000764622-21-000013; `DepreciationDepletionAndAmortization` 0000764622-21-000013 |
| Debt / EBITDA | 4.40x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000764622-21-000013; `ShortTermBorrowings` 0000764622-21-000013 |
| Interest coverage | 3.44x | operating income / interest expense | `OperatingIncomeLoss` 0000764622-21-000013; `InterestExpense` 0000764622-21-000013 |
| Operating cash flow / debt | 14.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000764622-21-000013; `LongTermDebtNoncurrent` 0000764622-21-000013 |
| Long-term debt / equity | 1.15x | total debt / equity | `LongTermDebtNoncurrent` 0000764622-21-000013; `ShortTermBorrowings` 0000764622-21-000013 |
| Capex / depreciation | 1.93x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000764622-21-000013; `DepreciationDepletionAndAmortization` 0000764622-21-000013 |
| Capex / operating cash flow | 137.3% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000764622-21-000013; `NetCashProvidedByUsedInOperatingActivities` 0000764622-21-000013 |
| Capex / revenue | 37.0% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000764622-21-000013; `Revenues` 0000764622-21-000013 |
| Dividend payout | 61.5% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000764622-21-000013; `ProfitLoss` 0000764622-21-000013 |
| Shares outstanding (cover page) | 112.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000764622-21-000013 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $3.50bn | $3.57bn | $3.69bn | $3.47bn | $3.59bn |
| Net income | $461.5m | $507.9m | $530.5m | $557.8m | $570.1m |
| Operating cash flow | $1.02bn | $1.12bn | $1.28bn | $956.7m | $966.4m |
| Capex | $1.28bn | $1.41bn | $1.18bn | $1.19bn | $1.33bn |
| Long-term debt | $4.02bn | $4.79bn | $4.64bn | $4.83bn | $6.31bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.6% a year from fiscal 2016 to 2020 ($3.50bn to $3.59bn).
- Free cash flow was -$360.2m against net income of $570.1m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.40x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 3.44x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLU | 2021-06-30 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
