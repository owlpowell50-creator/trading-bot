---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1489393
ticker: LYB
sic: "2860"
research_profile: MATERIALS
as_of: 2017-03-31
fiscal_year: 2016-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001489393.json
---

# LyondellBasell Industries N.V. (LYB)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: LyondellBasell Industries N.V.; CIK 1489393; SIC 2860
- ticker used here: LYB
- research profile: **MATERIALS** (SIC 2860 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $29.18bn | revenue | `SalesRevenueNet` 0001193125-17-047661 |
| Net income | $3.84bn | net_income | `NetIncomeLoss` 0001193125-17-047661 |
| Operating cash flow | $5.61bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047661 |
| Capital expenditure | $2.24bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-047661 |
| Total assets | $23.44bn | assets | `Assets` 0001193125-17-047661 |
| Equity | $6.05bn | equity | `StockholdersEquity` 0001193125-17-047661 |
| Cash | $875.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-17-047661 |
| Free cash flow | $3.36bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047661; `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-047661 |
| Total debt | $8.98bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001193125-17-047661; `ShortTermBorrowings` 0001193125-17-047661 |
| Net margin | 13.1% | net income / revenue | `NetIncomeLoss` 0001193125-17-047661; `SalesRevenueNet` 0001193125-17-047661 |
| Gross margin | 20.5% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `SalesRevenueNet` 0001193125-17-047661; `CostOfGoodsSold` 0001193125-17-047661 |
| Operating margin | 17.3% | operating income / revenue | `OperatingIncomeLoss` 0001193125-17-047661; `SalesRevenueNet` 0001193125-17-047661 |
| Revenue growth | -10.9% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0001193125-17-047661; `SalesRevenueNet` 0001193125-17-047661 |
| EBITDA | $6.12bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001193125-17-047661; `DepreciationDepletionAndAmortization` 0001193125-17-047661 |
| Debt / EBITDA | 1.47x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001193125-17-047661; `ShortTermBorrowings` 0001193125-17-047661 |
| Interest coverage | 15.71x | operating income / interest expense | `OperatingIncomeLoss` 0001193125-17-047661; `InterestExpense` 0001193125-17-047661 |
| Operating cash flow / debt | 62.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047661; `LongTermDebtAndCapitalLeaseObligations` 0001193125-17-047661 |
| Long-term debt / equity | 1.48x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001193125-17-047661; `ShortTermBorrowings` 0001193125-17-047661 |
| Capex / depreciation | 2.11x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-047661; `DepreciationDepletionAndAmortization` 0001193125-17-047661 |
| Capex / operating cash flow | 40.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-047661; `NetCashProvidedByUsedInOperatingActivities` 0001193125-17-047661 |
| Capex / revenue | 7.7% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-047661; `SalesRevenueNet` 0001193125-17-047661 |
| Inventory days | 60 days | inventory / cost of revenue x 365 | `InventoryNet` 0001193125-17-047661; `CostOfGoodsSold` 0001193125-17-047661 |
| Receivable days | 34 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001193125-17-047661; `SalesRevenueNet` 0001193125-17-047661 |
| Shares outstanding (cover page) | 402.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-17-047661 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2016-12-31

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $45.35bn | $44.06bn | $45.61bn | $32.73bn | $29.18bn |
| Net income | $2.85bn | $3.86bn | $4.17bn | $4.48bn | $3.84bn |
| Operating cash flow | $4.79bn | $4.83bn | $6.05bn | $5.84bn | $5.61bn |
| Capex | $1.06bn | $1.56bn | $1.50bn | $1.44bn | $2.24bn |
| Long-term debt | $4.30bn | $5.77bn | $6.70bn | $7.67bn | $8.38bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -10.4% a year from fiscal 2012 to 2016 ($45.35bn to $29.18bn).
- Free cash flow was $3.36bn against net income of $3.84bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLB | 2017-03-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
