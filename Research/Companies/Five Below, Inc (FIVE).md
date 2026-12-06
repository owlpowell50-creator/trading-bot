---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1177609
ticker: FIVE
sic: "5331"
research_profile: CONSUMER_STAPLES
as_of: 2021-12-31
fiscal_year: 2021-01-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001177609.json
---

# Five Below, Inc (FIVE)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: FIVE BELOW, INC; CIK 1177609; SIC 5331
- ticker used here: FIVE
- research profile: **CONSUMER_STAPLES** (SIC 5331 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2021-01-30 (10-K filed 2021-03-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.96bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011 |
| Net income | $123.4m | net_income | `NetIncomeLoss` 0001177609-21-000011 |
| Operating cash flow | $366.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001177609-21-000011 |
| Capital expenditure | $200.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001177609-21-000011 |
| Total assets | $2.31bn | assets | `Assets` 0001177609-21-000011 |
| Equity | $881.9m | equity | `StockholdersEquity` 0001177609-21-000011 |
| Cash | $268.8m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0001177609-21-000011 |
| Free cash flow | $165.8m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001177609-21-000011; `PaymentsToAcquirePropertyPlantAndEquipment` 0001177609-21-000011 |
| Net margin | 6.3% | net income / revenue | `NetIncomeLoss` 0001177609-21-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011 |
| Gross margin | 33.2% | gross profit / revenue | `GrossProfit` 0001177609-21-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011 |
| Operating margin | 7.9% | operating income / revenue | `OperatingIncomeLoss` 0001177609-21-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011 |
| Revenue growth | 6.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001177609-21-000011 |
| EBITDA | $224.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001177609-21-000011; `DepreciationAndAmortization` 0001177609-21-000011 |
| Interest coverage | 204.50x | operating income / interest expense | `OperatingIncomeLoss` 0001177609-21-000011; `InterestPaidNet` 0001177609-21-000011 |
| Inventory days | 78 days | inventory / cost of revenue x 365 | `InventoryNet` 0001177609-21-000011; `CostOfGoodsAndServicesSold` 0001177609-21-000011 |
| Shares outstanding (cover page) | 56.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001177609-21-000011 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing
- Dividend payout: UNAVAILABLE: no dividends or net income
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2021-01-30

## Five fiscal years

| Item | 2017-01-28 | 2018-02-03 | 2019-02-02 | 2020-02-01 | 2021-01-30 |
|---|---|---|---|---|---|
| Revenue | $1.00bn | $1.28bn | $1.56bn | $1.85bn | $1.96bn |
| Net income | $71.8m | $102.5m | $149.6m | $175.1m | $123.4m |
| Operating cash flow | $106.6m | $167.4m | $184.1m | $187.0m | $366.0m |
| Capex | $44.8m | $67.8m | $113.7m | $212.3m | $200.2m |
| Long-term debt | n/a | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +18.3% a year from fiscal 2017 to 2021 ($1.00bn to $1.96bn).
- Free cash flow was $165.8m against net income of $123.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLY | 2021-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
