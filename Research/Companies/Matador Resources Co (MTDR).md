---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1520006
ticker: MTDR
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2017-03-31
fiscal_year: 2016-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001520006.json
---

# Matador Resources Co (MTDR)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Matador Resources Co; CIK 1520006; SIC 1311
- ticker used here: MTDR
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $264.4m | revenue | `Revenues` 0001520006-17-000074 |
| Net income | -$97.1m | net_income | `NetIncomeLoss` 0001520006-17-000074 |
| Operating cash flow | $134.1m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001520006-17-000074 |
| Capital expenditure | $454.4m | capex | `PaymentsToAcquireProductiveAssets` 0001520006-17-000074 |
| Total assets | $1.46bn | assets | `Assets` 0001520006-17-000074 |
| Equity | $690.1m | equity | `StockholdersEquity` 0001520006-17-000074 |
| Cash | $212.9m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001520006-17-000074 |
| Free cash flow | -$320.3m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001520006-17-000074; `PaymentsToAcquireProductiveAssets` 0001520006-17-000074 |
| Total debt | $0 | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `LongTermLineOfCredit` 0001520006-17-000074 |
| Net margin | -36.7% | net income / revenue | `NetIncomeLoss` 0001520006-17-000074; `Revenues` 0001520006-17-000074 |
| Operating margin | -67.0% | operating income / revenue | `OperatingIncomeLoss` 0001520006-17-000074; `Revenues` 0001520006-17-000074 |
| Revenue growth | -16.9% | revenue / prior-year revenue - 1 | `Revenues` 0001520006-17-000074; `Revenues` 0001520006-17-000074 |
| EBITDA | -$55.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001520006-17-000074; `DepreciationDepletionAndAmortization` 0001520006-17-000074 |
| Long-term debt / equity | 0.00x | total debt / equity | `LongTermLineOfCredit` 0001520006-17-000074; `StockholdersEquity` 0001520006-17-000074 |
| Capex / depreciation | 3.72x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001520006-17-000074; `DepreciationDepletionAndAmortization` 0001520006-17-000074 |
| Capex / operating cash flow | 338.9% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001520006-17-000074; `NetCashProvidedByUsedInOperatingActivities` 0001520006-17-000074 |
| Capex / revenue | 171.8% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001520006-17-000074; `Revenues` 0001520006-17-000074 |
| Shares outstanding (cover page) | 100.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001520006-17-000074 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $165.2m | $260.9m | $432.2m | $318.0m | $264.4m |
| Net income | -$33.3m | $45.1m | $110.8m | -$679.5m | -$97.1m |
| Operating cash flow | $124.2m | $179.5m | $251.5m | $208.5m | $134.1m |
| Capex | n/a | n/a | $610.4m | $698.4m | $454.4m |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +12.5% a year from fiscal 2012 to 2016 ($165.2m to $264.4m).
- Free cash flow was -$320.3m against net income of -$97.1m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLE | 2017-03-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
