---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 77476
ticker: PEP
sic: "2080"
research_profile: CONSUMER_STAPLES
as_of: 2019-12-31
fiscal_year: 2018-12-29
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000077476.json
---

# Pepsico Inc (PEP)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: PEPSICO INC; CIK 77476; SIC 2080
- ticker used here: PEP
- research profile: **CONSUMER_STAPLES** (SIC 2080 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2018-12-29 (10-K filed 2019-02-15)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $64.66bn | revenue | `Revenues` 0000077476-19-000017 |
| Net income | $12.52bn | net_income | `NetIncomeLoss` 0000077476-19-000017 |
| Operating cash flow | $9.41bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000077476-19-000017 |
| Capital expenditure | $3.28bn | capex | `PaymentsToAcquireProductiveAssets` 0000077476-19-000017 |
| Total assets | $77.65bn | assets | `Assets` 0000077476-19-000017 |
| Equity | $14.52bn | equity | `StockholdersEquity` 0000077476-19-000017 |
| Cash | $8.72bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000077476-19-000017 |
| Free cash flow | $6.13bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000077476-19-000017; `PaymentsToAcquireProductiveAssets` 0000077476-19-000017 |
| Total debt | $32.32bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000077476-19-000017; `DebtCurrent` 0000077476-19-000017 |
| Net margin | 19.4% | net income / revenue | `NetIncomeLoss` 0000077476-19-000017; `Revenues` 0000077476-19-000017 |
| Gross margin | 54.6% | gross profit / revenue | `GrossProfit` 0000077476-19-000017; `Revenues` 0000077476-19-000017 |
| Operating margin | 15.6% | operating income / revenue | `OperatingIncomeLoss` 0000077476-19-000017; `Revenues` 0000077476-19-000017 |
| Revenue growth | 1.8% | revenue / prior-year revenue - 1 | `Revenues` 0000077476-19-000017; `Revenues` 0000077476-19-000017 |
| EBITDA | $12.51bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000077476-19-000017; `DepreciationDepletionAndAmortization` 0000077476-19-000017 |
| Debt / EBITDA | 2.58x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000077476-19-000017; `DebtCurrent` 0000077476-19-000017 |
| Interest coverage | 6.63x | operating income / interest expense | `OperatingIncomeLoss` 0000077476-19-000017; `InterestExpense` 0000077476-19-000017 |
| Operating cash flow / debt | 29.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000077476-19-000017; `LongTermDebtNoncurrent` 0000077476-19-000017 |
| Long-term debt / equity | 2.23x | total debt / equity | `LongTermDebtNoncurrent` 0000077476-19-000017; `DebtCurrent` 0000077476-19-000017 |
| Dividend payout | 39.4% | dividends paid / net income | `PaymentsOfDividends` 0000077476-19-000017; `NetIncomeLoss` 0000077476-19-000017 |
| Inventory days | 39 days | inventory / cost of revenue x 365 | `InventoryNet` 0000077476-19-000017; `CostOfGoodsAndServicesSold` 0000077476-19-000017 |
| Shares outstanding (cover page) | 1,404.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000077476-19-000017 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-12-29

## Five fiscal years

| Item | 2014-12-27 | 2015-12-26 | 2016 | 2017-12-30 | 2018-12-29 |
|---|---|---|---|---|---|
| Revenue | $66.68bn | $63.06bn | $62.80bn | $63.52bn | $64.66bn |
| Net income | $6.51bn | $5.45bn | $6.33bn | $4.86bn | $12.52bn |
| Operating cash flow | $10.51bn | $10.86bn | $10.66bn | $10.03bn | $9.41bn |
| Capex | $2.86bn | $2.76bn | $3.04bn | $2.97bn | $3.28bn |
| Long-term debt | $23.82bn | $29.21bn | $30.05bn | $33.80bn | $28.30bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -0.8% a year from fiscal 2014 to 2018 ($66.68bn to $64.66bn).
- Free cash flow was $6.13bn against net income of $12.52bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLP | 2019-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
