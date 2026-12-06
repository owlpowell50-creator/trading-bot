---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 46765
ticker: HP
sic: "1381"
research_profile: ENERGY_PRODUCER
as_of: 2020-12-31
fiscal_year: 2020-09-30
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000046765.json
---

# Helmerich & Payne, Inc. (HP)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Helmerich & Payne, Inc.; CIK 46765; SIC 1381
- ticker used here: HP
- research profile: **ENERGY_PRODUCER** (SIC 1381 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2020-09-30 (10-K filed 2020-11-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.77bn | revenue | `Revenues` 0000046765-20-000032 |
| Net income | -$494.5m | net_income | `NetIncomeLoss` 0000046765-20-000032 |
| Operating cash flow | $538.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000046765-20-000032 |
| Capital expenditure | $140.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000046765-20-000032 |
| Total assets | $4.83bn | assets | `Assets` 0000046765-20-000032 |
| Equity | $3.32bn | equity | `StockholdersEquity` 0000046765-20-000032 |
| Cash | $487.9m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000046765-20-000032 |
| Free cash flow | $398.1m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000046765-20-000032; `PaymentsToAcquirePropertyPlantAndEquipment` 0000046765-20-000032 |
| Total debt | $480.7m | LongTermDebt | `LongTermDebt` 0000046765-20-000032 |
| Net margin | -27.9% | net income / revenue | `NetIncomeLoss` 0000046765-20-000032; `Revenues` 0000046765-20-000032 |
| Operating margin | -35.0% | operating income / revenue | `OperatingIncomeLoss` 0000046765-20-000032; `Revenues` 0000046765-20-000032 |
| Revenue growth | -36.6% | revenue / prior-year revenue - 1 | `Revenues` 0000046765-20-000032; `Revenues` 0000046765-20-000032 |
| EBITDA | -$138.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000046765-20-000032; `DepreciationDepletionAndAmortization` 0000046765-20-000032 |
| Operating cash flow / debt | 112.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000046765-20-000032; `LongTermDebt` 0000046765-20-000032 |
| Long-term debt / equity | 0.14x | total debt / equity | `LongTermDebt` 0000046765-20-000032; `StockholdersEquity` 0000046765-20-000032 |
| Capex / depreciation | 0.29x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000046765-20-000032; `DepreciationDepletionAndAmortization` 0000046765-20-000032 |
| Capex / operating cash flow | 26.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000046765-20-000032; `NetCashProvidedByUsedInOperatingActivities` 0000046765-20-000032 |
| Capex / revenue | 7.9% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000046765-20-000032; `Revenues` 0000046765-20-000032 |
| Shares outstanding (cover page) | 107.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000046765-20-000032 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2016-09-30 | 2017-09-30 | 2018-09-30 | 2019-09-30 | 2020-09-30 |
|---|---|---|---|---|---|
| Revenue | $1.62bn | $1.80bn | $2.49bn | $2.80bn | $1.77bn |
| Net income | -$56.8m | -$128.2m | $482.7m | -$33.7m | -$494.5m |
| Operating cash flow | $754.5m | $371.2m | $557.9m | $855.8m | $538.9m |
| Capex | $257.2m | $397.6m | $466.6m | $458.4m | $140.8m |
| Long-term debt | $491.8m | $492.9m | $494.0m | $479.4m | $480.7m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.2% a year from fiscal 2016 to 2020 ($1.62bn to $1.77bn).
- Free cash flow was $398.1m against net income of -$494.5m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLE | 2018-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |
| FB64-B-2020-12-31-XLE | 2020-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
