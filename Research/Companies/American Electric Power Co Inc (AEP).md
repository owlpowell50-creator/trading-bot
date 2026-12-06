---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 4904
ticker: AEP
sic: "4911"
research_profile: UTILITY
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb68/sec/CIK0000004904.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000004904.json
---

# American Electric Power Co Inc (AEP)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000004904.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AMERICAN ELECTRIC POWER CO INC; CIK 4904; SIC 4911 (Electric Services); fiscal year ends 12-31
- ticker used here: AEP; tickers on file now: AEP
- names on file over time: AMERICAN ELECTRIC POWER COMPANY INC (1994-05-16 to 2002-01-10). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-12)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $21.88bn | revenue | `Revenues` 0000004904-26-000013 |
| Net income | $3.70bn | net_income | `ProfitLoss` 0000004904-26-000013 |
| Operating cash flow | $6.94bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000004904-26-000013 |
| Capital expenditure | $3.45bn | capex | `PaymentsToAcquireProductiveAssets` 0000004904-26-000013 |
| Total assets | $114.46bn | assets | `Assets` 0000004904-26-000013 |
| Equity | $31.14bn | equity | `StockholdersEquity` 0000004904-26-000013 |
| Cash | $197.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000004904-26-000013 |
| Free cash flow | $3.49bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000004904-26-000013; `PaymentsToAcquireProductiveAssets` 0000004904-26-000013 |
| Total debt | $47.32bn | LongTermDebt | `LongTermDebt` 0000004904-26-000013 |
| Net margin | 16.9% | net income / revenue | `ProfitLoss` 0000004904-26-000013; `Revenues` 0000004904-26-000013 |
| Operating margin | 24.3% | operating income / revenue | `OperatingIncomeLoss` 0000004904-26-000013; `Revenues` 0000004904-26-000013 |
| Revenue growth | 10.9% | revenue / prior-year revenue - 1 | `Revenues` 0000004904-26-000013; `Revenues` 0000004904-26-000013 |
| EBITDA | $8.64bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000004904-26-000013; `DepreciationDepletionAndAmortization` 0000004904-26-000013 |
| Debt / EBITDA | 5.47x | total debt / EBITDA | `LongTermDebt` 0000004904-26-000013; `OperatingIncomeLoss` 0000004904-26-000013 |
| Interest coverage | 2.63x | operating income / interest expense | `OperatingIncomeLoss` 0000004904-26-000013; `InterestExpenseNonoperating` 0000004904-26-000013 |
| Operating cash flow / debt | 14.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000004904-26-000013; `LongTermDebt` 0000004904-26-000013 |
| Long-term debt / equity | 1.52x | total debt / equity | `LongTermDebt` 0000004904-26-000013; `StockholdersEquity` 0000004904-26-000013 |
| Capex / depreciation | 1.04x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000004904-26-000013; `DepreciationDepletionAndAmortization` 0000004904-26-000013 |
| Capex / operating cash flow | 49.7% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000004904-26-000013; `NetCashProvidedByUsedInOperatingActivities` 0000004904-26-000013 |
| Capex / revenue | 15.8% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000004904-26-000013; `Revenues` 0000004904-26-000013 |
| Dividend payout | 54.3% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000004904-26-000013; `ProfitLoss` 0000004904-26-000013 |
| Shares outstanding (cover page) | 540.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000004904-26-000013 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $16.79bn | $19.64bn | $18.98bn | $19.72bn | $21.88bn |
| Net income | $2.49bn | $2.31bn | $2.21bn | $2.98bn | $3.70bn |
| Operating cash flow | $3.84bn | $5.29bn | $5.01bn | $6.80bn | $6.94bn |
| Capex | n/a | n/a | $155.0m | $399.0m | $3.45bn |
| Long-term debt | $31.30bn | $34.31bn | $37.65bn | $39.31bn | $44.13bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.8% a year from fiscal 2021 to 2025 ($16.79bn to $21.88bn).
- Free cash flow was $3.49bn against net income of $3.70bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 5.47x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.63x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2023-12-31: the map picks Revenues 18,982,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 19,456,000,000 (+2.5%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- **PRIORITY_PICKS_SMALLER**: year ending 2024-12-31: the map picks Revenues 19,721,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 19,970,000,000 (+1.3%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLU | 2017-03-31 | NO TRADE | G3 track record not validated | NEGATIVE / SUPPORTIVE |
| FB64-B-2020-06-30-XLU | 2020-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
