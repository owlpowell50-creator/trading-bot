---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1725255
ticker: AHCO
sic: "8082"
research_profile: HEALTH_CARE
as_of: 2022-09-30
fiscal_year: 2021-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb631/cases/FB631-2022-09-30-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001725255.json
---

# AdaptHealth Corp. (AHCO)

> [!info] Built only from SEC filings filed on or before 2022-09-30 (source: `data/fb631/cases/FB631-2022-09-30-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AdaptHealth Corp.; CIK 1725255; SIC 8082
- ticker used here: AHCO
- former SPAC or shell (combined): closing 2019-11-07, public 2019-11-14 (BOT 1 contract FD-691, `state/fb691/registry.json`). 7 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **HEALTH_CARE** (SIC 8082 -> HEALTH_CARE)

## Fiscal year ending 2021-12-31 (10-K filed 2022-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.45bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603 |
| Net income | $156.2m | net_income | `NetIncomeLoss` 0001558370-22-002603 |
| Operating cash flow | $275.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001558370-22-002603 |
| Capital expenditure | $203.3m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-22-002603 |
| Total assets | $5.25bn | assets | `Assets` 0001558370-22-002603 |
| Equity | $2.06bn | equity | `StockholdersEquity` 0001558370-22-002603 |
| Cash | $149.6m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0001558370-22-002603 |
| Free cash flow | $72.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001558370-22-002603; `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-22-002603 |
| Total debt | $2.20bn | LongTermDebt | `LongTermDebt` 0001558370-22-002603 |
| Net margin | 6.4% | net income / revenue | `NetIncomeLoss` 0001558370-22-002603; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603 |
| Gross margin | 18.2% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603; `CostOfRevenue` 0001558370-22-002603 |
| Operating margin | 9.2% | operating income / revenue | `OperatingIncomeLoss` 0001558370-22-002603; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603 |
| Revenue growth | 132.4% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603 |
| EBITDA | $483.7m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001558370-22-002603; `DepreciationDepletionAndAmortization` 0001558370-22-002603 |
| Debt / EBITDA | 4.56x | total debt / EBITDA | `LongTermDebt` 0001558370-22-002603; `OperatingIncomeLoss` 0001558370-22-002603 |
| Interest coverage | 2.37x | operating income / interest expense | `OperatingIncomeLoss` 0001558370-22-002603; `InterestExpense` 0001558370-22-002603 |
| Operating cash flow / debt | 12.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001558370-22-002603; `LongTermDebt` 0001558370-22-002603 |
| Long-term debt / equity | 1.07x | total debt / equity | `LongTermDebt` 0001558370-22-002603; `StockholdersEquity` 0001558370-22-002603 |
| Capex / depreciation | 0.79x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-22-002603; `DepreciationDepletionAndAmortization` 0001558370-22-002603 |
| Capex / operating cash flow | 73.7% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-22-002603; `NetCashProvidedByUsedInOperatingActivities` 0001558370-22-002603 |
| Capex / revenue | 8.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001558370-22-002603; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001558370-22-002603 |
| Shares outstanding (cover page) | 133.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001558370-22-002603 |

Not reported as a number, with the reason:

- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2021-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|
| Revenue | $345.3m | $529.6m | $1.06bn | $2.45bn |
| Net income | $23.3m | -$21.3m | -$161.6m | $156.2m |
| Operating cash flow | $68.4m | $60.4m | $195.6m | $275.7m |
| Capex | $9.9m | $21.3m | $39.8m | $203.3m |
| Long-term debt | $127.1m | $395.1m | $776.6m | $2.18bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +92.3% a year from fiscal 2018 to 2021 ($345.3m to $2.45bn).
- Free cash flow was $72.4m against net income of $156.2m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-09-30-S4 | 2022-09-30 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
