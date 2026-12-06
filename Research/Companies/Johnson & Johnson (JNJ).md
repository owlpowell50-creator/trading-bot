---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 200406
ticker: JNJ
sic: "2834"
research_profile: BIOPHARMA
as_of: 2022-03-31
fiscal_year: 2022-01-02
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb631/cases/FB631-2022-03-31-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000200406.json
---

# Johnson & Johnson (JNJ)

> [!info] Built only from SEC filings filed on or before 2022-03-31 (source: `data/fb631/cases/FB631-2022-03-31-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: JOHNSON & JOHNSON; CIK 200406; SIC 2834
- ticker used here: JNJ
- research profile: **BIOPHARMA** (SIC 2834 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2022-01-02 (10-K filed 2022-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $93.78bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022 |
| Net income | $20.88bn | net_income | `NetIncomeLoss` 0000200406-22-000022 |
| Operating cash flow | $23.41bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000200406-22-000022 |
| Capital expenditure | $3.65bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000200406-22-000022 |
| Total assets | $182.02bn | assets | `Assets` 0000200406-22-000022 |
| Equity | $74.02bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000200406-22-000022 |
| Cash | $14.49bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000200406-22-000022 |
| Free cash flow | $19.76bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000200406-22-000022; `PaymentsToAcquirePropertyPlantAndEquipment` 0000200406-22-000022 |
| Total debt | $32.12bn | LongTermDebt | `LongTermDebt` 0000200406-22-000022 |
| Net margin | 22.3% | net income / revenue | `NetIncomeLoss` 0000200406-22-000022; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022 |
| Gross margin | 68.2% | gross profit / revenue | `GrossProfit` 0000200406-22-000022; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022 |
| Revenue growth | 13.6% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022 |
| EBITDA | $30.35bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0000200406-22-000022; `DepreciationDepletionAndAmortization` 0000200406-22-000022 |
| Debt / EBITDA | 1.06x | total debt / EBITDA | `LongTermDebt` 0000200406-22-000022; `InterestExpense` 0000200406-22-000022 |
| Interest coverage | 125.46x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0000200406-22-000022; `InterestExpense` 0000200406-22-000022 |
| Operating cash flow / debt | 72.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000200406-22-000022; `LongTermDebt` 0000200406-22-000022 |
| Long-term debt / equity | 0.43x | total debt / equity | `LongTermDebt` 0000200406-22-000022; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000200406-22-000022 |
| R&D expense | $14.71bn | rnd | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0000200406-22-000022 |
| R&D / revenue | 15.7% | R&D / revenue | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0000200406-22-000022; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000200406-22-000022 |
| Shares outstanding (cover page) | 2,629.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000200406-22-000022 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Dividend payout: UNAVAILABLE: no dividends or net income

## Five fiscal years

| Item | 2017 | 2018-12-30 | 2019-12-29 | 2021-01-03 | 2022-01-02 |
|---|---|---|---|---|---|
| Revenue | $76.45bn | $81.58bn | $82.06bn | $82.58bn | $93.78bn |
| Net income | $1.30bn | $15.30bn | $15.12bn | $14.71bn | $20.88bn |
| Operating cash flow | $21.06bn | $22.20bn | $23.42bn | $23.54bn | $23.41bn |
| Capex | $3.28bn | $3.67bn | $3.50bn | $3.35bn | $3.65bn |
| Long-term debt | $30.68bn | $27.68bn | $26.49bn | $32.63bn | $29.98bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.2% a year from fiscal 2017 to 2022 ($76.45bn to $93.78bn).
- Free cash flow was $19.76bn against net income of $20.88bn: cash earnings fell short of accounting earnings.
- R&D / revenue of 15.7% is below the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-03-31-S1 | 2022-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
