---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1001250
ticker: EL
sic: "2844"
research_profile: CONSUMER_STAPLES
as_of: 2018-12-31
fiscal_year: 2018-06-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001001250.json
---

# Estee Lauder Companies Inc (EL)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ESTEE LAUDER COMPANIES INC; CIK 1001250; SIC 2844
- ticker used here: EL
- research profile: **CONSUMER_STAPLES** (SIC 2844 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2018-06-30 (10-K filed 2018-08-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $13.68bn | revenue | `SalesRevenueNet` 0001104659-18-053494 |
| Net income | $1.11bn | net_income | `NetIncomeLoss` 0001104659-18-053494 |
| Operating cash flow | $2.57bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001104659-18-053494 |
| Capital expenditure | $629.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-18-053494 |
| Total assets | $12.57bn | assets | `Assets` 0001104659-18-053494 |
| Equity | $4.69bn | equity | `StockholdersEquity` 0001104659-18-053494 |
| Cash | $2.18bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104659-18-053494 |
| Free cash flow | $1.94bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001104659-18-053494; `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-18-053494 |
| Total debt | $3.54bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0001104659-18-053494 |
| Net margin | 8.1% | net income / revenue | `NetIncomeLoss` 0001104659-18-053494; `SalesRevenueNet` 0001104659-18-053494 |
| Gross margin | 79.2% | gross profit / revenue | `GrossProfit` 0001104659-18-053494; `SalesRevenueNet` 0001104659-18-053494 |
| Operating margin | 15.0% | operating income / revenue | `OperatingIncomeLoss` 0001104659-18-053494; `SalesRevenueNet` 0001104659-18-053494 |
| Revenue growth | 15.7% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0001104659-18-053494; `SalesRevenueNet` 0001104659-18-053494 |
| EBITDA | $2.58bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001104659-18-053494; `DepreciationDepletionAndAmortization` 0001104659-18-053494 |
| Debt / EBITDA | 1.37x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0001104659-18-053494; `OperatingIncomeLoss` 0001104659-18-053494 |
| Interest coverage | 16.03x | operating income / interest expense | `OperatingIncomeLoss` 0001104659-18-053494; `InterestExpense` 0001104659-18-053494 |
| Operating cash flow / debt | 72.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001104659-18-053494; `DebtLongtermAndShorttermCombinedAmount` 0001104659-18-053494 |
| Long-term debt / equity | 0.76x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0001104659-18-053494; `StockholdersEquity` 0001104659-18-053494 |
| Dividend payout | 49.3% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001104659-18-053494; `NetIncomeLoss` 0001104659-18-053494 |
| Inventory days | 208 days | inventory / cost of revenue x 365 | `InventoryNet` 0001104659-18-053494; `CostOfGoodsAndServicesSold` 0001104659-18-053494 |
| Receivable days | 40 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001104659-18-053494; `SalesRevenueNet` 0001104659-18-053494 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-06-30
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2014-06-30 | 2015-06-30 | 2016-06-30 | 2017-06-30 | 2018-06-30 |
|---|---|---|---|---|---|
| Revenue | $10.97bn | $10.78bn | $11.26bn | $11.82bn | $13.68bn |
| Net income | $1.20bn | $1.09bn | $1.11bn | $1.25bn | $1.11bn |
| Operating cash flow | $1.54bn | $1.94bn | $1.79bn | $1.80bn | $2.57bn |
| Capex | $510.2m | $473.0m | $525.0m | $504.0m | $629.0m |
| Long-term debt | $1.32bn | $1.60bn | $1.91bn | $3.38bn | $3.36bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.7% a year from fiscal 2014 to 2018 ($10.97bn to $13.68bn).
- Free cash flow was $1.94bn against net income of $1.11bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of EL cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLB | 2018-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
