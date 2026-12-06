---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 766421
ticker: ALK
sic: "4512"
research_profile: INDUSTRIAL
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000766421.json
---

# Alaska Air Group, Inc. (ALK)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ALASKA AIR GROUP, INC.; CIK 766421; SIC 4512
- ticker used here: ALK
- research profile: **INDUSTRIAL** (SIC 4512 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.57bn | revenue | `Revenues` 0000766421-21-000018 |
| Net income | -$1.32bn | net_income | `NetIncomeLoss` 0000766421-21-000018 |
| Operating cash flow | -$234.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000766421-21-000018 |
| Capital expenditure | $206.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000766421-21-000018 |
| Total assets | $14.05bn | assets | `Assets` 0000766421-21-000018 |
| Equity | $2.99bn | equity | `StockholdersEquity` 0000766421-21-000018 |
| Cash | $1.37bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000766421-21-000018 |
| Free cash flow | -$440.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000766421-21-000018; `PaymentsToAcquirePropertyPlantAndEquipment` 0000766421-21-000018 |
| Total debt | $3.50bn | LongTermDebt | `LongTermDebt` 0000766421-21-000018 |
| Net margin | -37.1% | net income / revenue | `NetIncomeLoss` 0000766421-21-000018; `Revenues` 0000766421-21-000018 |
| Operating margin | -49.8% | operating income / revenue | `OperatingIncomeLoss` 0000766421-21-000018; `Revenues` 0000766421-21-000018 |
| Revenue growth | -59.4% | revenue / prior-year revenue - 1 | `Revenues` 0000766421-21-000018; `Revenues` 0000766421-21-000018 |
| EBITDA | -$1.35bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000766421-21-000018; `DepreciationDepletionAndAmortization` 0000766421-21-000018 |
| Operating cash flow / debt | -6.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000766421-21-000018; `LongTermDebt` 0000766421-21-000018 |
| Long-term debt / equity | 1.17x | total debt / equity | `LongTermDebt` 0000766421-21-000018; `StockholdersEquity` 0000766421-21-000018 |
| Capex / depreciation | 0.49x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000766421-21-000018; `DepreciationDepletionAndAmortization` 0000766421-21-000018 |
| Capex / operating cash flow | -88.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000766421-21-000018; `NetCashProvidedByUsedInOperatingActivities` 0000766421-21-000018 |
| Capex / revenue | 5.8% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000766421-21-000018; `Revenues` 0000766421-21-000018 |
| Shares outstanding (cover page) | 124.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000766421-21-000018 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-12-31

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $5.92bn | $7.89bn | $8.26bn | $8.78bn | $3.57bn |
| Net income | $797.0m | $960.0m | $437.0m | $769.0m | -$1.32bn |
| Operating cash flow | $1.39bn | $1.59bn | $1.20bn | $1.72bn | -$234.0m |
| Capex | $678.0m | $1.03bn | $960.0m | $696.0m | $206.0m |
| Long-term debt | $2.65bn | $2.26bn | $1.62bn | $1.26bn | $2.36bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -11.9% a year from fiscal 2016 to 2020 ($5.92bn to $3.57bn).
- Free cash flow was -$440.0m against net income of -$1.32bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLI | 2021-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
