---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1063761
ticker: SPG
sic: "6798"
research_profile: REIT
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/real-estate
  - type/company
sources:
  - data/fb68/sec/CIK0001063761.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001063761.json
---

# Simon Property Group Inc. (SPG)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001063761.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SIMON PROPERTY GROUP INC.; CIK 1063761; SIC 6798 (Real Estate Investment Trusts); fiscal year ends 12-31
- ticker used here: SPG; tickers on file now: SPG, SPG-PJ
- names on file over time: SIMON PROPERTY GROUP INC /DE/ (1998-09-28 to 2025-11-03); CORPORATE PROPERTY INVESTORS INC (1998-09-17 to 1998-09-25). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **REIT** (SIC 6798 -> REIT)
- methods: [[A REIT's earnings are measured as funds from operations, not net income]]
- not computed on purpose: net_margin (real estate depreciation makes net income understate cash earnings); pe_ratio (use price / FFO; depreciation of property is not an economic cost in the same way); dividend_payout (a REIT pays out more than its net income by design; payout is measured against FFO)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.36bn | revenue | `Revenues` 0001104659-26-019419 |
| Net income | $5.36bn | net_income | `ProfitLoss` 0001104659-26-019419 |
| Operating cash flow | $4.14bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001104659-26-019419 |
| Capital expenditure | $934.3m | capex | `PaymentsToAcquireProductiveAssets` 0001104659-26-019419 |
| Total assets | $40.61bn | assets | `Assets` 0001104659-26-019419 |
| Equity | $5.21bn | equity | `StockholdersEquity` 0001104659-26-019419 |
| Cash | $823.1m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104659-26-019419 |
| Free cash flow | $3.20bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001104659-26-019419; `PaymentsToAcquireProductiveAssets` 0001104659-26-019419 |
| Total debt | $28.43bn | LongTermDebt | `LongTermDebt` 0001104659-26-019419 |
| EBITDA | $4.60bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001104659-26-019419; `DepreciationAndAmortization` 0001104659-26-019419 |
| Debt / EBITDA | 6.18x | total debt / EBITDA | `LongTermDebt` 0001104659-26-019419; `OperatingIncomeLoss` 0001104659-26-019419 |
| Interest coverage | 3.26x | operating income / interest expense | `OperatingIncomeLoss` 0001104659-26-019419; `InterestExpense` 0001104659-26-019419 |
| Operating cash flow / debt | 14.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001104659-26-019419; `LongTermDebt` 0001104659-26-019419 |
| Long-term debt / equity | 5.46x | total debt / equity | `LongTermDebt` 0001104659-26-019419; `StockholdersEquity` 0001104659-26-019419 |
| FFO (Nareit definition, consolidated) | $6.05bn | Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments (from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests) | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001104659-26-019419; `DepreciationAndAmortization` 0001104659-26-019419 |
| FFO per diluted share | $18.54 | FFO / diluted weighted shares | `WeightedAverageNumberOfDilutedSharesOutstanding` 0001104659-26-019419 |
| Debt / real estate at cost | 55.8% | total debt / real estate at cost | `LongTermDebt` 0001104659-26-019419; `RealEstateInvestmentPropertyAtCost` 0001104659-26-019419 |
| Shares outstanding (cover page) | 0.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001047469-10-001324 |

Not reported as a number, with the reason:

- Dividends / FFO: UNAVAILABLE: dividends paid / FFO
- Occupancy: NOT IN XBRL: REIT occupancy is a text or table disclosure, not a us-gaap fact

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $5.12bn | $5.29bn | $5.66bn | $5.96bn | $6.36bn |
| Net income | $2.57bn | $2.45bn | $2.62bn | $2.73bn | $5.36bn |
| Real estate D&A | $1.26bn | $1.23bn | $1.26bn | $1.27bn | $1.43bn |
| Operating cash flow | $3.64bn | $3.77bn | $3.93bn | $3.81bn | $4.14bn |
| Long-term debt | $25.32bn | $24.96bn | $26.03bn | $24.26bn | $28.43bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.6% a year from fiscal 2021 to 2025 ($5.12bn to $6.36bn).
- Free cash flow was $3.20bn against net income of $5.36bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 6.18x is above the median of the 5 reit companies in this set (5.02x).
- Interest coverage of 3.26x is below the median of the 5 reit companies in this set (4.35x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Real Estate sector research]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]
