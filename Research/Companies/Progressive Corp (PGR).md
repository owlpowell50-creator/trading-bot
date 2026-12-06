---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 80661
ticker: PGR
sic: "6331"
research_profile: INSURER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000080661.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000080661.json
---

# Progressive Corp (PGR)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000080661.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: PROGRESSIVE CORP/OH/; CIK 80661; SIC 6331 (Fire, Marine & Casualty Insurance); fiscal year ends 12-31
- ticker used here: PGR; tickers on file now: PGR
- research profile: **INSURER** (SIC 6331 -> INSURER)
- methods: [[Insurers are analysed through underwriting results and reserves, not margins on revenue]]
- not computed on purpose: gross_margin (insurers price risk; the cost of claims is known only later); debt_to_ebitda (claim reserves, not debt, are an insurer's main liability)

## Fiscal year ending 2025-12-31 (10-K filed 2026-03-02)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $87.67bn | revenue | `Revenues` 0000080661-26-000086 |
| Net income | $11.31bn | net_income | `NetIncomeLoss` 0000080661-26-000086 |
| Operating cash flow | $17.55bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000080661-26-000086 |
| Capital expenditure | $348.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000080661-26-000086 |
| Total assets | $123.04bn | assets | `Assets` 0000080661-26-000086 |
| Equity | $30.32bn | equity | `StockholdersEquity` 0000080661-26-000086 |
| Cash | $138.0m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000080661-26-000086 |
| Free cash flow | $17.20bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000080661-26-000086; `PaymentsToAcquirePropertyPlantAndEquipment` 0000080661-26-000086 |
| Total debt | $6.90bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000080661-26-000086 |
| Dividend payout | 25.4% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000080661-26-000086; `NetIncomeLoss` 0000080661-26-000086 |
| Premiums earned | $81.66bn | premiums_earned | `PremiumsEarnedNet` 0000080661-26-000086 |
| Loss ratio | 66.1% | losses and loss adjustment expenses / premiums earned | `PolicyholderBenefitsAndClaimsIncurredNet` 0000080661-26-000086; `PremiumsEarnedNet` 0000080661-26-000086 |
| Expense ratio (approx.) | 21.3% | (acquisition cost amortisation + other underwriting) / premiums earned | `DeferredPolicyAcquisitionCostAmortizationExpense` 0000080661-26-000086; `OtherUnderwritingExpense` 0000080661-26-000086 |
| Combined ratio (approx.) | 87.4% | loss ratio + expense ratio, from the income statement (companies report their own definition in text) | `PolicyholderBenefitsAndClaimsIncurredNet` 0000080661-26-000086; `DeferredPolicyAcquisitionCostAmortizationExpense` 0000080661-26-000086 |
| Net investment income | $3.55bn | investment_income | `NetInvestmentIncome` 0000080661-26-000086 |
| Claim reserves / equity | 1.43x | claim reserves / equity | `LiabilityForClaimsAndClaimsAdjustmentExpense` 0000080661-26-000086; `StockholdersEquity` 0000080661-26-000086 |
| Shares outstanding (cover page) | 585.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000080661-26-000086 |

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Premiums earned | $44.37bn | $49.24bn | $58.66bn | $70.80bn | $81.66bn |
| Losses incurred | $33.63bn | $38.12bn | $45.66bn | $49.06bn | $53.96bn |
| Net income | $3.35bn | $722.0m | $3.90bn | $8.48bn | $11.31bn |
| Investment income | $835.4m | $1.24bn | $1.87bn | $2.80bn | $3.55bn |
| Equity | $18.23bn | $15.89bn | $20.28bn | $25.59bn | $30.32bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Combined ratio (approx.) of 87.4% is above the median of the 4 insurer companies in this set (83.0%).
- An approximate combined ratio of 87.4% means underwriting made money before investment income.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[Financial data defect registry]]
