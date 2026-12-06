---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1307954
ticker: HUN
sic: "2800"
research_profile: MATERIALS
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001307954.json
---

# Huntsman CORP (HUN)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Huntsman CORP; CIK 1307954; SIC 2800
- ticker used here: HUN
- research profile: **MATERIALS** (SIC 2800 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-12)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $9.38bn | revenue | `Revenues` 0001558370-19-000573 |
| Net income | $337.0m | net_income | `NetIncomeLoss` 0001558370-19-000573 |
| Operating cash flow | $1.21bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000573 |
| Capital expenditure | $313.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-19-000573 |
| Total assets | $7.95bn | assets | `Assets` 0001558370-19-000573 |
| Equity | $2.52bn | equity | `StockholdersEquity` 0001558370-19-000573 |
| Cash | $340.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001558370-19-000573 |
| Free cash flow | $894.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000573; `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-19-000573 |
| Total debt | $2.32bn | LongTermDebt | `LongTermDebt` 0001558370-19-000573 |
| Net margin | 3.6% | net income / revenue | `NetIncomeLoss` 0001558370-19-000573; `Revenues` 0001558370-19-000573 |
| Gross margin | 21.6% | gross profit / revenue | `GrossProfit` 0001558370-19-000573; `Revenues` 0001558370-19-000573 |
| Operating margin | 11.1% | operating income / revenue | `OperatingIncomeLoss` 0001558370-19-000573; `Revenues` 0001558370-19-000573 |
| Revenue growth | 12.2% | revenue / prior-year revenue - 1 | `Revenues` 0001558370-19-000573; `Revenues` 0001558370-19-000573 |
| EBITDA | $1.38bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001558370-19-000573; `DepreciationDepletionAndAmortization` 0001558370-19-000573 |
| Debt / EBITDA | 1.68x | total debt / EBITDA | `LongTermDebt` 0001558370-19-000573; `OperatingIncomeLoss` 0001558370-19-000573 |
| Interest coverage | 6.37x | operating income / interest expense | `OperatingIncomeLoss` 0001558370-19-000573; `InterestPaidNet` 0001558370-19-000573 |
| Operating cash flow / debt | 52.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000573; `LongTermDebt` 0001558370-19-000573 |
| Long-term debt / equity | 0.92x | total debt / equity | `LongTermDebt` 0001558370-19-000573; `StockholdersEquity` 0001558370-19-000573 |
| Capex / depreciation | 0.91x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-19-000573; `DepreciationDepletionAndAmortization` 0001558370-19-000573 |
| Capex / operating cash flow | 25.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-19-000573; `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000573 |
| Capex / revenue | 3.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-19-000573; `Revenues` 0001558370-19-000573 |
| Inventory days | 56 days | inventory / cost of revenue x 365 | `InventoryNet` 0001558370-19-000573; `CostOfRevenue` 0001558370-19-000573 |
| Shares outstanding (cover page) | 233.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001558370-19-000573 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-12-31

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $11.58bn | $8.14bn | $7.52bn | $8.36bn | $9.38bn |
| Net income | $323.0m | $93.0m | $326.0m | $636.0m | $337.0m |
| Operating cash flow | $760.0m | $575.0m | $1.09bn | $1.22bn | $1.21bn |
| Capex | $601.0m | $461.0m | $318.0m | $282.0m | $313.0m |
| Long-term debt | $4.85bn | $4.62bn | $4.12bn | $2.26bn | $2.22bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -5.1% a year from fiscal 2014 to 2018 ($11.58bn to $9.38bn).
- Free cash flow was $894.0m against net income of $337.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLB | 2019-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
