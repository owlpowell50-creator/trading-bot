---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 906107
ticker: EQR
sic: "6798"
research_profile: REIT
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/real-estate
  - type/company
sources:
  - data/fb68/sec/CIK0000906107.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000906107.json
---

# Vivmark Residential (EQR)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000906107.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: VIVMARK RESIDENTIAL; CIK 906107; SIC 6798 (Real Estate Investment Trusts); fiscal year ends 12-31
- ticker used here: EQR; tickers on file now: VMRK
- names on file over time: EQUITY RESIDENTIAL (2002-11-13 to 2026-08-12); EQUITY RESIDENTIAL PROPERTIES TRUST (1994-02-10 to 2002-10-30). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **REIT** (SIC 6798 -> REIT)
- methods: [[A REIT's earnings are measured as funds from operations, not net income]]
- not computed on purpose: net_margin (real estate depreciation makes net income understate cash earnings); pe_ratio (use price / FFO; depreciation of property is not an economic cost in the same way); dividend_payout (a REIT pays out more than its net income by design; payout is measured against FFO)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.09bn | revenue | `OperatingLeaseLeaseIncome` 0001193125-26-051433 |
| Net income | $1.12bn | net_income | `NetIncomeLoss` 0001193125-26-051433 |
| Operating cash flow | $1.65bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051433 |
| Capital expenditure | $661.6m | capex | `PaymentsToAcquireRealEstate` 0001193125-26-051433 |
| Total assets | $20.75bn | assets | `Assets` 0001193125-26-051433 |
| Equity | $11.04bn | equity | `StockholdersEquity` 0001193125-26-051433 |
| Cash | $55.9m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-26-051433 |
| Free cash flow | $987.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051433; `PaymentsToAcquireRealEstate` 0001193125-26-051433 |
| Total debt | $8.83bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0001193125-26-051433; `CommercialPaper` 0001193125-26-051433 |
| EBITDA | $2.49bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpenseDebt` 0001193125-26-051433; `Depreciation` 0001193125-26-051433 |
| Debt / EBITDA | 3.55x | total debt / EBITDA | `LongTermDebt` 0001193125-26-051433; `CommercialPaper` 0001193125-26-051433 |
| Interest coverage | 4.82x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpenseDebt` 0001193125-26-051433; `InterestExpenseDebt` 0001193125-26-051433 |
| Operating cash flow / debt | 18.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051433; `LongTermDebt` 0001193125-26-051433 |
| Long-term debt / equity | 0.80x | total debt / equity | `LongTermDebt` 0001193125-26-051433; `CommercialPaper` 0001193125-26-051433 |
| FFO (Nareit definition, consolidated) | $1.50bn | Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments (from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests) | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001193125-26-051433; `Depreciation` 0001193125-26-051433 |
| FFO per diluted share | $3.85 | FFO / diluted weighted shares | `WeightedAverageNumberOfDilutedSharesOutstanding` 0001193125-26-051433 |
| Dividends / FFO | 69.6% | dividends paid / FFO | `PaymentsOfDividendsCommonStock` 0001193125-26-051433 |
| Debt / real estate at cost | 29.0% | total debt / real estate at cost | `LongTermDebt` 0001193125-26-051433; `CommercialPaper` 0001193125-26-051433 |
| Shares outstanding (cover page) | 377.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-26-051433 |

Not reported as a number, with the reason:

- Occupancy: NOT IN XBRL: REIT occupancy is a text or table disclosure, not a us-gaap fact

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $2.46bn | $3.09bn | $2.87bn | $2.98bn | $3.09bn |
| Net income | $1.33bn | $776.9m | $835.4m | $1.04bn | $1.12bn |
| Real estate D&A | $838.3m | $882.2m | $888.7m | $952.2m | $1.01bn |
| Operating cash flow | $1.26bn | $1.45bn | $1.53bn | $1.57bn | $1.65bn |
| Long-term debt | $8.42bn | $7.49bn | $7.46bn | $8.19bn | $8.24bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.9% a year from fiscal 2021 to 2025 ($2.46bn to $3.09bn).
- Free cash flow was $987.2m against net income of $1.12bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 3.55x is below the median of the 5 reit companies in this set (5.02x).
- Interest coverage of 4.82x is above the median of the 5 reit companies in this set (4.35x).
- Dividends / FFO of 69.6% is at the median of the 3 reit companies in this set (69.6%).

## Data coverage and known limits

- **STALE_REVENUE**: newest revenue on the map ends 2019-12-31; net income is filed through 2025-12-31, and the newer year's revenue sits under a concept the map lacks (candidate: `us-gaap:OperatingLeaseLeaseIncome`)
- **MISSING_REVENUE_CONCEPT**: revenue-like concept the map does not hold (candidate: `us-gaap:OperatingLeaseLeaseIncome`)
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Real Estate sector research]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]
