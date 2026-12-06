---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1418135
ticker: KDP
sic: "2080"
research_profile: CONSUMER_STAPLES
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001418135.json
---

# Keurig Dr Pepper Inc. (KDP)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Keurig Dr Pepper Inc.; CIK 1418135; SIC 2080
- ticker used here: KDP
- research profile: **CONSUMER_STAPLES** (SIC 2080 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $11.12bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| Net income | $1.25bn | net_income | `NetIncomeLoss` 0001418135-20-000007 |
| Operating cash flow | $2.47bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001418135-20-000007 |
| Capital expenditure | $330.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001418135-20-000007 |
| Total assets | $49.52bn | assets | `Assets` 0001418135-20-000007 |
| Equity | $23.26bn | equity | `StockholdersEquity` 0001418135-20-000007 |
| Cash | $75.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001418135-20-000007 |
| Free cash flow | $2.14bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001418135-20-000007; `PaymentsToAcquirePropertyPlantAndEquipment` 0001418135-20-000007 |
| Total debt | $13.17bn | LongTermDebt | `LongTermDebt` 0001418135-20-000007 |
| Net margin | 11.3% | net income / revenue | `NetIncomeLoss` 0001418135-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| Gross margin | 57.0% | gross profit / revenue | `GrossProfit` 0001418135-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| Operating margin | 21.4% | operating income / revenue | `OperatingIncomeLoss` 0001418135-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| Revenue growth | 49.4% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| EBITDA | $2.74bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001418135-20-000007; `Depreciation` 0001418135-20-000007 |
| Debt / EBITDA | 4.82x | total debt / EBITDA | `LongTermDebt` 0001418135-20-000007; `OperatingIncomeLoss` 0001418135-20-000007 |
| Interest coverage | 3.64x | operating income / interest expense | `OperatingIncomeLoss` 0001418135-20-000007; `InterestExpense` 0001418135-20-000007 |
| Operating cash flow / debt | 18.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001418135-20-000007; `LongTermDebt` 0001418135-20-000007 |
| Long-term debt / equity | 0.57x | total debt / equity | `LongTermDebt` 0001418135-20-000007; `StockholdersEquity` 0001418135-20-000007 |
| Dividend payout | 67.3% | dividends paid / net income | `PaymentsOfDividends` 0001418135-20-000007; `NetIncomeLoss` 0001418135-20-000007 |
| Inventory days | 50 days | inventory / cost of revenue x 365 | `InventoryNet` 0001418135-20-000007; `CostOfGoodsAndServicesSold` 0001418135-20-000007 |
| Receivable days | 37 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001418135-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001418135-20-000007 |
| Shares outstanding (cover page) | 1,407.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001418135-20-000007 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2019-12-31

## Five fiscal years

| Item | 2016 | 2017-09-30 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $6.44bn | $4.27bn | $6.69bn | $7.44bn | $11.12bn |
| Net income | $847.0m | $378.0m | $1.08bn | $586.0m | $1.25bn |
| Operating cash flow | $961.0m | $1.75bn | $1.04bn | $1.61bn | $2.47bn |
| Capex | $180.0m | $66.0m | $202.0m | $180.0m | $330.0m |
| Long-term debt | $4.33bn | n/a | $4.88bn | $14.20bn | $12.83bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +14.6% a year from fiscal 2016 to 2019 ($6.44bn to $11.12bn).
- Free cash flow was $2.14bn against net income of $1.25bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLP | 2018-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |
| FB64-B-2020-06-30-XLP | 2020-06-30 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
