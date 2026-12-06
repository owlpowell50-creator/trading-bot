---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1711269
ticker: EVRG
sic: "4931"
research_profile: UTILITY
as_of: 2025-09-30
fiscal_year: 2024-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb631/cases/FB631-2025-09-30-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001711269.json
---

# Evergy, Inc. (EVRG)

> [!info] Built only from SEC filings filed on or before 2025-09-30 (source: `data/fb631/cases/FB631-2025-09-30-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Evergy, Inc.; CIK 1711269; SIC 4931
- ticker used here: EVRG
- research profile: **UTILITY** (SIC 4931 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.85bn | revenue | `Revenues` 0001711269-25-000004 |
| Net income | $873.5m | net_income | `NetIncomeLoss` 0001711269-25-000004 |
| Operating cash flow | $1.98bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001711269-25-000004 |
| Capital expenditure | $2.34bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001711269-25-000004 |
| Total assets | $32.28bn | assets | `Assets` 0001711269-25-000004 |
| Equity | $9.96bn | equity | `StockholdersEquity` 0001711269-25-000004 |
| Cash | $22.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001711269-25-000004 |
| Free cash flow | -$352.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001711269-25-000004; `PaymentsToAcquirePropertyPlantAndEquipment` 0001711269-25-000004 |
| Total debt | $12.46bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001711269-25-000004; `LongTermDebtCurrent` 0001711269-25-000004 |
| Net margin | 14.9% | net income / revenue | `NetIncomeLoss` 0001711269-25-000004; `Revenues` 0001711269-25-000004 |
| Operating margin | 25.1% | operating income / revenue | `OperatingIncomeLoss` 0001711269-25-000004; `Revenues` 0001711269-25-000004 |
| Revenue growth | 6.2% | revenue / prior-year revenue - 1 | `Revenues` 0001711269-25-000004; `Revenues` 0001711269-25-000004 |
| EBITDA | $2.58bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001711269-25-000004; `DepreciationAndAmortization` 0001711269-25-000004 |
| Debt / EBITDA | 4.83x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001711269-25-000004; `LongTermDebtCurrent` 0001711269-25-000004 |
| Interest coverage | 2.61x | operating income / interest expense | `OperatingIncomeLoss` 0001711269-25-000004; `InterestExpense` 0001711269-25-000004 |
| Operating cash flow / debt | 15.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001711269-25-000004; `LongTermDebtNoncurrent` 0001711269-25-000004 |
| Long-term debt / equity | 1.25x | total debt / equity | `LongTermDebtNoncurrent` 0001711269-25-000004; `LongTermDebtCurrent` 0001711269-25-000004 |
| Capex / depreciation | 2.10x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001711269-25-000004; `DepreciationAndAmortization` 0001711269-25-000004 |
| Capex / operating cash flow | 117.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001711269-25-000004; `NetCashProvidedByUsedInOperatingActivities` 0001711269-25-000004 |
| Capex / revenue | 40.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001711269-25-000004; `Revenues` 0001711269-25-000004 |
| Dividend payout | 68.3% | dividends paid / net income | `PaymentsOfDividends` 0001711269-25-000004; `NetIncomeLoss` 0001711269-25-000004 |
| Shares outstanding (cover page) | 230.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001711269-25-000004 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | $4.91bn | $5.59bn | $5.86bn | $5.51bn | $5.85bn |
| Net income | $618.3m | $879.7m | $752.7m | $731.3m | $873.5m |
| Operating cash flow | $1.75bn | $1.35bn | $1.80bn | $1.98bn | $1.98bn |
| Capex | $1.56bn | $1.97bn | $2.17bn | $2.33bn | $2.34bn |
| Long-term debt | $9.19bn | $9.30bn | $9.91bn | $11.05bn | $11.81bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +4.4% a year from fiscal 2020 to 2024 ($4.91bn to $5.85bn).
- Free cash flow was -$352.9m against net income of $873.5m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.83x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.61x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-09-30-S2 | 2025-09-30 | NO TRADE | FB63.1 case | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
