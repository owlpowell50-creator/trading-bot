---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 896159
ticker: CB
sic: "6331"
research_profile: INSURER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000896159.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000896159.json
---

# Chubb Ltd (CB)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000896159.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Chubb Ltd; CIK 896159; SIC 6331 (Fire, Marine & Casualty Insurance); fiscal year ends 12-31
- ticker used here: CB; tickers on file now: CB
- names on file over time: ACE LTD (2009-12-17 to 2016-01-15); ACE Ltd (2009-12-17 to 2016-01-15). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **INSURER** (SIC 6331 -> INSURER)
- methods: [[Insurers are analysed through underwriting results and reserves, not margins on revenue]]
- not computed on purpose: gross_margin (insurers price risk; the cost of claims is known only later); debt_to_ebitda (claim reserves, not debt, are an insurer's main liability)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $59.40bn | revenue | `Revenues` 0000896159-26-000005 |
| Net income | $10.31bn | net_income | `NetIncomeLoss` 0000896159-26-000005 |
| Operating cash flow | $12.82bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000896159-26-000005 |
| Total assets | $272.33bn | assets | `Assets` 0000896159-26-000005 |
| Equity | $73.76bn | equity | `StockholdersEquity` 0000896159-26-000005 |
| Cash | $2.47bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000896159-26-000005 |
| Free cash flow | $12.82bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000896159-26-000005 |
| Total debt | $17.23bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000896159-26-000005; `ShortTermBorrowings` 0000896159-26-000005 |
| Dividend payout | 14.6% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000896159-26-000005; `NetIncomeLoss` 0000896159-26-000005 |
| Premiums earned | $53.01bn | premiums_earned | `PremiumsEarnedNet` 0000896159-26-000005 |
| Loss ratio | 50.4% | losses and loss adjustment expenses / premiums earned | `PolicyholderBenefitsAndClaimsIncurredNet` 0000896159-26-000005; `PremiumsEarnedNet` 0000896159-26-000005 |
| Expense ratio (approx.) | 27.1% | (acquisition cost amortisation + other underwriting) / premiums earned | `DeferredPolicyAcquisitionCostAmortizationExpense` 0000896159-26-000005; `GeneralAndAdministrativeExpense` 0000896159-26-000005 |
| Combined ratio (approx.) | 77.4% | loss ratio + expense ratio, from the income statement (companies report their own definition in text) | `PolicyholderBenefitsAndClaimsIncurredNet` 0000896159-26-000005; `DeferredPolicyAcquisitionCostAmortizationExpense` 0000896159-26-000005 |
| Net investment income | $6.46bn | investment_income | `NetInvestmentIncome` 0000896159-26-000005 |
| Claim reserves / equity | 1.19x | claim reserves / equity | `LiabilityForClaimsAndClaimsAdjustmentExpense` 0000896159-26-000005; `StockholdersEquity` 0000896159-26-000005 |
| Shares outstanding (cover page) | 390.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000896159-26-000005 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Premiums earned | $36.29bn | $40.36bn | $45.71bn | $49.85bn | $53.01bn |
| Losses incurred | $21.03bn | $22.57bn | $24.10bn | $26.02bn | $26.70bn |
| Net income | $8.53bn | $5.25bn | $9.03bn | $9.27bn | $10.31bn |
| Investment income | $3.46bn | $3.74bn | $4.94bn | $5.93bn | $6.46bn |
| Equity | $58.33bn | $50.52bn | $59.51bn | $64.02bn | $73.76bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Combined ratio (approx.) of 77.4% is below the median of the 4 insurer companies in this set (83.0%).
- An approximate combined ratio of 77.4% means underwriting made money before investment income.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[Financial data defect registry]]
