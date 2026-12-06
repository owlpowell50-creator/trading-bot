---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 949870
ticker: SAM
sic: "2082"
research_profile: CONSUMER_STAPLES
as_of: 2019-06-28
fiscal_year: 2018-12-29
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000949870.json
---

# Boston Beer Co Inc (SAM)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: BOSTON BEER CO INC; CIK 949870; SIC 2082
- ticker used here: SAM
- research profile: **CONSUMER_STAPLES** (SIC 2082 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2018-12-29 (10-K filed 2019-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $995.6m | revenue | `Revenues` 0001193125-19-045425 |
| Net income | $92.7m | net_income | `NetIncomeLoss` 0001193125-19-045425 |
| Operating cash flow | $163.4m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-19-045425 |
| Capital expenditure | $55.5m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-19-045425 |
| Total assets | $639.9m | assets | `Assets` 0001193125-19-045425 |
| Equity | $460.3m | equity | `StockholdersEquity` 0001193125-19-045425 |
| Cash | $108.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-19-045425 |
| Free cash flow | $108.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-19-045425; `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-19-045425 |
| Total debt | $0 | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `LineOfCredit` 0001193125-19-045425 |
| Net margin | 9.3% | net income / revenue | `NetIncomeLoss` 0001193125-19-045425; `Revenues` 0001193125-19-045425 |
| Gross margin | 51.4% | gross profit / revenue | `GrossProfit` 0001193125-19-045425; `Revenues` 0001193125-19-045425 |
| Operating margin | 11.6% | operating income / revenue | `OperatingIncomeLoss` 0001193125-19-045425; `Revenues` 0001193125-19-045425 |
| Revenue growth | 15.4% | revenue / prior-year revenue - 1 | `Revenues` 0001193125-19-045425; `Revenues` 0001193125-19-045425 |
| EBITDA | $167.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-19-045425; `DepreciationDepletionAndAmortization` 0001193125-19-045425 |
| Debt / EBITDA | 0.00x | total debt / EBITDA | `LineOfCredit` 0001193125-19-045425; `OperatingIncomeLoss` 0001193125-19-045425 |
| Long-term debt / equity | 0.00x | total debt / equity | `LineOfCredit` 0001193125-19-045425; `StockholdersEquity` 0001193125-19-045425 |
| Inventory days | 53 days | inventory / cost of revenue x 365 | `InventoryNet` 0001193125-19-045425; `CostOfGoodsAndServicesSold` 0001193125-19-045425 |
| Receivable days | 12 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001193125-19-045425; `Revenues` 0001193125-19-045425 |

Not reported as a number, with the reason:

- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Dividend payout: UNAVAILABLE: no dividends or net income
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-12-29
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2014-12-27 | 2015-12-26 | 2016 | 2017-12-30 | 2018-12-29 |
|---|---|---|---|---|---|
| Revenue | $903.0m | $959.9m | $906.4m | $863.0m | $995.6m |
| Net income | $90.7m | $98.4m | $87.3m | $99.0m | $92.7m |
| Operating cash flow | $141.2m | $168.7m | $154.2m | $136.0m | $163.4m |
| Capex | $151.8m | $74.2m | $49.9m | $33.0m | $55.5m |
| Long-term debt | $528,000 | $471,000 | $411,000 | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.5% a year from fiscal 2014 to 2018 ($903.0m to $995.6m).
- Free cash flow was $108.0m against net income of $92.7m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2016-12-31: the map picks Revenues 906,446,000; RevenueFromContractWithCustomerIncludingAssessedTax 968,994,000 (+6.9%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- **PRIORITY_PICKS_SMALLER**: year ending 2017-12-30: the map picks Revenues 862,992,000; RevenueFromContractWithCustomerIncludingAssessedTax 921,736,000 (+6.8%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- **PRIORITY_PICKS_SMALLER**: year ending 2018-12-29: the map picks Revenues 995,649,000; RevenueFromContractWithCustomerIncludingAssessedTax 1,057,495,000 (+6.2%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of SAM cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLP | 2019-06-28 | NO TRADE | G3 track record not validated | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
