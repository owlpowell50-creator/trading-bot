---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 91142
ticker: AOS
sic: "3630"
research_profile: INDUSTRIAL
as_of: 2017-09-29
fiscal_year: 2016-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000091142.json
---

# Smith A O Corp (AOS)

> [!info] Built only from SEC filings filed on or before 2017-09-29 (source: `data/fb64/cases/FB64-A-2017-09-29-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SMITH A O CORP; CIK 91142; SIC 3630
- ticker used here: AOS
- research profile: **INDUSTRIAL** (SIC 3630 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.69bn | revenue | `SalesRevenueGoodsNet` 0001193125-17-047795 |
| Net income | $326.5m | net_income | `NetIncomeLoss` 0001193125-17-047795 |
| Operating cash flow | $446.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047795 |
| Capital expenditure | $80.7m | capex | `PaymentsToAcquireProductiveAssets` 0001193125-17-047795 |
| Total assets | $2.89bn | assets | `Assets` 0001193125-17-047795 |
| Equity | $1.52bn | equity | `StockholdersEquity` 0001193125-17-047795 |
| Cash | $330.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-17-047795 |
| Free cash flow | $365.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047795; `PaymentsToAcquireProductiveAssets` 0001193125-17-047795 |
| Total debt | $323.6m | LongTermDebt | `LongTermDebt` 0001193125-17-047795 |
| Net margin | 12.2% | net income / revenue | `NetIncomeLoss` 0001193125-17-047795; `SalesRevenueGoodsNet` 0001193125-17-047795 |
| Gross margin | 41.7% | gross profit / revenue | `GrossProfit` 0001193125-17-047795; `SalesRevenueGoodsNet` 0001193125-17-047795 |
| Operating margin | 19.2% | operating income / revenue | `OperatingIncomeLoss` 0001193125-17-047795; `SalesRevenueGoodsNet` 0001193125-17-047795 |
| Revenue growth | 5.9% | revenue / prior-year revenue - 1 | `SalesRevenueGoodsNet` 0001193125-17-047795; `SalesRevenueGoodsNet` 0001193125-17-047795 |
| EBITDA | $580.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-17-047795; `DepreciationDepletionAndAmortization` 0001193125-17-047795 |
| Debt / EBITDA | 0.56x | total debt / EBITDA | `LongTermDebt` 0001193125-17-047795; `OperatingIncomeLoss` 0001193125-17-047795 |
| Interest coverage | 70.55x | operating income / interest expense | `OperatingIncomeLoss` 0001193125-17-047795; `InterestExpense` 0001193125-17-047795 |
| Operating cash flow / debt | 138.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047795; `LongTermDebt` 0001193125-17-047795 |
| Long-term debt / equity | 0.21x | total debt / equity | `LongTermDebt` 0001193125-17-047795; `StockholdersEquity` 0001193125-17-047795 |
| Capex / depreciation | 1.24x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001193125-17-047795; `DepreciationDepletionAndAmortization` 0001193125-17-047795 |
| Capex / operating cash flow | 18.1% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001193125-17-047795; `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047795 |
| Capex / revenue | 3.0% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001193125-17-047795; `SalesRevenueGoodsNet` 0001193125-17-047795 |
| Inventory days | 59 days | inventory / cost of revenue x 365 | `InventoryNet` 0001193125-17-047795; `CostOfGoodsSold` 0001193125-17-047795 |
| Shares outstanding (cover page) | 75.7m shares | sum of the cover-page counts per class | `EntityCommonStockSharesOutstanding` 0001193125-15-284570 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2016-12-31

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $1.94bn | $2.15bn | $2.36bn | $2.54bn | $2.69bn |
| Net income | $158.7m | $169.7m | $207.8m | $282.9m | $326.5m |
| Operating cash flow | $143.8m | $279.6m | $264.0m | $351.7m | $446.6m |
| Capex | $69.9m | $97.7m | $86.1m | $72.7m | $80.7m |
| Long-term debt | $225.1m | $177.7m | $210.1m | $236.1m | $316.4m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +8.5% a year from fiscal 2012 to 2016 ($1.94bn to $2.69bn).
- Free cash flow was $365.9m against net income of $326.5m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 0.56x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 70.55x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 41.7% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of AOS cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLK | 2017-09-29 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
