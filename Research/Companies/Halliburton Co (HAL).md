---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 45012
ticker: HAL
sic: "1389"
research_profile: ENERGY_PRODUCER
as_of: 2017-09-29
fiscal_year: 2016-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000045012.json
---

# Halliburton Co (HAL)

> [!info] Built only from SEC filings filed on or before 2017-09-29 (source: `data/fb64/cases/FB64-A-2017-09-29-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HALLIBURTON CO; CIK 45012; SIC 1389
- ticker used here: HAL
- research profile: **ENERGY_PRODUCER** (SIC 1389 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-07)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $15.89bn | revenue | `SalesRevenueNet` 0000045012-17-000047 |
| Net income | -$5.76bn | net_income | `NetIncomeLoss` 0000045012-17-000047 |
| Operating cash flow | -$1.70bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000045012-17-000047 |
| Capital expenditure | $798.0m | capex | `PaymentsToAcquireProductiveAssets` 0000045012-17-000047 |
| Total assets | $27.00bn | assets | `Assets` 0000045012-17-000047 |
| Equity | $9.41bn | equity | `StockholdersEquity` 0000045012-17-000047 |
| Cash | $4.01bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000045012-17-000047 |
| Free cash flow | -$2.50bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000045012-17-000047; `PaymentsToAcquireProductiveAssets` 0000045012-17-000047 |
| Total debt | $12.38bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000045012-17-000047; `LongTermDebtCurrent` 0000045012-17-000047 |
| Net margin | -36.3% | net income / revenue | `NetIncomeLoss` 0000045012-17-000047; `SalesRevenueNet` 0000045012-17-000047 |
| Gross margin | 76.3% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `SalesRevenueNet` 0000045012-17-000047; `CostOfGoodsSold` 0000045012-17-000047 |
| Operating margin | -42.7% | operating income / revenue | `OperatingIncomeLoss` 0000045012-17-000047; `SalesRevenueNet` 0000045012-17-000047 |
| Revenue growth | -32.8% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0000045012-17-000047; `SalesRevenueNet` 0000045012-17-000047 |
| EBITDA | -$5.28bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000045012-17-000047; `DepreciationDepletionAndAmortization` 0000045012-17-000047 |
| Operating cash flow / debt | -13.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000045012-17-000047; `LongTermDebtNoncurrent` 0000045012-17-000047 |
| Long-term debt / equity | 1.32x | total debt / equity | `LongTermDebtNoncurrent` 0000045012-17-000047; `LongTermDebtCurrent` 0000045012-17-000047 |
| Capex / depreciation | 0.53x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000045012-17-000047; `DepreciationDepletionAndAmortization` 0000045012-17-000047 |
| Capex / operating cash flow | -46.9% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000045012-17-000047; `NetCashProvidedByUsedInOperatingActivities` 0000045012-17-000047 |
| Capex / revenue | 5.0% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000045012-17-000047; `SalesRevenueNet` 0000045012-17-000047 |
| Shares outstanding (cover page) | 866.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000045012-17-000047 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $28.50bn | $29.40bn | $32.87bn | $23.63bn | $15.89bn |
| Net income | $2.63bn | $2.12bn | $3.50bn | -$671.0m | -$5.76bn |
| Operating cash flow | $3.65bn | $4.45bn | $4.06bn | $2.91bn | -$1.70bn |
| Capex | $3.57bn | $2.93bn | $3.28bn | $2.18bn | $798.0m |
| Long-term debt | $4.82bn | $7.82bn | $7.76bn | $14.69bn | $12.21bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -13.6% a year from fiscal 2012 to 2016 ($28.50bn to $15.89bn).
- Free cash flow was -$2.50bn against net income of -$5.76bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLE | 2017-09-29 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
