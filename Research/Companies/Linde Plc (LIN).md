---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1707925
ticker: LIN
sic: "2810"
research_profile: MATERIALS
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001707925.json
---

# Linde Plc (LIN)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: LINDE PLC; CIK 1707925; SIC 2810
- ticker used here: LIN
- research profile: **MATERIALS** (SIC 2810 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $27.24bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| Net income | $2.50bn | net_income | `NetIncomeLoss` 0001628280-21-003574 |
| Operating cash flow | $7.43bn | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001628280-21-003574 |
| Capital expenditure | $3.40bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-21-003574 |
| Total assets | $88.23bn | assets | `Assets` 0001628280-21-003574 |
| Equity | $47.32bn | equity | `StockholdersEquity` 0001628280-21-003574 |
| Cash | $3.75bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-21-003574 |
| Free cash flow | $4.03bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001628280-21-003574; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-21-003574 |
| Total debt | $16.15bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0001628280-21-003574 |
| Net margin | 9.2% | net income / revenue | `NetIncomeLoss` 0001628280-21-003574; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| Operating margin | 12.2% | operating income / revenue | `OperatingIncomeLoss` 0001628280-21-003574; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| Revenue growth | -3.5% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| EBITDA | $7.95bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-21-003574; `DepreciationAndAmortization` 0001628280-21-003574 |
| Debt / EBITDA | 2.03x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0001628280-21-003574; `OperatingIncomeLoss` 0001628280-21-003574 |
| Interest coverage | 11.99x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-21-003574; `InterestExpenseDebt` 0001628280-21-003574 |
| Operating cash flow / debt | 46.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001628280-21-003574; `DebtLongtermAndShorttermCombinedAmount` 0001628280-21-003574 |
| Long-term debt / equity | 0.34x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0001628280-21-003574; `StockholdersEquity` 0001628280-21-003574 |
| Capex / depreciation | 0.73x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-21-003574; `DepreciationAndAmortization` 0001628280-21-003574 |
| Capex / operating cash flow | 45.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-21-003574; `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001628280-21-003574 |
| Capex / revenue | 12.5% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-21-003574; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| Receivable days | 56 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001628280-21-003574; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-21-003574 |
| Shares outstanding (cover page) | 522.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-21-003574 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-12-31

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $10.53bn | $11.36bn | $14.84bn | $28.23bn | $27.24bn |
| Net income | $1.50bn | $1.25bn | $4.38bn | $2.29bn | $2.50bn |
| Operating cash flow | $2.79bn | $3.04bn | $3.65bn | $6.12bn | $7.43bn |
| Capex | $1.47bn | $1.31bn | $1.88bn | $3.68bn | $3.40bn |
| Long-term debt | n/a | $7.78bn | $12.29bn | $10.69bn | $12.15bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +26.8% a year from fiscal 2016 to 2020 ($10.53bn to $27.24bn).
- Free cash flow was $4.03bn against net income of $2.50bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLB | 2021-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
