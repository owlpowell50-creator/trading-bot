---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 86312
ticker: TRV
sic: "6331"
research_profile: INSURER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000086312.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000086312.json
---

# Travelers Companies, Inc. (TRV)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000086312.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TRAVELERS COMPANIES, INC.; CIK 86312; SIC 6331 (Fire, Marine & Casualty Insurance); fiscal year ends 12-31
- ticker used here: TRV; tickers on file now: TRV
- names on file over time: ST PAUL TRAVELERS COMPANIES INC (2004-04-01 to 2007-02-23); ST PAUL COMPANIES INC /MN/ (1994-01-10 to 2004-03-31); ST PAUL FIRE & MARINE INSURANCE CO/MD (1999-02-19 to 1999-02-19). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **INSURER** (SIC 6331 -> INSURER)
- methods: [[Insurers are analysed through underwriting results and reserves, not margins on revenue]]
- not computed on purpose: gross_margin (insurers price risk; the cost of claims is known only later); debt_to_ebitda (claim reserves, not debt, are an insurer's main liability)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-12)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $48.83bn | revenue | `Revenues` 0000086312-26-000065 |
| Net income | $6.29bn | net_income | `NetIncomeLoss` 0000086312-26-000065 |
| Operating cash flow | $10.61bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000086312-26-000065 |
| Total assets | $143.71bn | assets | `Assets` 0000086312-26-000065 |
| Equity | $32.89bn | equity | `StockholdersEquity` 0000086312-26-000065 |
| Cash | $842.0m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000086312-26-000065 |
| Free cash flow | $10.61bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000086312-26-000065 |
| Total debt | $9.27bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000086312-26-000065 |
| Dividend payout | 15.6% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000086312-26-000065; `NetIncomeLoss` 0000086312-26-000065 |
| Premiums earned | $43.91bn | premiums_earned | `PremiumsEarnedNet` 0000086312-26-000065 |
| Loss ratio | 62.0% | losses and loss adjustment expenses / premiums earned | `PolicyholderBenefitsAndClaimsIncurredNet` 0000086312-26-000065; `PremiumsEarnedNet` 0000086312-26-000065 |
| Expense ratio (approx.) | 16.5% | (acquisition cost amortisation + other underwriting) / premiums earned | `DeferredPolicyAcquisitionCostAmortizationExpense` 0000086312-26-000065; `PremiumsEarnedNet` 0000086312-26-000065 |
| Combined ratio (approx.) | 78.5% | loss ratio + expense ratio, from the income statement (companies report their own definition in text) | `PolicyholderBenefitsAndClaimsIncurredNet` 0000086312-26-000065; `DeferredPolicyAcquisitionCostAmortizationExpense` 0000086312-26-000065 |
| Net investment income | $3.96bn | investment_income | `NetInvestmentIncome` 0000086312-26-000065 |
| Claim reserves / equity | 2.00x | claim reserves / equity | `LiabilityForClaimsAndClaimsAdjustmentExpense` 0000086312-26-000065; `StockholdersEquity` 0000086312-26-000065 |
| Shares outstanding (cover page) | 216.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000086312-26-000065 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Premiums earned | $30.86bn | $33.76bn | $37.76bn | $41.94bn | $43.91bn |
| Losses incurred | $20.30bn | $22.85bn | $26.21bn | $27.06bn | $27.22bn |
| Net income | $3.66bn | $2.84bn | $2.99bn | $5.00bn | $6.29bn |
| Investment income | $3.03bn | $2.56bn | $2.92bn | $3.59bn | $3.96bn |
| Equity | $28.89bn | $21.56bn | $24.92bn | $27.86bn | $32.89bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Combined ratio (approx.) of 78.5% is below the median of the 4 insurer companies in this set (83.0%).
- An approximate combined ratio of 78.5% means underwriting made money before investment income.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[Financial data defect registry]]
