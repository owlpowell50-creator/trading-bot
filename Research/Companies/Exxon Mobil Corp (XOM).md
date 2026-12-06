---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 34088
ticker: XOM
sic: "2911"
research_profile: ENERGY_PRODUCER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb68/sec/CIK0000034088.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000034088.json
---

# Exxon Mobil Corp (XOM)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000034088.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: EXXON MOBIL CORP; CIK 34088; SIC 2911 (Petroleum Refining); fiscal year ends 12-31
- ticker used here: XOM
- names on file over time: EXXON CORP (1994-05-11 to 1999-11-30). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **ENERGY_PRODUCER** (SIC 2911 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $332.24bn | revenue | `Revenues` 0000034088-26-000045 |
| Net income | $28.84bn | net_income | `NetIncomeLoss` 0000034088-26-000045 |
| Operating cash flow | $51.97bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000034088-26-000045 |
| Capital expenditure | $28.36bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000034088-26-000045 |
| Total assets | $448.98bn | assets | `Assets` 0000034088-26-000045 |
| Equity | $259.39bn | equity | `StockholdersEquity` 0000034088-26-000045 |
| Cash | $10.68bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000034088-26-000045 |
| Free cash flow | $23.61bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000034088-26-000045; `PaymentsToAcquirePropertyPlantAndEquipment` 0000034088-26-000045 |
| Total debt | $40.44bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000034088-26-000045; `LongTermDebtCurrent` 0000034088-26-000045 |
| Net margin | 8.7% | net income / revenue | `NetIncomeLoss` 0000034088-26-000045; `Revenues` 0000034088-26-000045 |
| Revenue growth | -5.0% | revenue / prior-year revenue - 1 | `Revenues` 0000034088-26-000045; `Revenues` 0000034088-26-000045 |
| EBITDA | $67.86bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0000034088-26-000045; `DepreciationDepletionAndAmortization` 0000034088-26-000045 |
| Debt / EBITDA | 0.60x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000034088-26-000045; `LongTermDebtCurrent` 0000034088-26-000045 |
| Interest coverage | 69.44x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0000034088-26-000045; `InterestExpense` 0000034088-26-000045 |
| Operating cash flow / debt | 128.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000034088-26-000045; `LongTermDebtAndCapitalLeaseObligations` 0000034088-26-000045 |
| Long-term debt / equity | 0.16x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000034088-26-000045; `LongTermDebtCurrent` 0000034088-26-000045 |
| Capex / depreciation | 1.09x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000034088-26-000045; `DepreciationDepletionAndAmortization` 0000034088-26-000045 |
| Capex / operating cash flow | 54.6% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000034088-26-000045; `NetCashProvidedByUsedInOperatingActivities` 0000034088-26-000045 |
| Capex / revenue | 8.5% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000034088-26-000045; `Revenues` 0000034088-26-000045 |
| Dividend payout | 59.7% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000034088-26-000045; `NetIncomeLoss` 0000034088-26-000045 |
| Shares outstanding (cover page) | 4,166.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000034088-26-000045 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $285.64bn | $413.68bn | $344.58bn | $349.58bn | $332.24bn |
| Net income | $23.04bn | $55.74bn | $36.01bn | $33.68bn | $28.84bn |
| Operating cash flow | $48.13bn | $76.80bn | $55.37bn | $55.02bn | $51.97bn |
| Capex | $12.08bn | $18.41bn | $21.92bn | $24.31bn | $28.36bn |
| Long-term debt | $43.43bn | $40.56bn | $37.48bn | $36.76bn | $34.24bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.9% a year from fiscal 2021 to 2025 ($285.64bn to $332.24bn).
- Free cash flow was $23.61bn against net income of $28.84bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 0.60x is below the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 69.44x is above the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[Financial data defect registry]]
