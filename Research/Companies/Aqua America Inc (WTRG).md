---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 78128
ticker: WTRG
sic: "4941"
research_profile: UTILITY
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLU/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000078128.json
---

# Aqua America Inc (WTRG)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLU/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AQUA AMERICA INC; CIK 78128; SIC 4941
- ticker used here: WTRG
- research profile: **UTILITY** (SIC 4941 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $838.1m | revenue | `Revenues` 0000078128-19-000002 |
| Net income | $192.0m | net_income | `NetIncomeLoss` 0000078128-19-000002 |
| Operating cash flow | $368.5m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000078128-19-000002 |
| Capital expenditure | $495.7m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000078128-19-000002 |
| Total assets | $6.96bn | assets | `Assets` 0000078128-19-000002 |
| Equity | $2.01bn | equity | `StockholdersEquity` 0000078128-19-000002 |
| Cash | $3.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000078128-19-000002 |
| Free cash flow | -$127.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000078128-19-000002; `PaymentsToAcquirePropertyPlantAndEquipment` 0000078128-19-000002 |
| Total debt | $2.54bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000078128-19-000002; `LongTermDebtCurrent` 0000078128-19-000002 |
| Net margin | 22.9% | net income / revenue | `NetIncomeLoss` 0000078128-19-000002; `Revenues` 0000078128-19-000002 |
| Operating margin | 38.6% | operating income / revenue | `OperatingIncomeLoss` 0000078128-19-000002; `Revenues` 0000078128-19-000002 |
| Revenue growth | 3.5% | revenue / prior-year revenue - 1 | `Revenues` 0000078128-19-000002; `Revenues` 0000078128-19-000002 |
| EBITDA | $469.9m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000078128-19-000002; `DepreciationDepletionAndAmortization` 0000078128-19-000002 |
| Debt / EBITDA | 5.41x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000078128-19-000002; `LongTermDebtCurrent` 0000078128-19-000002 |
| Interest coverage | 3.27x | operating income / interest expense | `OperatingIncomeLoss` 0000078128-19-000002; `InterestExpense` 0000078128-19-000002 |
| Operating cash flow / debt | 14.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000078128-19-000002; `LongTermDebtNoncurrent` 0000078128-19-000002 |
| Long-term debt / equity | 1.27x | total debt / equity | `LongTermDebtNoncurrent` 0000078128-19-000002; `LongTermDebtCurrent` 0000078128-19-000002 |
| Capex / depreciation | 3.38x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000078128-19-000002; `DepreciationDepletionAndAmortization` 0000078128-19-000002 |
| Capex / operating cash flow | 134.5% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000078128-19-000002; `NetCashProvidedByUsedInOperatingActivities` 0000078128-19-000002 |
| Capex / revenue | 59.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000078128-19-000002; `Revenues` 0000078128-19-000002 |
| Dividend payout | 78.5% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000078128-19-000002; `NetIncomeLoss` 0000078128-19-000002 |
| Shares outstanding (cover page) | 178.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000078128-19-000002 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $779.9m | $814.2m | $819.9m | $809.5m | $838.1m |
| Net income | $233.2m | $201.8m | $234.2m | $239.7m | $192.0m |
| Operating cash flow | $364.9m | $370.8m | $396.2m | $381.3m | $368.5m |
| Capex | $328.6m | $364.7m | $383.0m | $478.1m | $495.7m |
| Long-term debt | $1.56bn | $1.72bn | $1.74bn | $2.01bn | $2.40bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +1.8% a year from fiscal 2014 to 2018 ($779.9m to $838.1m).
- Free cash flow was -$127.2m against net income of $192.0m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 5.41x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 3.27x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLU | 2019-06-28 | NO TRADE | G3 track record not validated | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
