---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 715957
ticker: D
sic: "4911"
research_profile: UTILITY
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb68/sec/CIK0000715957.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000715957.json
---

# Dominion Energy, Inc (D)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000715957.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DOMINION ENERGY, INC; CIK 715957; SIC 4911 (Electric Services); fiscal year ends 12-31
- ticker used here: D; tickers on file now: D
- names on file over time: DOMINION ENERGY INC /VA/ (2017-05-15 to 2019-10-03); DOMINION RESOURCES INC /VA/ (1995-02-21 to 2017-05-15). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $16.51bn | revenue | `Revenues` 0001193125-26-063120 |
| Net income | $3.00bn | net_income | `NetIncomeLoss` 0001193125-26-063120 |
| Operating cash flow | $5.36bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-063120 |
| Total assets | $115.86bn | assets | `Assets` 0001193125-26-063120 |
| Equity | $29.08bn | equity | `StockholdersEquity` 0001193125-26-063120 |
| Cash | $250.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-26-063120 |
| Free cash flow | $5.36bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-063120 |
| Total debt | $48.79bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0001193125-26-063120; `ShortTermBorrowings` 0001193125-26-063120 |
| Net margin | 18.2% | net income / revenue | `NetIncomeLoss` 0001193125-26-063120; `Revenues` 0001193125-26-063120 |
| Operating margin | 26.7% | operating income / revenue | `OperatingIncomeLoss` 0001193125-26-063120; `Revenues` 0001193125-26-063120 |
| Revenue growth | 14.2% | revenue / prior-year revenue - 1 | `Revenues` 0001193125-26-063120; `Revenues` 0001193125-26-063120 |
| EBITDA | $6.80bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-26-063120; `DepreciationAndAmortization` 0001193125-26-063120 |
| Debt / EBITDA | 7.17x | total debt / EBITDA | `LongTermDebt` 0001193125-26-063120; `ShortTermBorrowings` 0001193125-26-063120 |
| Interest coverage | 2.45x | operating income / interest expense | `OperatingIncomeLoss` 0001193125-26-063120; `InterestPaidNet` 0001193125-26-063120 |
| Operating cash flow / debt | 11.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-063120; `LongTermDebt` 0001193125-26-063120 |
| Long-term debt / equity | 1.68x | total debt / equity | `LongTermDebt` 0001193125-26-063120; `ShortTermBorrowings` 0001193125-26-063120 |
| Dividend payout | 76.0% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001193125-26-063120; `NetIncomeLoss` 0001193125-26-063120 |
| Shares outstanding (cover page) | 878.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-26-063120 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $11.42bn | $13.94bn | $14.39bn | $14.46bn | $16.51bn |
| Net income | $3.40bn | $1.19bn | $1.96bn | $2.03bn | $3.00bn |
| Operating cash flow | $4.04bn | $3.70bn | $6.57bn | $5.02bn | $5.36bn |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $37.43bn | $41.87bn | $40.21bn | $39.32bn | $46.33bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +9.6% a year from fiscal 2021 to 2025 ($11.42bn to $16.51bn).
- Free cash flow was $5.36bn against net income of $3.00bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 7.17x is above the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.45x is at the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLU | 2017-09-29 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
