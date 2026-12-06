---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1699150
ticker: IR
sic: "3560"
research_profile: INDUSTRIAL
as_of: 2021-12-31
fiscal_year: 2020-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001699150.json
---

# Ingersoll Rand Inc. (IR)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Ingersoll Rand Inc.; CIK 1699150; SIC 3560
- ticker used here: IR
- research profile: **INDUSTRIAL** (SIC 3560 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $4.91bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Net income | -$33.3m | net_income | `NetIncomeLoss` 0001628280-21-003454 |
| Operating cash flow | $914.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-21-003454 |
| Capital expenditure | $48.7m | capex | `PaymentsToAcquireProductiveAssets` 0001628280-21-003454 |
| Total assets | $16.06bn | assets | `Assets` 0001628280-21-003454 |
| Equity | $9.12bn | equity | `StockholdersEquity` 0001628280-21-003454 |
| Cash | $1.75bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-21-003454 |
| Free cash flow | $865.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-21-003454; `PaymentsToAcquireProductiveAssets` 0001628280-21-003454 |
| Total debt | $3.86bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001628280-21-003454; `ShortTermBorrowings` 0001628280-21-003454 |
| Net margin | -0.7% | net income / revenue | `NetIncomeLoss` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Gross margin | 32.9% | gross profit / revenue | `GrossProfit` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Operating margin | 1.7% | operating income / revenue | `OperatingIncomeLoss` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Revenue growth | 100.3% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| EBITDA | $85.7m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-21-003454 |
| Debt / EBITDA | 45.03x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001628280-21-003454; `ShortTermBorrowings` 0001628280-21-003454 |
| Interest coverage | 0.77x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-21-003454; `InterestExpense` 0001628280-21-003454 |
| Operating cash flow / debt | 23.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-21-003454; `LongTermDebtAndCapitalLeaseObligations` 0001628280-21-003454 |
| Long-term debt / equity | 0.42x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001628280-21-003454; `ShortTermBorrowings` 0001628280-21-003454 |
| Capex / operating cash flow | 5.3% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001628280-21-003454; `NetCashProvidedByUsedInOperatingActivities` 0001628280-21-003454 |
| Capex / revenue | 1.0% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Inventory days | 104 days | inventory / cost of revenue x 365 | `InventoryNet` 0001628280-21-003454; `CostOfRevenue` 0001628280-21-003454 |
| Receivable days | 72 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001628280-21-003454; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003454 |
| Shares outstanding (cover page) | 418.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-21-003454 |

Not reported as a number, with the reason:

- Capex / depreciation: UNAVAILABLE: missing da (concepts ['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization', 'DepreciationAmortizationAndAccretionNet'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-12-31

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $1.94bn | $2.38bn | $2.69bn | $2.45bn | $4.91bn |
| Net income | -$36.6m | $18.4m | $269.4m | $159.1m | -$33.3m |
| Operating cash flow | $165.6m | $200.5m | $444.5m | $343.3m | $914.3m |
| Capex | $74.4m | $56.8m | $52.2m | $43.2m | $48.7m |
| Long-term debt | $2.75bn | $2.02bn | $1.66bn | $1.60bn | $3.86bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +26.1% a year from fiscal 2016 to 2020 ($1.94bn to $4.91bn).
- Free cash flow was $865.6m against net income of -$33.3m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 45.03x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 0.77x is below the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 32.9% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLI | 2021-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
