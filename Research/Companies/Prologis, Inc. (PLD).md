---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1045609
ticker: PLD
sic: "6798"
research_profile: REIT
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/real-estate
  - type/company
sources:
  - data/fb68/sec/CIK0001045609.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001045609.json
---

# Prologis, Inc. (PLD)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001045609.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Prologis, Inc.; CIK 1045609; SIC 6798 (Real Estate Investment Trusts); fiscal year ends 12-31
- ticker used here: PLD; tickers on file now: PLD
- names on file over time: AMB PROPERTY CORP (1997-10-28 to 2011-06-03). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **REIT** (SIC 6798 -> REIT)
- methods: [[A REIT's earnings are measured as funds from operations, not net income]]
- not computed on purpose: net_margin (real estate depreciation makes net income understate cash earnings); pe_ratio (use price / FFO; depreciation of property is not an economic cost in the same way); dividend_payout (a REIT pays out more than its net income by design; payout is measured against FFO)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $8.79bn | revenue | `Revenues` 0001193125-26-051453 |
| Net income | $3.33bn | net_income | `NetIncomeLoss` 0001193125-26-051453 |
| Operating cash flow | $5.01bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051453 |
| Capital expenditure | $1.80bn | capex | `PaymentsToAcquireRealEstate` 0001193125-26-051453 |
| Total assets | $98.72bn | assets | `Assets` 0001193125-26-051453 |
| Equity | $53.19bn | equity | `StockholdersEquity` 0001193125-26-051453 |
| Cash | $1.15bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-26-051453 |
| Free cash flow | $3.21bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051453; `PaymentsToAcquireRealEstate` 0001193125-26-051453 |
| Total debt | $35.04bn | LongTermDebt | `LongTermDebt` 0001193125-26-051453 |
| EBITDA | $6.98bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-26-051453; `DepreciationAndAmortization` 0001193125-26-051453 |
| Debt / EBITDA | 5.02x | total debt / EBITDA | `LongTermDebt` 0001193125-26-051453; `OperatingIncomeLoss` 0001193125-26-051453 |
| Interest coverage | 4.35x | operating income / interest expense | `OperatingIncomeLoss` 0001193125-26-051453; `InterestExpense` 0001193125-26-051453 |
| Operating cash flow / debt | 14.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-051453; `LongTermDebt` 0001193125-26-051453 |
| Long-term debt / equity | 0.66x | total debt / equity | `LongTermDebt` 0001193125-26-051453; `StockholdersEquity` 0001193125-26-051453 |
| FFO (Nareit definition, consolidated) | $5.95bn | Nareit FFO: net income + real estate depreciation and amortisation - gains on sale + impairments (from consolidated figures; the company's own FFO also adjusts for joint ventures and non-controlling interests) | `NetIncomeLossAvailableToCommonStockholdersBasic` 0001193125-26-051453; `DepreciationAndAmortization` 0001193125-26-051453 |
| FFO per diluted share | $6.22 | FFO / diluted weighted shares | `WeightedAverageNumberOfDilutedSharesOutstanding` 0001193125-26-051453 |
| Dividends / FFO | 63.3% | dividends paid / FFO | `PaymentsOfDividends` 0001193125-26-051453 |
| Debt / real estate at cost | 36.8% | total debt / real estate at cost | `LongTermDebt` 0001193125-26-051453; `RealEstateInvestmentPropertyAtCost` 0001193125-26-051453 |
| Shares outstanding (cover page) | 929.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-26-051453 |

Not reported as a number, with the reason:

- Occupancy: NOT IN XBRL: REIT occupancy is a text or table disclosure, not a us-gaap fact

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $4.76bn | $5.97bn | $8.02bn | $8.20bn | $8.79bn |
| Net income | $2.94bn | $3.36bn | $3.06bn | $3.73bn | $3.33bn |
| Real estate D&A | $1.58bn | $1.81bn | $2.48bn | $2.58bn | $2.63bn |
| Operating cash flow | $3.00bn | $4.13bn | $5.37bn | $4.91bn | $5.01bn |
| Long-term debt | $215.3m | $23.88bn | $29.00bn | $30.88bn | $35.04bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +16.6% a year from fiscal 2021 to 2025 ($4.76bn to $8.79bn).
- Free cash flow was $3.21bn against net income of $3.33bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 5.02x is at the median of the 5 reit companies in this set (5.02x).
- Interest coverage of 4.35x is at the median of the 5 reit companies in this set (4.35x).
- Dividends / FFO of 63.3% is below the median of the 3 reit companies in this set (69.6%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Real Estate sector research]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]
