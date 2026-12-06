---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 63754
ticker: MKC
sic: "2090"
research_profile: CONSUMER_STAPLES
as_of: 2021-06-30
fiscal_year: 2020-11-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLP/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000063754.json
---

# Mccormick & Co Inc (MKC)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLP/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: MCCORMICK & CO INC; CIK 63754; SIC 2090
- ticker used here: MKC
- research profile: **CONSUMER_STAPLES** (SIC 2090 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2020-11-30 (10-K filed 2021-01-28)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.60bn | revenue | `Revenues` 0000063754-21-000020 |
| Net income | $747.4m | net_income | `NetIncomeLoss` 0000063754-21-000020 |
| Operating cash flow | $1.04bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000063754-21-000020 |
| Capital expenditure | $225.3m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000063754-21-000020 |
| Total assets | $12.09bn | assets | `Assets` 0000063754-21-000020 |
| Equity | $3.93bn | equity | `StockholdersEquity` 0000063754-21-000020 |
| Cash | $423.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000063754-21-000020 |
| Free cash flow | $816.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000063754-21-000020; `PaymentsToAcquirePropertyPlantAndEquipment` 0000063754-21-000020 |
| Total debt | $4.02bn | LongTermDebt | `LongTermDebt` 0000063754-21-000020 |
| Net margin | 13.3% | net income / revenue | `NetIncomeLoss` 0000063754-21-000020; `Revenues` 0000063754-21-000020 |
| Gross margin | 41.1% | gross profit / revenue | `GrossProfit` 0000063754-21-000020; `Revenues` 0000063754-21-000020 |
| Operating margin | 17.8% | operating income / revenue | `OperatingIncomeLoss` 0000063754-21-000020; `Revenues` 0000063754-21-000020 |
| Revenue growth | 4.7% | revenue / prior-year revenue - 1 | `Revenues` 0000063754-21-000020; `Revenues` 0000063754-21-000020 |
| EBITDA | $1.16bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000063754-21-000020; `DepreciationDepletionAndAmortization` 0000063754-21-000020 |
| Debt / EBITDA | 3.45x | total debt / EBITDA | `LongTermDebt` 0000063754-21-000020; `OperatingIncomeLoss` 0000063754-21-000020 |
| Interest coverage | 7.37x | operating income / interest expense | `OperatingIncomeLoss` 0000063754-21-000020; `InterestExpense` 0000063754-21-000020 |
| Operating cash flow / debt | 25.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000063754-21-000020; `LongTermDebt` 0000063754-21-000020 |
| Long-term debt / equity | 1.02x | total debt / equity | `LongTermDebt` 0000063754-21-000020; `StockholdersEquity` 0000063754-21-000020 |
| Dividend payout | 44.2% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000063754-21-000020; `NetIncomeLoss` 0000063754-21-000020 |
| Inventory days | 114 days | inventory / cost of revenue x 365 | `InventoryNet` 0000063754-21-000020; `CostOfGoodsAndServicesSold` 0000063754-21-000020 |
| Receivable days | 34 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000063754-21-000020; `Revenues` 0000063754-21-000020 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-11-30
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2016-11-30 | 2017-11-30 | 2018-11-30 | 2019-11-30 | 2020-11-30 |
|---|---|---|---|---|---|
| Revenue | $4.41bn | $4.73bn | $5.30bn | $5.35bn | $5.60bn |
| Net income | $472.3m | $477.4m | $933.4m | $702.7m | $747.4m |
| Operating cash flow | $658.1m | $815.3m | $821.2m | $946.8m | $1.04bn |
| Capex | $153.8m | $182.4m | $169.1m | $173.7m | $225.3m |
| Long-term debt | $1.05bn | $4.44bn | $4.05bn | $3.63bn | $3.75bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.2% a year from fiscal 2016 to 2020 ($4.41bn to $5.60bn).
- Free cash flow was $816.0m against net income of $747.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: share counts dated 2021-02-28: more than 120 days old
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLP | 2021-06-30 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
