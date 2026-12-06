---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 47111
ticker: HSY
sic: "2060"
research_profile: CONSUMER_STAPLES
as_of: 2020-12-31
fiscal_year: 2019-12-31
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000047111.json
---

# Hershey Co (HSY)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HERSHEY CO; CIK 47111; SIC 2060
- ticker used here: HSY
- research profile: **CONSUMER_STAPLES** (SIC 2060 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $7.99bn | revenue | `Revenues` 0000047111-20-000007 |
| Net income | $1.15bn | net_income | `NetIncomeLoss` 0000047111-20-000007 |
| Operating cash flow | $1.76bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000047111-20-000007 |
| Capital expenditure | $318.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000047111-20-000007 |
| Total assets | $8.14bn | assets | `Assets` 0000047111-20-000007 |
| Equity | $1.74bn | equity | `StockholdersEquity` 0000047111-20-000007 |
| Cash | $493.3m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000047111-20-000007 |
| Free cash flow | $1.45bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000047111-20-000007; `PaymentsToAcquirePropertyPlantAndEquipment` 0000047111-20-000007 |
| Total debt | $4.23bn | LongTermDebt | `LongTermDebt` 0000047111-20-000007 |
| Net margin | 14.4% | net income / revenue | `NetIncomeLoss` 0000047111-20-000007; `Revenues` 0000047111-20-000007 |
| Gross margin | 45.4% | gross profit / revenue | `GrossProfit` 0000047111-20-000007; `Revenues` 0000047111-20-000007 |
| Operating margin | 20.0% | operating income / revenue | `OperatingIncomeLoss` 0000047111-20-000007; `Revenues` 0000047111-20-000007 |
| Revenue growth | 2.5% | revenue / prior-year revenue - 1 | `Revenues` 0000047111-20-000007; `Revenues` 0000047111-20-000007 |
| EBITDA | $1.89bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000047111-20-000007; `DepreciationDepletionAndAmortization` 0000047111-20-000007 |
| Debt / EBITDA | 2.24x | total debt / EBITDA | `LongTermDebt` 0000047111-20-000007; `OperatingIncomeLoss` 0000047111-20-000007 |
| Interest coverage | 10.49x | operating income / interest expense | `OperatingIncomeLoss` 0000047111-20-000007; `InterestExpense` 0000047111-20-000007 |
| Operating cash flow / debt | 41.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000047111-20-000007; `LongTermDebt` 0000047111-20-000007 |
| Long-term debt / equity | 2.43x | total debt / equity | `LongTermDebt` 0000047111-20-000007; `StockholdersEquity` 0000047111-20-000007 |
| Dividend payout | 53.1% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000047111-20-000007; `NetIncomeLoss` 0000047111-20-000007 |
| Inventory days | 68 days | inventory / cost of revenue x 365 | `InventoryNet` 0000047111-20-000007; `CostOfGoodsAndServicesSold` 0000047111-20-000007 |
| Receivable days | 26 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000047111-20-000007; `Revenues` 0000047111-20-000007 |
| Shares outstanding (cover page) | 223.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000047111-14-000006 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2019-12-31

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $7.39bn | $7.44bn | $7.52bn | $7.79bn | $7.99bn |
| Net income | $513.0m | $720.0m | $783.0m | $1.18bn | $1.15bn |
| Operating cash flow | $1.26bn | $1.01bn | $1.25bn | $1.60bn | $1.76bn |
| Capex | $356.8m | $269.5m | $257.7m | $328.6m | $318.2m |
| Long-term debt | $1.56bn | $2.35bn | $2.06bn | $3.25bn | $3.53bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.0% a year from fiscal 2015 to 2019 ($7.39bn to $7.99bn).
- Free cash flow was $1.45bn against net income of $1.15bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of HSY cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLP | 2020-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
