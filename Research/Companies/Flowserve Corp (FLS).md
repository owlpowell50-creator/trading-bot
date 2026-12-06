---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 30625
ticker: FLS
sic: "3561"
research_profile: INDUSTRIAL
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000030625.json
---

# Flowserve Corp (FLS)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: FLOWSERVE CORP; CIK 30625; SIC 3561
- ticker used here: FLS
- research profile: **INDUSTRIAL** (SIC 3561 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.94bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Net income | $253.7m | net_income | `NetIncomeLoss` 0000030625-20-000007 |
| Operating cash flow | $312.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000030625-20-000007 |
| Capital expenditure | $66.2m | capex | `PaymentsToAcquireProductiveAssets` 0000030625-20-000007 |
| Total assets | $4.92bn | assets | `Assets` 0000030625-20-000007 |
| Equity | $1.79bn | equity | `StockholdersEquity` 0000030625-20-000007 |
| Cash | $671.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000030625-20-000007 |
| Free cash flow | $246.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000030625-20-000007; `PaymentsToAcquireProductiveAssets` 0000030625-20-000007 |
| Total debt | $1.38bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0000030625-20-000007 |
| Net margin | 6.4% | net income / revenue | `NetIncomeLoss` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Gross margin | 32.8% | gross profit / revenue | `GrossProfit` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Operating margin | 10.3% | operating income / revenue | `OperatingIncomeLoss` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Revenue growth | 2.9% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| EBITDA | $510.5m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000030625-20-000007; `DepreciationDepletionAndAmortization` 0000030625-20-000007 |
| Debt / EBITDA | 2.70x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0000030625-20-000007; `OperatingIncomeLoss` 0000030625-20-000007 |
| Interest coverage | 7.39x | operating income / interest expense | `OperatingIncomeLoss` 0000030625-20-000007; `InterestExpense` 0000030625-20-000007 |
| Operating cash flow / debt | 22.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000030625-20-000007; `DebtAndCapitalLeaseObligations` 0000030625-20-000007 |
| Long-term debt / equity | 0.77x | total debt / equity | `DebtAndCapitalLeaseObligations` 0000030625-20-000007; `StockholdersEquity` 0000030625-20-000007 |
| Capex / depreciation | 0.63x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000030625-20-000007; `DepreciationDepletionAndAmortization` 0000030625-20-000007 |
| Capex / operating cash flow | 21.2% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000030625-20-000007; `NetCashProvidedByUsedInOperatingActivities` 0000030625-20-000007 |
| Capex / revenue | 1.7% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Inventory days | 91 days | inventory / cost of revenue x 365 | `InventoryNet` 0000030625-20-000007; `CostOfGoodsAndServicesSold` 0000030625-20-000007 |
| Receivable days | 74 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000030625-20-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000030625-20-000007 |
| Remaining performance obligations (backlog) | $709.0m | backlog | `RevenueRemainingPerformanceObligation` 0000030625-20-000007 |
| Shares outstanding (cover page) | 130.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000030625-20-000007 |

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $4.56bn | $3.99bn | $3.66bn | $3.83bn | $3.94bn |
| Net income | $258.4m | $132.5m | $2.7m | $119.7m | $253.7m |
| Operating cash flow | $440.8m | $240.5m | $311.1m | $190.8m | $312.7m |
| Capex | $181.9m | $89.7m | $61.6m | $84.0m | $66.2m |
| Long-term debt | $1.56bn | $1.49bn | $1.50bn | $1.41bn | $1.37bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -3.5% a year from fiscal 2015 to 2019 ($4.56bn to $3.94bn).
- Free cash flow was $246.6m against net income of $253.7m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 2.70x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 7.39x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 32.8% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- **ZERO_REVENUE_PICKED**: year ending 2017-12-31: the map's first concept Revenues is 0 while RevenueFromContractWithCustomerExcludingAssessedTax 3,660,831,000, SalesRevenueNet 3,660,831,000; the table shows no revenue
- **ZERO_REVENUE_PICKED**: year ending 2018-12-31: the map's first concept Revenues is 0 while RevenueFromContractWithCustomerExcludingAssessedTax 3,832,666,000; the table shows no revenue
- **ZERO_REVENUE_PICKED**: year ending 2019-12-31: the map's first concept Revenues is 0 while RevenueFromContractWithCustomerExcludingAssessedTax 3,944,850,000; the table shows no revenue
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLI | 2020-06-30 | INSUFFICIENT EVIDENCE | G1 missing evidence | INSUFFICIENT / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
