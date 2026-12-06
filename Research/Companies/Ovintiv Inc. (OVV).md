---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1792580
ticker: OVV
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001792580.json
---

# Ovintiv Inc. (OVV)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Ovintiv Inc.; CIK 1792580; SIC 1311
- ticker used here: OVV
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-21)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.73bn | revenue | `Revenues` 0001564590-20-005663 |
| Net income | $234.0m | net_income | `NetIncomeLoss` 0001564590-20-005663 |
| Operating cash flow | $2.92bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005663 |
| Capital expenditure | $2.63bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005663 |
| Total assets | $21.49bn | assets | `Assets` 0001564590-20-005663 |
| Equity | $9.93bn | equity | `StockholdersEquity` 0001564590-20-005663 |
| Cash | $190.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-20-005663 |
| Free cash flow | $295.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005663; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005663 |
| Total debt | $6.97bn | LongTermDebt | `LongTermDebt` 0001564590-20-005663 |
| Net margin | 3.5% | net income / revenue | `NetIncomeLoss` 0001564590-20-005663; `Revenues` 0001564590-20-005663 |
| Operating margin | 8.9% | operating income / revenue | `OperatingIncomeLoss` 0001564590-20-005663; `Revenues` 0001564590-20-005663 |
| Revenue growth | 13.3% | revenue / prior-year revenue - 1 | `Revenues` 0001564590-20-005663; `Revenues` 0001564590-20-005663 |
| EBITDA | $2.61bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001564590-20-005663; `DepreciationDepletionAndAmortization` 0001564590-20-005663 |
| Debt / EBITDA | 2.67x | total debt / EBITDA | `LongTermDebt` 0001564590-20-005663; `OperatingIncomeLoss` 0001564590-20-005663 |
| Interest coverage | 1.57x | operating income / interest expense | `OperatingIncomeLoss` 0001564590-20-005663; `InterestExpense` 0001564590-20-005663 |
| Operating cash flow / debt | 41.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005663; `LongTermDebt` 0001564590-20-005663 |
| Long-term debt / equity | 0.70x | total debt / equity | `LongTermDebt` 0001564590-20-005663; `StockholdersEquity` 0001564590-20-005663 |
| Capex / depreciation | 1.30x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005663; `DepreciationDepletionAndAmortization` 0001564590-20-005663 |
| Capex / operating cash flow | 89.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005663; `NetCashProvidedByUsedInOperatingActivities` 0001564590-20-005663 |
| Capex / revenue | 39.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-20-005663; `Revenues` 0001564590-20-005663 |
| Dividend payout | 43.6% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001564590-20-005663; `NetIncomeLoss` 0001564590-20-005663 |
| Shares outstanding (cover page) | 259.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001564590-20-005663 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])

## Five fiscal years

| Item | 2017 | 2018 | 2019 |
|---|---|---|---|
| Revenue | $4.44bn | $5.94bn | $6.73bn |
| Net income | $827.0m | $1.07bn | $234.0m |
| Operating cash flow | $1.05bn | $2.30bn | $2.92bn |
| Capex | $1.80bn | $1.98bn | $2.63bn |
| Long-term debt | n/a | $3.70bn | $6.97bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +23.0% a year from fiscal 2017 to 2019 ($4.44bn to $6.73bn).
- Free cash flow was $295.0m against net income of $234.0m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.67x is above the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 1.57x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2019-12-31: the map picks Revenues 6,726,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 7,013,000,000 (+4.3%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLE | 2020-06-30 | INSUFFICIENT EVIDENCE | G1 missing evidence | NEGATIVE / INSUFFICIENT |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
