---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1326380
ticker: GME
sic: "5734"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2021-06-30
fiscal_year: 2021-01-30
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001326380.json
---

# GameStop Corp. (GME)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: GameStop Corp.; CIK 1326380; SIC 5734
- ticker used here: GME
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5734 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2021-01-30 (10-K filed 2021-03-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.09bn | revenue | `Revenues` 0001326380-21-000032 |
| Net income | -$215.3m | net_income | `NetIncomeLoss` 0001326380-21-000032 |
| Operating cash flow | $123.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001326380-21-000032 |
| Capital expenditure | $60.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001326380-21-000032 |
| Total assets | $2.47bn | assets | `Assets` 0001326380-21-000032 |
| Equity | $436.7m | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001326380-21-000032 |
| Cash | $508.5m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001326380-21-000032 |
| Free cash flow | $63.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001326380-21-000032; `PaymentsToAcquirePropertyPlantAndEquipment` 0001326380-21-000032 |
| Total debt | $362.7m | LongTermDebt | `LongTermDebt` 0001326380-21-000032 |
| Net margin | -4.2% | net income / revenue | `NetIncomeLoss` 0001326380-21-000032; `Revenues` 0001326380-21-000032 |
| Gross margin | 24.7% | gross profit / revenue | `GrossProfit` 0001326380-21-000032; `Revenues` 0001326380-21-000032 |
| Operating margin | -4.7% | operating income / revenue | `OperatingIncomeLoss` 0001326380-21-000032; `Revenues` 0001326380-21-000032 |
| Revenue growth | -21.3% | revenue / prior-year revenue - 1 | `Revenues` 0001326380-21-000032; `Revenues` 0001326380-21-000032 |
| EBITDA | -$157.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001326380-21-000032; `DepreciationAndAmortization` 0001326380-21-000032 |
| Operating cash flow / debt | 34.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001326380-21-000032; `LongTermDebt` 0001326380-21-000032 |
| Long-term debt / equity | 0.83x | total debt / equity | `LongTermDebt` 0001326380-21-000032; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001326380-21-000032 |
| Inventory days | 57 days | inventory / cost of revenue x 365 | `InventoryNet` 0001326380-21-000032; `CostOfRevenue` 0001326380-21-000032 |
| Shares outstanding (cover page) | 69.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001326380-21-000032 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2021-01-30

## Five fiscal years

| Item | 2017-01-28 | 2018-02-03 | 2019-02-02 | 2020-02-01 | 2021-01-30 |
|---|---|---|---|---|---|
| Revenue | $7.96bn | $8.55bn | $8.29bn | $6.47bn | $5.09bn |
| Net income | $353.2m | $34.7m | -$673.0m | -$470.9m | -$215.3m |
| Operating cash flow | $537.1m | $434.9m | $325.1m | -$414.5m | $123.7m |
| Capex | $142.7m | $113.4m | $93.7m | $78.5m | $60.0m |
| Long-term debt | $815.0m | $817.9m | $471.6m | $419.8m | $216.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -10.6% a year from fiscal 2017 to 2021 ($7.96bn to $5.09bn).
- Free cash flow was $63.7m against net income of -$215.3m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLY | 2021-06-30 | INSUFFICIENT EVIDENCE | G1 missing evidence | NEGATIVE / INSUFFICIENT |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
