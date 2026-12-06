---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1393311
ticker: PSA
sic: "6798"
research_profile: REIT
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/real-estate
  - type/company
sources:
  - data/fb68/sec/CIK0001393311.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001393311.json
---

# Public Storage (PSA)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001393311.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Public Storage; CIK 1393311; SIC 6798 (Real Estate Investment Trusts); fiscal year ends 12-31
- ticker used here: PSA; tickers on file now: PSA, PSA-PH, PSA-PU, PSA-PF, PSA-PG, PSA-PI, PSA-PJ, PSA-PK, PSA-PL, PSA-PM, PSA-PN, PSA-PO, PSA-PP, PSA-PQ, PSA-PR, PSA-PS, PSA-PT
- research profile: **REIT** (SIC 6798 -> REIT)
- methods: [[A REIT's earnings are measured as funds from operations, not net income]]
- not computed on purpose: net_margin (real estate depreciation makes net income understate cash earnings); pe_ratio (use price / FFO; depreciation of property is not an economic cost in the same way); dividend_payout (a REIT pays out more than its net income by design; payout is measured against FFO)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-12)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $4.82bn | revenue | `Revenues` 0001628280-26-007696 |
| Net income | $1.78bn | net_income | `NetIncomeLoss` 0001628280-26-007696 |
| Operating cash flow | $3.19bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-007696 |
| Capital expenditure | $945.6m | capex | `PaymentsToAcquireRealEstate` 0001628280-26-007696 |
| Total assets | $20.21bn | assets | `Assets` 0001628280-26-007696 |
| Equity | $9.25bn | equity | `StockholdersEquity` 0001628280-26-007696 |
| Cash | $318.1m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-26-007696 |
| Free cash flow | $2.24bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-007696; `PaymentsToAcquireRealEstate` 0001628280-26-007696 |
| Total debt | $10.25bn | LongTermDebt | `LongTermDebt` 0001628280-26-007696 |
| EBITDA | $3.25bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0001628280-26-007696; `DepreciationDepletionAndAmortization` 0001628280-26-007696 |
| Debt / EBITDA | 3.16x | total debt / EBITDA | `LongTermDebt` 0001628280-26-007696; `InterestExpense` 0001628280-26-007696 |
| Interest coverage | 6.88x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0001628280-26-007696; `InterestExpense` 0001628280-26-007696 |
| Operating cash flow / debt | 31.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-007696; `LongTermDebt` 0001628280-26-007696 |
| Long-term debt / equity | 1.11x | total debt / equity | `LongTermDebt` 0001628280-26-007696; `StockholdersEquity` 0001628280-26-007696 |
| FFO (Nareit definition, consolidated) | $2.74bn | Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments (from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests) | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001628280-26-007696; `DepreciationDepletionAndAmortization` 0001628280-26-007696 |
| FFO per diluted share | $15.58 | FFO / diluted weighted shares | `WeightedAverageNumberOfDilutedSharesOutstanding` 0001628280-26-007696 |
| Debt / real estate at cost | 34.1% | total debt / real estate at cost | `LongTermDebt` 0001628280-26-007696; `RealEstateInvestmentPropertyAtCost` 0001628280-26-007696 |
| Shares outstanding (cover page) | 175.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-26-007696 |

Not reported as a number, with the reason:

- Dividends / FFO: UNAVAILABLE: dividends paid / FFO
- Occupancy: NOT IN XBRL: REIT occupancy is a text or table disclosure, not a us-gaap fact

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $3.42bn | $4.18bn | $4.52bn | $4.70bn | $4.82bn |
| Net income | $1.95bn | $4.35bn | $2.15bn | $2.07bn | $1.78bn |
| Real estate D&A | $713.4m | $888.1m | $970.1m | $1.13bn | $1.15bn |
| Operating cash flow | $2.54bn | $3.12bn | $3.25bn | $3.13bn | $3.19bn |
| Long-term debt | $7.48bn | $6.87bn | $9.10bn | $9.35bn | $10.25bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +9.0% a year from fiscal 2021 to 2025 ($3.42bn to $4.82bn).
- Free cash flow was $2.24bn against net income of $1.78bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 3.16x is below the median of the 5 reit companies in this set (5.02x).
- Interest coverage of 6.88x is above the median of the 5 reit companies in this set (4.35x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Real Estate sector research]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]
