---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1575515
ticker: SFM
sic: "5411"
research_profile: CONSUMER_STAPLES
as_of: 2022-03-31
fiscal_year: 2022-01-02
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb631/cases/FB631-2022-03-31-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001575515.json
---

# Sprouts Farmers Market, Inc. (SFM)

> [!info] Built only from SEC filings filed on or before 2022-03-31 (source: `data/fb631/cases/FB631-2022-03-31-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Sprouts Farmers Market, Inc.; CIK 1575515; SIC 5411
- ticker used here: SFM
- research profile: **CONSUMER_STAPLES** (SIC 5411 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2022-01-02 (10-K filed 2022-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.10bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976 |
| Net income | $244.2m | net_income | `NetIncomeLoss` 0000950170-22-001976 |
| Operating cash flow | $364.8m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-22-001976 |
| Capital expenditure | $102.4m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-22-001976 |
| Total assets | $2.92bn | assets | `Assets` 0000950170-22-001976 |
| Equity | $959.9m | equity | `StockholdersEquity` 0000950170-22-001976 |
| Cash | $245.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-22-001976 |
| Free cash flow | $262.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-22-001976; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-22-001976 |
| Total debt | $250.0m | LongTermDebt | `LongTermDebt` 0000950170-22-001976 |
| Net margin | 4.0% | net income / revenue | `NetIncomeLoss` 0000950170-22-001976; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976 |
| Gross margin | 36.2% | gross profit / revenue | `GrossProfit` 0000950170-22-001976; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976 |
| Operating margin | 5.5% | operating income / revenue | `OperatingIncomeLoss` 0000950170-22-001976; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976 |
| Revenue growth | -5.7% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-22-001976 |
| EBITDA | $459.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-22-001976; `DepreciationDepletionAndAmortization` 0000950170-22-001976 |
| Debt / EBITDA | 0.54x | total debt / EBITDA | `LongTermDebt` 0000950170-22-001976; `OperatingIncomeLoss` 0000950170-22-001976 |
| Interest coverage | 29.23x | operating income / interest expense | `OperatingIncomeLoss` 0000950170-22-001976; `InterestPaidNet` 0000950170-22-001976 |
| Operating cash flow / debt | 145.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-22-001976; `LongTermDebt` 0000950170-22-001976 |
| Long-term debt / equity | 0.26x | total debt / equity | `LongTermDebt` 0000950170-22-001976; `StockholdersEquity` 0000950170-22-001976 |
| Inventory days | 25 days | inventory / cost of revenue x 365 | `InventoryNet` 0000950170-22-001976; `CostOfGoodsAndServicesSold` 0000950170-22-001976 |
| Shares outstanding (cover page) | 110.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-22-001976 |

Not reported as a number, with the reason:

- Dividend payout: UNAVAILABLE: no dividends or net income
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2022-01-02

## Five fiscal years

| Item | 2017 | 2018-12-30 | 2019-12-29 | 2021-01-03 | 2022-01-02 |
|---|---|---|---|---|---|
| Revenue | $4.66bn | $5.21bn | $5.63bn | $6.47bn | $6.10bn |
| Net income | $158.4m | $158.5m | $149.6m | $287.4m | $244.2m |
| Operating cash flow | $309.6m | $294.4m | $355.2m | $494.0m | $364.8m |
| Capex | $198.6m | $177.1m | $183.2m | $122.0m | $102.4m |
| Long-term debt | $348.0m | $453.0m | n/a | n/a | $250.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.9% a year from fiscal 2017 to 2022 ($4.66bn to $6.10bn).
- Free cash flow was $262.4m against net income of $244.2m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-03-31-S3 | 2022-03-31 | NO TRADE | FB63.1 case | NEGATIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
