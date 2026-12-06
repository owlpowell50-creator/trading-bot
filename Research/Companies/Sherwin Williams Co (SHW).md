---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 89800
ticker: SHW
sic: "5200"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000089800.json
---

# Sherwin Williams Co (SHW)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SHERWIN WILLIAMS CO; CIK 89800; SIC 5200
- ticker used here: SHW
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5200 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-22)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $17.53bn | revenue | `Revenues` 0000089800-19-000004 |
| Net income | $1.11bn | net_income | `NetIncomeLoss` 0000089800-19-000004 |
| Operating cash flow | $1.94bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000089800-19-000004 |
| Capital expenditure | $251.0m | capex | `PaymentsToAcquireProductiveAssets` 0000089800-19-000004 |
| Total assets | $19.13bn | assets | `Assets` 0000089800-19-000004 |
| Equity | $3.73bn | equity | `StockholdersEquity` 0000089800-19-000004 |
| Cash | $155.5m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000089800-19-000004 |
| Free cash flow | $1.69bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000089800-19-000004; `PaymentsToAcquireProductiveAssets` 0000089800-19-000004 |
| Total debt | $9.02bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000089800-19-000004; `LongTermDebtCurrent` 0000089800-19-000004 |
| Net margin | 6.3% | net income / revenue | `NetIncomeLoss` 0000089800-19-000004; `Revenues` 0000089800-19-000004 |
| Gross margin | 42.3% | gross profit / revenue | `GrossProfit` 0000089800-19-000004; `Revenues` 0000089800-19-000004 |
| Operating margin | 14.9% | operating income / revenue | `OperatingIncomeLoss` 0000089800-19-000004; `Revenues` 0000089800-19-000004 |
| Revenue growth | 17.0% | revenue / prior-year revenue - 1 | `Revenues` 0000089800-19-000004; `Revenues` 0000089800-19-000004 |
| EBITDA | $2.89bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000089800-19-000004; `Depreciation` 0000089800-19-000004 |
| Debt / EBITDA | 3.12x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000089800-19-000004; `LongTermDebtCurrent` 0000089800-19-000004 |
| Interest coverage | 7.12x | operating income / interest expense | `OperatingIncomeLoss` 0000089800-19-000004; `InterestExpense` 0000089800-19-000004 |
| Operating cash flow / debt | 21.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000089800-19-000004; `LongTermDebtNoncurrent` 0000089800-19-000004 |
| Long-term debt / equity | 2.42x | total debt / equity | `LongTermDebtNoncurrent` 0000089800-19-000004; `LongTermDebtCurrent` 0000089800-19-000004 |
| Inventory days | 65 days | inventory / cost of revenue x 365 | `InventoryNet` 0000089800-19-000004; `CostOfRevenue` 0000089800-19-000004 |
| Receivable days | 42 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000089800-19-000004; `Revenues` 0000089800-19-000004 |
| Shares outstanding (cover page) | 92.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000089800-19-000004 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-12-31

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $11.13bn | $11.34bn | $11.86bn | $14.98bn | $17.53bn |
| Net income | $865.9m | $1.05bn | $1.13bn | $1.73bn | $1.11bn |
| Operating cash flow | $1.08bn | $1.45bn | $1.31bn | $1.88bn | $1.94bn |
| Capex | $200.5m | $234.3m | $239.0m | $222.8m | $251.0m |
| Long-term debt | $1.12bn | $1.91bn | $1.21bn | $9.89bn | $8.71bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +12.0% a year from fiscal 2014 to 2018 ($11.13bn to $17.53bn).
- Free cash flow was $1.69bn against net income of $1.11bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLY | 2019-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
