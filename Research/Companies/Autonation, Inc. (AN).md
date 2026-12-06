---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 350698
ticker: AN
sic: "5500"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLY/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000350698.json
---

# Autonation, Inc. (AN)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLY/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AUTONATION, INC.; CIK 350698; SIC 5500
- ticker used here: AN
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5500 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $21.34bn | revenue | `Revenues` 0000350698-20-000042 |
| Net income | $450.0m | net_income | `NetIncomeLoss` 0000350698-20-000042 |
| Operating cash flow | $769.2m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000350698-20-000042 |
| Capital expenditure | $269.3m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000350698-20-000042 |
| Total assets | $10.54bn | assets | `Assets` 0000350698-20-000042 |
| Equity | $3.16bn | equity | `StockholdersEquity` 0000350698-20-000042 |
| Cash | $42.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000350698-20-000042 |
| Free cash flow | $499.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000350698-20-000042; `PaymentsToAcquirePropertyPlantAndEquipment` 0000350698-20-000042 |
| Total debt | $1.75bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000350698-20-000042; `CommercialPaper` 0000350698-20-000042 |
| Net margin | 2.1% | net income / revenue | `NetIncomeLoss` 0000350698-20-000042; `Revenues` 0000350698-20-000042 |
| Gross margin | 16.5% | gross profit / revenue | `GrossProfit` 0000350698-20-000042; `Revenues` 0000350698-20-000042 |
| Operating margin | 3.9% | operating income / revenue | `OperatingIncomeLoss` 0000350698-20-000042; `Revenues` 0000350698-20-000042 |
| Revenue growth | -0.4% | revenue / prior-year revenue - 1 | `Revenues` 0000350698-20-000042; `Revenues` 0000350698-20-000042 |
| EBITDA | $823.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000350698-20-000042 |
| Debt / EBITDA | 2.12x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000350698-20-000042; `CommercialPaper` 0000350698-20-000042 |
| Interest coverage | 7.72x | operating income / interest expense | `OperatingIncomeLoss` 0000350698-20-000042; `InterestExpenseDebt` 0000350698-20-000042 |
| Operating cash flow / debt | 44.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000350698-20-000042; `LongTermDebtAndCapitalLeaseObligations` 0000350698-20-000042 |
| Long-term debt / equity | 0.55x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000350698-20-000042; `CommercialPaper` 0000350698-20-000042 |
| Inventory days | 68 days | inventory / cost of revenue x 365 | `InventoryNet` 0000350698-20-000042; `CostOfRevenue` 0000350698-20-000042 |
| Receivable days | 11 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000350698-20-000042; `Revenues` 0000350698-20-000042 |
| Remaining performance obligations (backlog) | $89.5m | backlog | `RevenueRemainingPerformanceObligation` 0000350698-20-000042 |
| Shares outstanding (cover page) | 89.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000350698-20-000042 |

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $20.86bn | $21.61bn | $21.53bn | $21.41bn | $21.34bn |
| Net income | $442.6m | $430.5m | $434.6m | $396.0m | $450.0m |
| Operating cash flow | $507.2m | $516.0m | $540.1m | $511.0m | $769.2m |
| Capex | $247.6m | $244.5m | $313.4m | $400.8m | $269.3m |
| Long-term debt | $1.75bn | $1.61bn | $1.96bn | $1.93bn | $1.58bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.6% a year from fiscal 2015 to 2019 ($20.86bn to $21.34bn).
- Free cash flow was $499.9m against net income of $450.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLY | 2020-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
