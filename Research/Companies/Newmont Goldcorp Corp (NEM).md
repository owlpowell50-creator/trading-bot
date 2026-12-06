---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1164727
ticker: NEM
sic: "1040"
research_profile: MATERIALS
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001164727.json
---

# Newmont Goldcorp Corp (NEM)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NEWMONT GOLDCORP CORP /DE/; CIK 1164727; SIC 1040
- ticker used here: NEM
- research profile: **MATERIALS** (SIC 1040 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-21)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $7.25bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806 |
| Net income | $341.0m | net_income | `NetIncomeLoss` 0001558370-19-000806 |
| Operating cash flow | $1.83bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000806 |
| Capital expenditure | $1.03bn | capex | `PaymentsToAcquireProductiveAssets` 0001558370-19-000806 |
| Total assets | $20.71bn | assets | `Assets` 0001558370-19-000806 |
| Equity | $10.50bn | equity | `StockholdersEquity` 0001558370-19-000806 |
| Cash | $3.40bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001558370-19-000806 |
| Free cash flow | $795.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000806; `PaymentsToAcquireProductiveAssets` 0001558370-19-000806 |
| Total debt | $4.04bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001558370-19-000806; `LongTermDebtCurrent` 0001558370-19-000806 |
| Net margin | 4.7% | net income / revenue | `NetIncomeLoss` 0001558370-19-000806; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806 |
| Revenue growth | -1.7% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806 |
| EBITDA | $2.14bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestPaidNet` 0001558370-19-000806; `DepreciationDepletionAndAmortization` 0001558370-19-000806 |
| Debt / EBITDA | 1.89x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001558370-19-000806; `LongTermDebtCurrent` 0001558370-19-000806 |
| Interest coverage | 4.93x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestPaidNet` 0001558370-19-000806; `InterestPaidNet` 0001558370-19-000806 |
| Operating cash flow / debt | 45.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000806; `LongTermDebtNoncurrent` 0001558370-19-000806 |
| Long-term debt / equity | 0.39x | total debt / equity | `LongTermDebtNoncurrent` 0001558370-19-000806; `LongTermDebtCurrent` 0001558370-19-000806 |
| Capex / depreciation | 0.85x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001558370-19-000806; `DepreciationDepletionAndAmortization` 0001558370-19-000806 |
| Capex / operating cash flow | 56.5% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001558370-19-000806; `NetCashProvidedByUsedInOperatingActivities` 0001558370-19-000806 |
| Capex / revenue | 14.2% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001558370-19-000806; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806 |
| Receivable days | 13 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001558370-19-000806; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-19-000806 |
| Shares outstanding (cover page) | 532.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001558370-19-000806 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Inventory days: UNAVAILABLE: missing inventory, cost_of_revenue (concepts ['InventoryNet'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2018-12-31

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $6.82bn | $6.08bn | $6.71bn | $7.38bn | $7.25bn |
| Net income | $508.0m | $220.0m | -$629.0m | -$114.0m | $341.0m |
| Operating cash flow | $1.44bn | $2.15bn | $2.79bn | $2.12bn | $1.83bn |
| Capex | $1.04bn | $1.31bn | $1.13bn | $866.0m | $1.03bn |
| Long-term debt | $6.48bn | $5.85bn | $4.05bn | $4.04bn | $3.42bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +1.6% a year from fiscal 2014 to 2018 ($6.82bn to $7.25bn).
- Free cash flow was $795.0m against net income of $341.0m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLB | 2019-06-28 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
