---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 726728
ticker: O
sic: "6798"
research_profile: REIT
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/real-estate
  - type/company
sources:
  - data/fb68/sec/CIK0000726728.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000726728.json
---

# Realty Income Corp (O)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000726728.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: REALTY INCOME CORP; CIK 726728; SIC 6798 (Real Estate Investment Trusts); fiscal year ends 12-31
- ticker used here: O; tickers on file now: O
- research profile: **REIT** (SIC 6798 -> REIT)
- methods: [[A REIT's earnings are measured as funds from operations, not net income]]
- not computed on purpose: net_margin (real estate depreciation makes net income understate cash earnings); pe_ratio (use price / FFO; depreciation of property is not an economic cost in the same way); dividend_payout (a REIT pays out more than its net income by design; payout is measured against FFO)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.75bn | revenue | `Revenues` 0000726728-26-000011 |
| Net income | $1.06bn | net_income | `NetIncomeLoss` 0000726728-26-000011 |
| Operating cash flow | $3.99bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000726728-26-000011 |
| Capital expenditure | $131.8m | capex | `PaymentsForCapitalImprovements` 0000726728-26-000011 |
| Total assets | $72.80bn | assets | `Assets` 0000726728-26-000011 |
| Equity | $39.44bn | equity | `StockholdersEquity` 0000726728-26-000011 |
| Cash | $434.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000726728-26-000011 |
| Free cash flow | $3.86bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000726728-26-000011; `PaymentsForCapitalImprovements` 0000726728-26-000011 |
| Total debt | $25.59bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `NotesPayable` 0000726728-26-000011; `SecuredDebt` 0000726728-26-000011 |
| EBITDA | $4.75bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestPaidNet` 0000726728-26-000011; `DepreciationDepletionAndAmortization` 0000726728-26-000011 |
| Debt / EBITDA | 5.38x | total debt / EBITDA | `NotesPayable` 0000726728-26-000011; `SecuredDebt` 0000726728-26-000011 |
| Interest coverage | 2.08x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestPaidNet` 0000726728-26-000011; `InterestPaidNet` 0000726728-26-000011 |
| Operating cash flow / debt | 15.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000726728-26-000011; `NotesPayable` 0000726728-26-000011 |
| Long-term debt / equity | 0.65x | total debt / equity | `NotesPayable` 0000726728-26-000011; `SecuredDebt` 0000726728-26-000011 |
| FFO (Nareit definition, consolidated) | $4.05bn | Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments (from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests) | `NetIncomeLossAvailableToCommonStockholdersBasic` 0000726728-26-000011; `DepreciationDepletionAndAmortization` 0000726728-26-000011 |
| FFO per diluted share | $4.46 | FFO / diluted weighted shares | `WeightedAverageNumberOfDilutedSharesOutstanding` 0000726728-26-000011 |
| Dividends / FFO | 72.0% | dividends paid / FFO | `PaymentsOfDividendsCommonStock` 0000726728-26-000011 |
| Debt / real estate at cost | 41.1% | total debt / real estate at cost | `NotesPayable` 0000726728-26-000011; `SecuredDebt` 0000726728-26-000011 |
| Shares outstanding (cover page) | 932.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000726728-26-000011 |

Not reported as a number, with the reason:

- Occupancy: NOT IN XBRL: REIT occupancy is a text or table disclosure, not a us-gaap fact

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $2.08bn | $3.34bn | $4.08bn | $5.27bn | $5.75bn |
| Net income | $359.5m | $869.4m | $872.3m | $860.8m | $1.06bn |
| Real estate D&A | $897.8m | $1.67bn | $1.90bn | $2.40bn | $2.52bn |
| Operating cash flow | $1.32bn | $2.56bn | $2.96bn | $3.57bn | $3.99bn |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +28.9% a year from fiscal 2021 to 2025 ($2.08bn to $5.75bn).
- Free cash flow was $3.86bn against net income of $1.06bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 5.38x is above the median of the 5 reit companies in this set (5.02x).
- Interest coverage of 2.08x is below the median of the 5 reit companies in this set (4.35x).
- Dividends / FFO of 72.0% is above the median of the 3 reit companies in this set (69.6%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Real Estate sector research]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]
