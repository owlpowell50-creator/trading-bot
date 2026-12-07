---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1698990
ticker: MGY
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2025-03-31
fiscal_year: 2024-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb631/cases/FB631-2025-03-31-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001698990.json
---

# Magnolia Oil & Gas Corp (MGY)

> [!info] Built only from SEC filings filed on or before 2025-03-31 (source: `data/fb631/cases/FB631-2025-03-31-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Magnolia Oil & Gas Corp; CIK 1698990; SIC 1311
- ticker used here: MGY
- former SPAC or shell (combined): closing 2018-07-31, public 2018-08-06 (BOT 1 contract FD-691, `state/fb691/registry.json`). 5 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.32bn | revenue | `Revenues` 0001698990-25-000006 |
| Net income | $366.0m | net_income | `NetIncomeLoss` 0001698990-25-000006 |
| Operating cash flow | $920.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001698990-25-000006 |
| Total assets | $2.82bn | assets | `Assets` 0001698990-25-000006 |
| Equity | $1.97bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001698990-25-000006 |
| Cash | $260.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001698990-25-000006 |
| Free cash flow | $920.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001698990-25-000006 |
| Total debt | $392.5m | LongTermDebt | `LongTermDebt` 0001698990-25-000006 |
| Net margin | 27.8% | net income / revenue | `NetIncomeLoss` 0001698990-25-000006; `Revenues` 0001698990-25-000006 |
| Operating margin | 38.9% | operating income / revenue | `OperatingIncomeLoss` 0001698990-25-000006; `Revenues` 0001698990-25-000006 |
| Revenue growth | 7.2% | revenue / prior-year revenue - 1 | `Revenues` 0001698990-25-000006; `Revenues` 0001698990-25-000006 |
| EBITDA | $926.5m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001698990-25-000006; `DepreciationDepletionAndAmortization` 0001698990-25-000006 |
| Debt / EBITDA | 0.42x | total debt / EBITDA | `LongTermDebt` 0001698990-25-000006; `OperatingIncomeLoss` 0001698990-25-000006 |
| Interest coverage | 15.07x | operating income / interest expense | `OperatingIncomeLoss` 0001698990-25-000006; `InterestPaidNet` 0001698990-25-000006 |
| Operating cash flow / debt | 234.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001698990-25-000006; `LongTermDebt` 0001698990-25-000006 |
| Long-term debt / equity | 0.20x | total debt / equity | `LongTermDebt` 0001698990-25-000006; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001698990-25-000006 |
| Dividend payout | 26.7% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001698990-25-000006; `NetIncomeLoss` 0001698990-25-000006 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2024-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Shares outstanding (cover page): UNAVAILABLE: no cover-page count

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | $541.3m | $1.08bn | $1.69bn | $1.23bn | $1.32bn |
| Net income | -$1.21bn | $417.3m | $893.8m | $388.3m | $366.0m |
| Operating cash flow | $310.1m | $788.5m | $1.30bn | $855.8m | $920.9m |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $391.1m | $388.1m | $390.4m | $392.8m | $392.5m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +24.9% a year from fiscal 2020 to 2024 ($541.3m to $1.32bn).
- Free cash flow was $920.9m against net income of $366.0m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 0.42x is below the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 15.07x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-03-31-S4 | 2025-03-31 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
