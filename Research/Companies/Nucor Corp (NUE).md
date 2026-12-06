---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 73309
ticker: NUE
sic: "3312"
research_profile: MATERIALS
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb68/sec/CIK0000073309.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000073309.json
---

# Nucor Corp (NUE)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000073309.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NUCOR CORP; CIK 73309; SIC 3312 (Steel Works, Blast Furnaces & Rolling Mills (Coke Ovens)); fiscal year ends 12-31
- ticker used here: NUE; tickers on file now: NUE
- research profile: **MATERIALS** (SIC 3312 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $32.49bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575 |
| Net income | $1.74bn | net_income | `NetIncomeLoss` 0001193125-26-071575 |
| Operating cash flow | $3.23bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-071575 |
| Capital expenditure | $3.42bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-26-071575 |
| Total assets | $35.10bn | assets | `Assets` 0001193125-26-071575 |
| Equity | $20.94bn | equity | `StockholdersEquity` 0001193125-26-071575 |
| Cash | $2.26bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-26-071575 |
| Free cash flow | -$188.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-071575; `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-26-071575 |
| Total debt | $6.97bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001193125-26-071575; `LongTermDebtCurrent` 0001193125-26-071575 |
| Net margin | 5.4% | net income / revenue | `NetIncomeLoss` 0001193125-26-071575; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575 |
| Gross margin | 11.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575; `CostOfGoodsAndServicesSold` 0001193125-26-071575 |
| Revenue growth | 5.7% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575 |
| EBITDA | $3.96bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0001193125-26-071575; `Depreciation` 0001193125-26-071575 |
| Debt / EBITDA | 1.76x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001193125-26-071575; `LongTermDebtCurrent` 0001193125-26-071575 |
| Interest coverage | 16.11x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0001193125-26-071575; `InterestExpense` 0001193125-26-071575 |
| Operating cash flow / debt | 46.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-071575; `LongTermDebtAndCapitalLeaseObligations` 0001193125-26-071575 |
| Long-term debt / equity | 0.33x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001193125-26-071575; `LongTermDebtCurrent` 0001193125-26-071575 |
| Capex / depreciation | 2.79x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-26-071575; `Depreciation` 0001193125-26-071575 |
| Capex / operating cash flow | 105.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-26-071575; `NetCashProvidedByUsedInOperatingActivities` 0001193125-26-071575 |
| Capex / revenue | 10.5% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-26-071575; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575 |
| Inventory days | 70 days | inventory / cost of revenue x 365 | `InventoryNet` 0001193125-26-071575; `CostOfGoodsAndServicesSold` 0001193125-26-071575 |
| Receivable days | 35 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001193125-26-071575; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001193125-26-071575 |
| Shares outstanding (cover page) | 227.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-26-071575 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2025-12-31

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $36.48bn | $41.51bn | $34.71bn | $30.73bn | $32.49bn |
| Net income | $6.83bn | $7.61bn | $4.53bn | $2.03bn | $1.74bn |
| Operating cash flow | $6.23bn | $10.07bn | $7.11bn | $3.98bn | $3.23bn |
| Capex | $1.62bn | $1.95bn | $2.21bn | $3.17bn | $3.42bn |
| Long-term debt | $4.96bn | $6.61bn | $6.65bn | $5.68bn | $6.91bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -2.9% a year from fiscal 2021 to 2025 ($36.48bn to $32.49bn).
- Free cash flow was -$188.0m against net income of $1.74bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-09-29-XLB | 2017-09-29 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |
| FB64-B-2020-12-31-XLB | 2020-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
