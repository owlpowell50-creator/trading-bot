---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 910406
ticker: HAIN
sic: "2000"
research_profile: CONSUMER_STAPLES
as_of: 2017-09-29
fiscal_year: 2017-06-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000910406.json
---

# Hain Celestial Group Inc (HAIN)

> [!info] Built only from SEC filings filed on or before 2017-09-29 (source: `data/fb64/cases/FB64-A-2017-09-29-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HAIN CELESTIAL GROUP INC; CIK 910406; SIC 2000
- ticker used here: HAIN
- research profile: **CONSUMER_STAPLES** (SIC 2000 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2017-06-30 (10-K filed 2017-09-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.85bn | revenue | `Revenues` 0000910406-17-000071 |
| Net income | $67.4m | net_income | `NetIncomeLoss` 0000910406-17-000071 |
| Operating cash flow | $216.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000910406-17-000071 |
| Total assets | $2.93bn | assets | `Assets` 0000910406-17-000071 |
| Equity | $1.71bn | equity | `StockholdersEquity` 0000910406-17-000071 |
| Cash | $147.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000910406-17-000071 |
| Free cash flow | $216.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000910406-17-000071 |
| Total debt | $750.1m | LongTermDebt | `LongTermDebt` 0000910406-17-000071 |
| Net margin | 2.4% | net income / revenue | `NetIncomeLoss` 0000910406-17-000071; `Revenues` 0000910406-17-000071 |
| Gross margin | 19.0% | gross profit / revenue | `GrossProfit` 0000910406-17-000071; `Revenues` 0000910406-17-000071 |
| Operating margin | 3.9% | operating income / revenue | `OperatingIncomeLoss` 0000910406-17-000071; `Revenues` 0000910406-17-000071 |
| Revenue growth | -1.1% | revenue / prior-year revenue - 1 | `Revenues` 0000910406-17-000071; `Revenues` 0000910406-17-000071 |
| EBITDA | $179.5m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000910406-17-000071; `DepreciationDepletionAndAmortization` 0000910406-17-000071 |
| Debt / EBITDA | 4.18x | total debt / EBITDA | `LongTermDebt` 0000910406-17-000071; `OperatingIncomeLoss` 0000910406-17-000071 |
| Operating cash flow / debt | 28.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000910406-17-000071; `LongTermDebt` 0000910406-17-000071 |
| Long-term debt / equity | 0.44x | total debt / equity | `LongTermDebt` 0000910406-17-000071; `StockholdersEquity` 0000910406-17-000071 |
| Inventory days | 67 days | inventory / cost of revenue x 365 | `InventoryNet` 0000910406-17-000071; `CostOfGoodsAndServicesSold` 0000910406-17-000071 |
| Receivable days | 32 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000910406-17-000071; `Revenues` 0000910406-17-000071 |
| Shares outstanding (cover page) | 103.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000910406-17-000071 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2017-06-30
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Dividend payout: UNAVAILABLE: no dividends or net income
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-06-30

## Five fiscal years

| Item | 2013-06-30 | 2014-06-30 | 2015-06-30 | 2016-06-30 | 2017-06-30 |
|---|---|---|---|---|---|
| Revenue | $1.73bn | $2.11bn | $2.61bn | $2.89bn | $2.85bn |
| Net income | $114.7m | $129.9m | $165.0m | $47.4m | $67.4m |
| Operating cash flow | $121.0m | $184.8m | $185.5m | $206.6m | $216.6m |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $653.5m | $767.8m | $812.6m | $836.2m | $740.3m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +13.2% a year from fiscal 2013 to 2017 ($1.73bn to $2.85bn).
- Free cash flow was $216.6m against net income of $67.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLP | 2017-09-29 | NO TRADE | G2 two negative lines | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
