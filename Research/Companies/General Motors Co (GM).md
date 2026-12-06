---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1467858
ticker: GM
sic: "3711"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2018-12-31
fiscal_year: 2017-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001467858.json
---

# General Motors Co (GM)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: General Motors Co; CIK 1467858; SIC 3711
- ticker used here: GM
- research profile: **CONSUMER_DISCRETIONARY** (SIC 3711 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2017-12-31 (10-K filed 2018-02-06)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $145.59bn | revenue | `Revenues` 0001467858-18-000022 |
| Net income | -$3.86bn | net_income | `NetIncomeLoss` 0001467858-18-000022 |
| Operating cash flow | $17.33bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001467858-18-000022 |
| Capital expenditure | $8.45bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001467858-18-000022 |
| Total assets | $212.48bn | assets | `Assets` 0001467858-18-000022 |
| Equity | $35.00bn | equity | `StockholdersEquity` 0001467858-18-000022 |
| Cash | $15.51bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001467858-18-000022 |
| Free cash flow | $8.88bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001467858-18-000022; `PaymentsToAcquirePropertyPlantAndEquipment` 0001467858-18-000022 |
| Net margin | -2.7% | net income / revenue | `NetIncomeLoss` 0001467858-18-000022; `Revenues` 0001467858-18-000022 |
| Gross margin | 21.1% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001467858-18-000022; `CostOfGoodsAndServicesSold` 0001467858-18-000022 |
| Operating margin | 6.9% | operating income / revenue | `OperatingIncomeLoss` 0001467858-18-000022; `Revenues` 0001467858-18-000022 |
| Revenue growth | -2.4% | revenue / prior-year revenue - 1 | `Revenues` 0001467858-18-000022; `Revenues` 0001467858-18-000022 |
| EBITDA | $21.98bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001467858-18-000022; `DepreciationDepletionAndAmortization` 0001467858-18-000022 |
| Interest coverage | 3.19x | operating income / interest expense | `OperatingIncomeLoss` 0001467858-18-000022; `InterestExpense` 0001467858-18-000022 |
| Inventory days | 34 days | inventory / cost of revenue x 365 | `InventoryNet` 0001467858-18-000022; `CostOfGoodsAndServicesSold` 0001467858-18-000022 |
| Shares outstanding (cover page) | 1,402.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001467858-18-000022 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2017-12-31

## Five fiscal years

| Item | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| Revenue | $155.43bn | $155.93bn | $135.72bn | $149.18bn | $145.59bn |
| Net income | $5.35bn | $3.95bn | $9.69bn | $9.43bn | -$3.86bn |
| Operating cash flow | $12.63bn | $10.06bn | $11.77bn | $16.61bn | $17.33bn |
| Capex | $7.57bn | $7.09bn | $6.81bn | $8.38bn | $8.45bn |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -1.6% a year from fiscal 2013 to 2017 ($155.43bn to $145.59bn).
- Free cash flow was $8.88bn against net income of -$3.86bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLI | 2018-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
