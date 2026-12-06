---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 39911
ticker: GAP
sic: "5651"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2023-03-31
fiscal_year: 2023-01-28
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb631/cases/FB631-2023-03-31-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000039911.json
---

# Gap Inc (GAP)

> [!info] Built only from SEC filings filed on or before 2023-03-31 (source: `data/fb631/cases/FB631-2023-03-31-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: GAP INC; CIK 39911; SIC 5651
- ticker used here: GAP
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5651 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2023-01-28 (10-K filed 2023-03-14)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $15.62bn | revenue | `Revenues` 0000039911-23-000015 |
| Net income | -$202.0m | net_income | `NetIncomeLoss` 0000039911-23-000015 |
| Operating cash flow | $607.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000039911-23-000015 |
| Capital expenditure | $685.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000039911-23-000015 |
| Total assets | $11.39bn | assets | `Assets` 0000039911-23-000015 |
| Equity | $2.23bn | equity | `StockholdersEquity` 0000039911-23-000015 |
| Cash | $1.22bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000039911-23-000015 |
| Free cash flow | -$78.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000039911-23-000015; `PaymentsToAcquirePropertyPlantAndEquipment` 0000039911-23-000015 |
| Total debt | $1.84bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `NotesPayable` 0000039911-23-000015; `LineOfCredit` 0000039911-23-000015 |
| Net margin | -1.3% | net income / revenue | `NetIncomeLoss` 0000039911-23-000015; `Revenues` 0000039911-23-000015 |
| Gross margin | 34.3% | gross profit / revenue | `GrossProfit` 0000039911-23-000015; `Revenues` 0000039911-23-000015 |
| Operating margin | -0.4% | operating income / revenue | `OperatingIncomeLoss` 0000039911-23-000015; `Revenues` 0000039911-23-000015 |
| Revenue growth | -6.3% | revenue / prior-year revenue - 1 | `Revenues` 0000039911-23-000015; `Revenues` 0000039911-23-000015 |
| EBITDA | $471.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000039911-23-000015; `DepreciationAndAmortization` 0000039911-23-000015 |
| Debt / EBITDA | 3.90x | total debt / EBITDA | `NotesPayable` 0000039911-23-000015; `LineOfCredit` 0000039911-23-000015 |
| Operating cash flow / debt | 33.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000039911-23-000015; `NotesPayable` 0000039911-23-000015 |
| Long-term debt / equity | 0.82x | total debt / equity | `NotesPayable` 0000039911-23-000015; `LineOfCredit` 0000039911-23-000015 |
| Receivable days | 8 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000039911-23-000015; `Revenues` 0000039911-23-000015 |
| Shares outstanding (cover page) | 366.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000039911-23-000015 |

Not reported as a number, with the reason:

- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Inventory days: UNAVAILABLE: missing inventory (concepts ['InventoryNet'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2023-01-28

## Five fiscal years

| Item | 2019-02-02 | 2020-02-01 | 2021-01-30 | 2022-01-29 | 2023-01-28 |
|---|---|---|---|---|---|
| Revenue | $16.58bn | $16.38bn | $13.80bn | $16.67bn | $15.62bn |
| Net income | $1.00bn | $351.0m | -$665.0m | $256.0m | -$202.0m |
| Operating cash flow | $1.38bn | $1.41bn | $237.0m | $809.0m | $607.0m |
| Capex | $705.0m | $702.0m | $392.0m | $694.0m | $685.0m |
| Long-term debt | $1.25bn | $1.25bn | $2.22bn | $1.48bn | $1.49bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -1.5% a year from fiscal 2019 to 2023 ($16.58bn to $15.62bn).
- Free cash flow was -$78.0m against net income of -$202.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLY | 2019-06-28 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |
| FB631-2023-03-31-S2 | 2023-03-31 | NO TRADE | FB63.1 case | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
