---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 899051
ticker: ALL
sic: "6331"
research_profile: INSURER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000899051.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000899051.json
---

# Allstate Corp (ALL)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000899051.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: ALLSTATE CORP; CIK 899051; SIC 6331 (Fire, Marine & Casualty Insurance); fiscal year ends 12-31
- ticker used here: ALL; tickers on file now: ALL, ALL-PH, ALL-PB, ALL-PI, ALL-PJ
- research profile: **INSURER** (SIC 6331 -> INSURER)
- methods: [[Insurers are analysed through underwriting results and reserves, not margins on revenue]]
- not computed on purpose: gross_margin (insurers price risk; the cost of claims is known only later); debt_to_ebitda (claim reserves, not debt, are an insurer's main liability)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $67.69bn | revenue | `Revenues` 0000899051-26-000031 |
| Net income | $10.28bn | net_income | `NetIncomeLoss` 0000899051-26-000031 |
| Operating cash flow | $10.11bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000899051-26-000031 |
| Capital expenditure | $228.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000899051-26-000031 |
| Total assets | $119.76bn | assets | `Assets` 0000899051-26-000031 |
| Equity | $30.61bn | equity | `StockholdersEquity` 0000899051-26-000031 |
| Cash | $678.0m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000899051-26-000031 |
| Free cash flow | $9.88bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000899051-26-000031; `PaymentsToAcquirePropertyPlantAndEquipment` 0000899051-26-000031 |
| Total debt | $7.49bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000899051-26-000031 |
| Dividend payout | 10.1% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000899051-26-000031; `NetIncomeLoss` 0000899051-26-000031 |
| Premiums earned | $61.45bn | premiums_earned | `PremiumsEarnedNet` 0000899051-26-000031 |
| Loss ratio | 91.3% | losses and loss adjustment expenses / premiums earned | `BenefitsLossesAndExpenses` 0000899051-26-000031; `PremiumsEarnedNet` 0000899051-26-000031 |
| Expense ratio (approx.) | 13.7% | (acquisition cost amortisation + other underwriting) / premiums earned | `DeferredPolicyAcquisitionCostAmortizationExpense` 0000899051-26-000031; `PremiumsEarnedNet` 0000899051-26-000031 |
| Combined ratio (approx.) | 105.0% | loss ratio + expense ratio, from the income statement (companies report their own definition in text) | `BenefitsLossesAndExpenses` 0000899051-26-000031; `DeferredPolicyAcquisitionCostAmortizationExpense` 0000899051-26-000031 |
| Net investment income | $3.45bn | investment_income | `NetInvestmentIncome` 0000899051-26-000031 |
| Claim reserves / equity | 1.34x | claim reserves / equity | `LiabilityForClaimsAndClaimsAdjustmentExpense` 0000899051-26-000031; `StockholdersEquity` 0000899051-26-000031 |
| Shares outstanding (cover page) | 259.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000899051-26-000031 |

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Premiums earned | $44.05bn | $47.74bn | $52.52bn | $58.31bn | $61.45bn |
| Losses incurred | $29.32bn | $37.26bn | $41.07bn | $58.34bn | $56.13bn |
| Net income | $1.61bn | -$1.29bn | -$188.0m | $4.67bn | $10.28bn |
| Investment income | $3.29bn | $2.40bn | $2.48bn | $3.09bn | $3.45bn |
| Equity | $24.94bn | $17.49bn | $17.77bn | $21.44bn | $30.61bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Combined ratio (approx.) of 105.0% is above the median of the 4 insurer companies in this set (83.0%).
- An approximate combined ratio of 105.0% means underwriting lost money before investment income.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[Financial data defect registry]]
