---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1658566
ticker: PR
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2023-03-31
fiscal_year: 2022-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb631/cases/FB631-2023-03-31-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001658566.json
---

# Permian Resources Corp (PR)

> [!info] Built only from SEC filings filed on or before 2023-03-31 (source: `data/fb631/cases/FB631-2023-03-31-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Permian Resources Corp; CIK 1658566; SIC 1311
- ticker used here: PR
- former SPAC or shell (combined): closing 2016-10-11, public 2016-10-11 (BOT 1 contract FD-691, `state/fb691/registry.json`). 4 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2022-12-31 (10-K filed 2023-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.13bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001658566-23-000019 |
| Net income | $515.0m | net_income | `NetIncomeLoss` 0001658566-23-000019 |
| Operating cash flow | $1.37bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001658566-23-000019 |
| Total assets | $8.49bn | assets | `Assets` 0001658566-23-000019 |
| Equity | $2.94bn | equity | `StockholdersEquity` 0001658566-23-000019 |
| Cash | $59.5m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001658566-23-000019 |
| Free cash flow | $1.37bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001658566-23-000019 |
| Total debt | $2.14bn | LongTermDebt | `LongTermDebt` 0001658566-23-000019 |
| Net margin | 24.2% | net income / revenue | `NetIncomeLoss` 0001658566-23-000019; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001658566-23-000019 |
| Operating margin | 47.3% | operating income / revenue | `OperatingIncomeLoss` 0001658566-23-000019; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001658566-23-000019 |
| Revenue growth | 106.9% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001658566-23-000019; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001658566-23-000019 |
| EBITDA | $1.01bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001658566-23-000019 |
| Debt / EBITDA | 2.12x | total debt / EBITDA | `LongTermDebt` 0001658566-23-000019; `OperatingIncomeLoss` 0001658566-23-000019 |
| Interest coverage | 10.53x | operating income / interest expense | `OperatingIncomeLoss` 0001658566-23-000019; `InterestExpense` 0001658566-23-000019 |
| Operating cash flow / debt | 64.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001658566-23-000019; `LongTermDebt` 0001658566-23-000019 |
| Long-term debt / equity | 0.73x | total debt / equity | `LongTermDebt` 0001658566-23-000019; `StockholdersEquity` 0001658566-23-000019 |
| Dividend payout | 2.8% | dividends paid / net income | `PaymentsOfDividends` 0001658566-23-000019; `NetIncomeLoss` 0001658566-23-000019 |
| Shares outstanding (cover page) | 284.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001658566-22-000022 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2022-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Capex / depreciation: UNAVAILABLE: missing capex, da (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Revenue | $891.0m | $944.3m | $580.5m | $1.03bn | $2.13bn |
| Net income | $199.9m | $15.8m | -$682.8m | $138.2m | $515.0m |
| Operating cash flow | $670.0m | $564.2m | $171.4m | $525.6m | $1.37bn |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $691.6m | $1.06bn | $1.07bn | $825.6m | $2.14bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +24.4% a year from fiscal 2018 to 2022 ($891.0m to $2.13bn).
- Free cash flow was $1.37bn against net income of $515.0m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.12x is above the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 10.53x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-03-31-S4 | 2023-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
