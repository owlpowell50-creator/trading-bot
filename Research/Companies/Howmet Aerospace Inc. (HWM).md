---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 4281
ticker: HWM
sic: "3350"
research_profile: MATERIALS
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000004281.json
---

# Howmet Aerospace Inc. (HWM)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Howmet Aerospace Inc.; CIK 4281; SIC 3350
- ticker used here: HWM
- research profile: **MATERIALS** (SIC 3350 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $14.19bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| Net income | $470.0m | net_income | `NetIncomeLoss` 0000004281-20-000038 |
| Operating cash flow | $406.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000004281-20-000038 |
| Capital expenditure | $586.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000004281-20-000038 |
| Total assets | $17.58bn | assets | `Assets` 0000004281-20-000038 |
| Equity | $4.61bn | equity | `StockholdersEquity` 0000004281-20-000038 |
| Cash | $1.65bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000004281-20-000038 |
| Free cash flow | -$180.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000004281-20-000038; `PaymentsToAcquirePropertyPlantAndEquipment` 0000004281-20-000038 |
| Total debt | $5.91bn | LongTermDebt | `LongTermDebt` 0000004281-20-000038 |
| Net margin | 3.3% | net income / revenue | `NetIncomeLoss` 0000004281-20-000038; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| Operating margin | 7.3% | operating income / revenue | `OperatingIncomeLoss` 0000004281-20-000038; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| Revenue growth | 1.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| EBITDA | $1.57bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000004281-20-000038; `DepreciationDepletionAndAmortization` 0000004281-20-000038 |
| Debt / EBITDA | 3.76x | total debt / EBITDA | `LongTermDebt` 0000004281-20-000038; `OperatingIncomeLoss` 0000004281-20-000038 |
| Interest coverage | 3.06x | operating income / interest expense | `OperatingIncomeLoss` 0000004281-20-000038; `InterestExpense` 0000004281-20-000038 |
| Operating cash flow / debt | 6.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000004281-20-000038; `LongTermDebt` 0000004281-20-000038 |
| Long-term debt / equity | 1.28x | total debt / equity | `LongTermDebt` 0000004281-20-000038; `StockholdersEquity` 0000004281-20-000038 |
| Capex / depreciation | 1.09x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000004281-20-000038; `DepreciationDepletionAndAmortization` 0000004281-20-000038 |
| Capex / operating cash flow | 144.3% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000004281-20-000038; `NetCashProvidedByUsedInOperatingActivities` 0000004281-20-000038 |
| Capex / revenue | 4.1% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000004281-20-000038; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| Receivable days | 25 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000004281-20-000038; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000004281-20-000038 |
| Shares outstanding (cover page) | 435.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000004281-20-000038 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2019-12-31

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $12.41bn | $12.39bn | $12.96bn | $14.01bn | $14.19bn |
| Net income | -$322.0m | -$941.0m | -$74.0m | $642.0m | $470.0m |
| Operating cash flow | $1.58bn | $95.0m | -$39.0m | $217.0m | $406.0m |
| Capex | $1.18bn | $1.12bn | $596.0m | $768.0m | $586.0m |
| Long-term debt | $8.79bn | $8.04bn | $6.81bn | $5.90bn | $4.91bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.4% a year from fiscal 2015 to 2019 ($12.41bn to $14.19bn).
- Free cash flow was -$180.0m against net income of $470.0m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLB | 2020-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
