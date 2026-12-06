---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 764180
ticker: MO
sic: "2111"
research_profile: CONSUMER_STAPLES
as_of: 2021-12-31
fiscal_year: 2020-12-31
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000764180.json
---

# Altria Group, Inc. (MO)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ALTRIA GROUP, INC.; CIK 764180; SIC 2111
- ticker used here: MO
- research profile: **CONSUMER_STAPLES** (SIC 2111 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $26.15bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037 |
| Net income | $4.47bn | net_income | `NetIncomeLoss` 0000764180-21-000037 |
| Operating cash flow | $8.38bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000764180-21-000037 |
| Capital expenditure | $231.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000764180-21-000037 |
| Total assets | $47.41bn | assets | `Assets` 0000764180-21-000037 |
| Equity | $2.84bn | equity | `StockholdersEquity` 0000764180-21-000037 |
| Cash | $4.95bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000764180-21-000037 |
| Free cash flow | $8.15bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000764180-21-000037; `PaymentsToAcquirePropertyPlantAndEquipment` 0000764180-21-000037 |
| Total debt | $29.47bn | LongTermDebt | `LongTermDebt` 0000764180-21-000037 |
| Net margin | 17.1% | net income / revenue | `NetIncomeLoss` 0000764180-21-000037; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037 |
| Gross margin | 49.8% | gross profit / revenue | `GrossProfit` 0000764180-21-000037; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037 |
| Operating margin | 41.6% | operating income / revenue | `OperatingIncomeLoss` 0000764180-21-000037; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037 |
| Revenue growth | 4.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000764180-21-000037 |
| EBITDA | $11.13bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000764180-21-000037; `DepreciationDepletionAndAmortization` 0000764180-21-000037 |
| Debt / EBITDA | 2.65x | total debt / EBITDA | `LongTermDebt` 0000764180-21-000037; `OperatingIncomeLoss` 0000764180-21-000037 |
| Interest coverage | 8.89x | operating income / interest expense | `OperatingIncomeLoss` 0000764180-21-000037; `InterestExpense` 0000764180-21-000037 |
| Operating cash flow / debt | 28.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000764180-21-000037; `LongTermDebt` 0000764180-21-000037 |
| Long-term debt / equity | 10.38x | total debt / equity | `LongTermDebt` 0000764180-21-000037; `StockholdersEquity` 0000764180-21-000037 |
| Dividend payout | 140.8% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000764180-21-000037; `NetIncomeLoss` 0000764180-21-000037 |
| Inventory days | 92 days | inventory / cost of revenue x 365 | `InventoryNet` 0000764180-21-000037; `CostOfGoodsAndServicesSold` 0000764180-21-000037 |
| Shares outstanding (cover page) | 1,858.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000764180-21-000087 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-12-31

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $25.74bn | $25.58bn | $25.36bn | $25.11bn | $26.15bn |
| Net income | $14.24bn | $10.22bn | $6.96bn | -$1.29bn | $4.47bn |
| Operating cash flow | $3.83bn | $4.90bn | $8.39bn | $7.84bn | $8.38bn |
| Capex | $189.0m | $199.0m | $238.0m | $246.0m | $231.0m |
| Long-term debt | $13.88bn | $13.03bn | $11.90bn | $27.04bn | $27.97bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.4% a year from fiscal 2016 to 2020 ($25.74bn to $26.15bn).
- Free cash flow was $8.15bn against net income of $4.47bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLP | 2021-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
