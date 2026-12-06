---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 93410
ticker: CVX
sic: "2911"
research_profile: ENERGY_PRODUCER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb68/sec/CIK0000093410.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000093410.json
---

# Chevron Corp (CVX)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000093410.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CHEVRON CORP; CIK 93410; SIC 2911 (Petroleum Refining); fiscal year ends 12-31
- ticker used here: CVX; tickers on file now: CVX
- names on file over time: CHEVRONTEXACO CORP (2001-11-01 to 2005-05-04). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **ENERGY_PRODUCER** (SIC 2911 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $189.03bn | revenue | `Revenues` 0000093410-26-000078 |
| Net income | $12.30bn | net_income | `NetIncomeLoss` 0000093410-26-000078 |
| Operating cash flow | $33.94bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000093410-26-000078 |
| Capital expenditure | $17.35bn | capex | `PaymentsToAcquireProductiveAssets` 0000093410-26-000078 |
| Total assets | $324.01bn | assets | `Assets` 0000093410-26-000078 |
| Equity | $186.45bn | equity | `StockholdersEquity` 0000093410-26-000078 |
| Cash | $7.29bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000093410-26-000078 |
| Free cash flow | $16.59bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000093410-26-000078; `PaymentsToAcquireProductiveAssets` 0000093410-26-000078 |
| Total debt | $42.13bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000093410-26-000078; `LongTermDebtCurrent` 0000093410-26-000078 |
| Net margin | 6.5% | net income / revenue | `NetIncomeLoss` 0000093410-26-000078; `Revenues` 0000093410-26-000078 |
| Gross margin | 42.8% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000093410-26-000078; `CostOfGoodsAndServicesSold` 0000093410-26-000078 |
| Revenue growth | -6.8% | revenue / prior-year revenue - 1 | `Revenues` 0000093410-26-000078; `Revenues` 0000093410-26-000078 |
| EBITDA | $41.09bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpenseDebt` 0000093410-26-000078; `DepreciationDepletionAndAmortization` 0000093410-26-000078 |
| Debt / EBITDA | 1.03x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000093410-26-000078; `LongTermDebtCurrent` 0000093410-26-000078 |
| Interest coverage | 17.22x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpenseDebt` 0000093410-26-000078; `InterestExpenseDebt` 0000093410-26-000078 |
| Operating cash flow / debt | 80.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000093410-26-000078; `LongTermDebtAndCapitalLeaseObligations` 0000093410-26-000078 |
| Long-term debt / equity | 0.23x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000093410-26-000078; `LongTermDebtCurrent` 0000093410-26-000078 |
| Capex / depreciation | 0.86x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000093410-26-000078; `DepreciationDepletionAndAmortization` 0000093410-26-000078 |
| Capex / operating cash flow | 51.1% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000093410-26-000078; `NetCashProvidedByUsedInOperatingActivities` 0000093410-26-000078 |
| Capex / revenue | 9.2% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000093410-26-000078; `Revenues` 0000093410-26-000078 |
| Dividend payout | 103.7% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000093410-26-000078; `NetIncomeLoss` 0000093410-26-000078 |
| Shares outstanding (cover page) | 1,995.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000093410-26-000078 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $162.47bn | $246.25bn | $200.95bn | $202.79bn | $189.03bn |
| Net income | $15.62bn | $35.47bn | $21.37bn | $17.66bn | $12.30bn |
| Operating cash flow | $29.19bn | $49.60bn | $35.61bn | $31.49bn | $33.94bn |
| Capex | $8.06bn | $11.97bn | $15.83bn | $16.45bn | $17.35bn |
| Long-term debt | $25.68bn | $21.38bn | $20.31bn | $20.14bn | $39.78bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.9% a year from fiscal 2021 to 2025 ($162.47bn to $189.03bn).
- Free cash flow was $16.59bn against net income of $12.30bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 1.03x is above the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 17.22x is at the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[Financial data defect registry]]
