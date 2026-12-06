---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1116942
ticker: TTMI
sic: "3672"
research_profile: INDUSTRIAL
as_of: 2025-09-30
fiscal_year: 2024-12-30
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2025-09-30-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001116942.json
---

# TTM Technologies Inc (TTMI)

> [!info] Built only from SEC filings filed on or before 2025-09-30 (source: `data/fb631/cases/FB631-2025-09-30-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TTM TECHNOLOGIES INC; CIK 1116942; SIC 3672
- ticker used here: TTMI
- research profile: **INDUSTRIAL** (SIC 3672 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2024-12-30 (10-K filed 2025-02-21)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.44bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Net income | $56.3m | net_income | `NetIncomeLoss` 0000950170-25-024839 |
| Operating cash flow | $236.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-024839 |
| Capital expenditure | $185.7m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-024839 |
| Total assets | $3.47bn | assets | `Assets` 0000950170-25-024839 |
| Equity | $1.56bn | equity | `StockholdersEquity` 0000950170-25-024839 |
| Cash | $503.9m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-25-024839 |
| Free cash flow | $51.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-024839; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-024839 |
| Total debt | $918.2m | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0000950170-25-024839 |
| Net margin | 2.3% | net income / revenue | `NetIncomeLoss` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Gross margin | 19.5% | gross profit / revenue | `GrossProfit` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Operating margin | 4.8% | operating income / revenue | `OperatingIncomeLoss` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Revenue growth | 9.4% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| EBITDA | $221.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-25-024839; `Depreciation` 0000950170-25-024839 |
| Debt / EBITDA | 4.15x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0000950170-25-024839; `OperatingIncomeLoss` 0000950170-25-024839 |
| Interest coverage | 2.44x | operating income / interest expense | `OperatingIncomeLoss` 0000950170-25-024839; `InterestExpenseNonoperating` 0000950170-25-024839 |
| Operating cash flow / debt | 25.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-024839; `DebtAndCapitalLeaseObligations` 0000950170-25-024839 |
| Long-term debt / equity | 0.59x | total debt / equity | `DebtAndCapitalLeaseObligations` 0000950170-25-024839; `StockholdersEquity` 0000950170-25-024839 |
| Capex / depreciation | 1.77x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-024839; `Depreciation` 0000950170-25-024839 |
| Capex / operating cash flow | 78.4% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-024839; `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-024839 |
| Capex / revenue | 7.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Inventory days | 42 days | inventory / cost of revenue x 365 | `InventoryNet` 0000950170-25-024839; `CostOfGoodsAndServicesSold` 0000950170-25-024839 |
| Receivable days | 67 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000950170-25-024839; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-024839 |
| Shares outstanding (cover page) | 102.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-25-024839 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2024-12-30

## Five fiscal years

| Item | 2020-12-28 | 2022-01-03 | 2023-01-02 | 2024-01-01 | 2024-12-30 |
|---|---|---|---|---|---|
| Revenue | $2.11bn | $2.25bn | $2.50bn | $2.23bn | $2.44bn |
| Net income | $177.5m | $54.4m | $94.6m | -$18.7m | $56.3m |
| Operating cash flow | $287.2m | $176.6m | $272.9m | $187.3m | $236.9m |
| Capex | $103.3m | $82.0m | $102.9m | $160.2m | $185.7m |
| Long-term debt | $842.9m | $927.8m | $879.4m | $914.3m | $914.4m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.8% a year from fiscal 2020 to 2024 ($2.11bn to $2.44bn).
- Free cash flow was $51.2m against net income of $56.3m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.15x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 2.44x is below the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 19.5% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-09-30-S3 | 2025-09-30 | NO TRADE | FB63.1 case | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
