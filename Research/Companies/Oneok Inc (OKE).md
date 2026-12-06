---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1039684
ticker: OKE
sic: "4923"
research_profile: UTILITY
as_of: 2018-12-31
fiscal_year: 2017-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLU/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001039684.json
---

# Oneok Inc (OKE)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLU/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ONEOK INC /NEW/; CIK 1039684; SIC 4923
- ticker used here: OKE
- research profile: **UTILITY** (SIC 4923 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2017-12-31 (10-K filed 2018-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $12.17bn | revenue | `Revenues` 0001039684-18-000021 |
| Net income | $387.8m | net_income | `NetIncomeLoss` 0001039684-18-000021 |
| Operating cash flow | $1.32bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001039684-18-000021 |
| Capital expenditure | $512.4m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001039684-18-000021 |
| Total assets | $16.85bn | assets | `Assets` 0001039684-18-000021 |
| Equity | $5.53bn | equity | `StockholdersEquity` 0001039684-18-000021 |
| Cash | $37.2m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001039684-18-000021 |
| Free cash flow | $803.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001039684-18-000021; `PaymentsToAcquirePropertyPlantAndEquipment` 0001039684-18-000021 |
| Total debt | $8.52bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001039684-18-000021; `LongTermDebtCurrent` 0001039684-18-000021 |
| Net margin | 3.2% | net income / revenue | `NetIncomeLoss` 0001039684-18-000021; `Revenues` 0001039684-18-000021 |
| Gross margin | 21.7% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001039684-18-000021; `CostOfRevenue` 0001039684-18-000021 |
| Operating margin | 11.3% | operating income / revenue | `OperatingIncomeLoss` 0001039684-18-000021; `Revenues` 0001039684-18-000021 |
| Revenue growth | 36.5% | revenue / prior-year revenue - 1 | `Revenues` 0001039684-18-000021; `Revenues` 0001039684-18-000021 |
| EBITDA | $1.79bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001039684-18-000021; `DepreciationDepletionAndAmortization` 0001039684-18-000021 |
| Debt / EBITDA | 4.77x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001039684-18-000021; `LongTermDebtCurrent` 0001039684-18-000021 |
| Interest coverage | 2.84x | operating income / interest expense | `OperatingIncomeLoss` 0001039684-18-000021; `InterestExpense` 0001039684-18-000021 |
| Operating cash flow / debt | 15.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001039684-18-000021; `LongTermDebtNoncurrent` 0001039684-18-000021 |
| Long-term debt / equity | 1.54x | total debt / equity | `LongTermDebtNoncurrent` 0001039684-18-000021; `LongTermDebtCurrent` 0001039684-18-000021 |
| Capex / depreciation | 1.26x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001039684-18-000021; `DepreciationDepletionAndAmortization` 0001039684-18-000021 |
| Capex / operating cash flow | 39.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001039684-18-000021; `NetCashProvidedByUsedInOperatingActivities` 0001039684-18-000021 |
| Capex / revenue | 4.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001039684-18-000021; `Revenues` 0001039684-18-000021 |
| Dividend payout | 213.9% | dividends paid / net income | `PaymentsOfDividends` 0001039684-18-000021; `NetIncomeLoss` 0001039684-18-000021 |
| Shares outstanding (cover page) | 410.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001039684-18-000021 |

Not reported as a number, with the reason:

- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| Revenue | $11.87bn | $12.20bn | $7.76bn | $8.92bn | $12.17bn |
| Net income | $266.5m | $314.1m | $245.0m | $352.0m | $387.8m |
| Operating cash flow | $1.29bn | $1.29bn | $1.02bn | $1.35bn | $1.32bn |
| Capex | $2.26bn | $1.78bn | $1.19bn | $624.6m | $512.4m |
| Long-term debt | $7.75bn | $7.15bn | $8.32bn | $7.92bn | $8.09bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.6% a year from fiscal 2013 to 2017 ($11.87bn to $12.17bn).
- Free cash flow was $803.0m against net income of $387.8m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 4.77x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.84x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLU | 2018-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
