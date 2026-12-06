---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 354707
ticker: HE
sic: "4911"
research_profile: UTILITY
as_of: 2024-09-30
fiscal_year: 2023-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb631/cases/FB631-2024-09-30-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000354707.json
---

# Hawaiian Electric Industries Inc (HE)

> [!info] Built only from SEC filings filed on or before 2024-09-30 (source: `data/fb631/cases/FB631-2024-09-30-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HAWAIIAN ELECTRIC INDUSTRIES INC; CIK 354707; SIC 4911
- ticker used here: HE
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2023-12-31 (10-K filed 2024-02-29)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.68bn | revenue | `Revenues` 0000354707-24-000012 |
| Net income | $201.1m | net_income | `NetIncomeLoss` 0000354707-24-000012 |
| Operating cash flow | $551.5m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000354707-24-000012 |
| Capital expenditure | $448.3m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000354707-24-000012 |
| Total assets | $17.24bn | assets | `Assets` 0000354707-24-000012 |
| Equity | $2.34bn | equity | `StockholdersEquity` 0000354707-24-000012 |
| Cash | $679.5m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000354707-24-000012 |
| Free cash flow | $103.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000354707-24-000012; `PaymentsToAcquirePropertyPlantAndEquipment` 0000354707-24-000012 |
| Total debt | $2.84bn | LongTermDebt | `LongTermDebt` 0000354707-24-000012 |
| Net margin | 5.5% | net income / revenue | `NetIncomeLoss` 0000354707-24-000012; `Revenues` 0000354707-24-000012 |
| Operating margin | 9.6% | operating income / revenue | `OperatingIncomeLoss` 0000354707-24-000012; `Revenues` 0000354707-24-000012 |
| Revenue growth | -1.6% | revenue / prior-year revenue - 1 | `Revenues` 0000354707-24-000012; `Revenues` 0000354707-24-000012 |
| EBITDA | $663.4m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000354707-24-000012; `DepreciationDepletionAndAmortization` 0000354707-24-000012 |
| Debt / EBITDA | 4.28x | total debt / EBITDA | `LongTermDebt` 0000354707-24-000012; `OperatingIncomeLoss` 0000354707-24-000012 |
| Interest coverage | 1.69x | operating income / interest expense | `OperatingIncomeLoss` 0000354707-24-000012; `InterestExpense` 0000354707-24-000012 |
| Operating cash flow / debt | 19.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000354707-24-000012; `LongTermDebt` 0000354707-24-000012 |
| Long-term debt / equity | 1.21x | total debt / equity | `LongTermDebt` 0000354707-24-000012; `StockholdersEquity` 0000354707-24-000012 |
| Capex / depreciation | 1.44x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000354707-24-000012; `DepreciationDepletionAndAmortization` 0000354707-24-000012 |
| Capex / operating cash flow | 81.3% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000354707-24-000012; `NetCashProvidedByUsedInOperatingActivities` 0000354707-24-000012 |
| Capex / revenue | 12.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000354707-24-000012; `Revenues` 0000354707-24-000012 |
| Dividend payout | 56.2% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000354707-24-000012; `NetIncomeLoss` 0000354707-24-000012 |
| Shares outstanding (cover page) | 110.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000354707-24-000012 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|
| Revenue | $2.87bn | $2.58bn | $2.85bn | $3.74bn | $3.68bn |
| Net income | $219.8m | $199.7m | $248.1m | $243.0m | $201.1m |
| Operating cash flow | $512.5m | $429.4m | $375.7m | $454.5m | $551.5m |
| Capex | $457.5m | $383.9m | $314.5m | $344.0m | $448.3m |
| Long-term debt | $1.96bn | $2.12bn | $2.32bn | $2.38bn | $2.84bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.4% a year from fiscal 2019 to 2023 ($2.87bn to $3.68bn).
- Free cash flow was $103.2m against net income of $201.1m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.28x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 1.69x is below the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2024-09-30-S3 | 2024-09-30 | NO TRADE | FB63.1 case | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
