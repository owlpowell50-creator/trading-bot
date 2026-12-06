---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1035002
ticker: VLO
sic: "2911"
research_profile: ENERGY_PRODUCER
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001035002.json
---

# Valero Energy Corp (VLO)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: VALERO ENERGY CORP/TX; CIK 1035002; SIC 2911
- ticker used here: VLO
- research profile: **ENERGY_PRODUCER** (SIC 2911 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $64.91bn | revenue | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051 |
| Net income | -$1.42bn | net_income | `NetIncomeLoss` 0001035002-21-000051 |
| Operating cash flow | $948.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001035002-21-000051 |
| Capital expenditure | $2.44bn | capex | `PaymentsToAcquireProductiveAssets` 0001035002-21-000051 |
| Total assets | $51.77bn | assets | `Assets` 0001035002-21-000051 |
| Equity | $18.80bn | equity | `StockholdersEquity` 0001035002-21-000051 |
| Cash | $3.31bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001035002-21-000051 |
| Free cash flow | -$1.49bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001035002-21-000051; `PaymentsToAcquireProductiveAssets` 0001035002-21-000051 |
| Total debt | $13.74bn | long-term debt (non-current) + current debt | `LongTermDebt` 0001035002-21-000051; `DebtCurrent` 0001035002-21-000051 |
| Net margin | -2.2% | net income / revenue | `NetIncomeLoss` 0001035002-21-000051; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051 |
| Gross margin | -1.1% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051; `CostOfRevenue` 0001035002-21-000051 |
| Operating margin | -2.4% | operating income / revenue | `OperatingIncomeLoss` 0001035002-21-000051; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051 |
| Revenue growth | -40.1% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051 |
| EBITDA | -$1.53bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001035002-21-000051; `DepreciationAndAmortization` 0001035002-21-000051 |
| Operating cash flow / debt | 6.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001035002-21-000051; `LongTermDebt` 0001035002-21-000051 |
| Long-term debt / equity | 0.73x | total debt / equity | `LongTermDebt` 0001035002-21-000051; `DebtCurrent` 0001035002-21-000051 |
| Capex / depreciation | 50.75x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001035002-21-000051; `DepreciationAndAmortization` 0001035002-21-000051 |
| Capex / operating cash flow | 257.0% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001035002-21-000051; `NetCashProvidedByUsedInOperatingActivities` 0001035002-21-000051 |
| Capex / revenue | 3.8% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001035002-21-000051; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001035002-21-000051 |
| Shares outstanding (cover page) | 408.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001035002-21-000051 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $75.66bn | $93.98bn | $117.03bn | $108.32bn | $64.91bn |
| Net income | $2.29bn | $4.07bn | $3.12bn | $2.42bn | -$1.42bn |
| Operating cash flow | $4.82bn | $5.48bn | $4.37bn | $5.53bn | $948.0m |
| Capex | $1.28bn | $1.35bn | $3.38bn | $2.85bn | $2.44bn |
| Long-term debt | $7.93bn | $8.31bn | $8.50bn | $8.88bn | $13.01bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -3.8% a year from fiscal 2016 to 2020 ($75.66bn to $64.91bn).
- Free cash flow was -$1.49bn against net income of -$1.42bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLE | 2021-06-30 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
