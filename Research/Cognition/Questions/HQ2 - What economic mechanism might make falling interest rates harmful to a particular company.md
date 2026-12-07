---
categories:
  - "[[Research]]"
type: question
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "HQ2"
status: "ANSWERED"
tags:
  - type/research
  - domain/methods
---

# HQ2 - What economic mechanism might make falling interest rates harmful to a particular company

**Question.** What economic mechanism might make falling interest rates harmful to a particular company?

Answered from computed evidence: 4 mechanisms, 12 figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.

## Bank net interest income falls with rates

asset-sensitive banks earn less net interest income when rates fall, because loan and securities yields reprice faster than deposit costs.

- JPM net interest income -4.7% in 2020 when rates were cut to zero, -4.1% in 2021
- BAC net interest income -11.3% in 2020 when rates were cut to zero, -1.0% in 2021

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CIK 19617 nii for 2019-12-31 | 57.24bn | `InterestIncomeExpenseNet` | 2019-12-31 | 0000019617-22-000272 | 2022-02-22 |
| CIK 19617 nii for 2020-12-31 | 54.56bn | `InterestIncomeExpenseNet` | 2020-12-31 | 0000019617-23-000231 | 2023-02-21 |
| CIK 19617 nii for 2021-12-31 | 52.31bn | `InterestIncomeExpenseNet` | 2021-12-31 | 0000019617-24-000225 | 2024-02-16 |
| CIK 70858 nii for 2019-12-31 | 48.89bn | `InterestIncomeExpenseNet` | 2019-12-31 | 0000070858-22-000062 | 2022-02-22 |

## Insurer reinvestment yield falls

insurers reinvest premiums and maturing bonds at lower yields, so investment income falls.

- PGR net investment income -17.9% from 2019 to 2021 while reinvestment yields fell
- TRV net investment income +22.9% from 2019 to 2021 while reinvestment yields fell: a counterexample (a larger portfolio or alternative-investment gains outweighed lower yields)
- CB net investment income +0.9% from 2019 to 2021 while reinvestment yields fell: a counterexample (a larger portfolio or alternative-investment gains outweighed lower yields)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CIK 80661 investment_income for 2019-12-31 | 1.02bn | `NetInvestmentIncome` | 2019-12-31 | 0000080661-22-000046 | 2022-02-28 |
| CIK 80661 investment_income for 2021-12-31 | 835.4m | `NetInvestmentIncome` | 2021-12-31 | 0000080661-24-000007 | 2024-02-26 |
| CIK 86312 investment_income for 2019-12-31 | 2.47bn | `NetInvestmentIncome` | 2019-12-31 | 0000086312-22-000013 | 2022-02-17 |
| CIK 86312 investment_income for 2021-12-31 | 3.03bn | `NetInvestmentIncome` | 2021-12-31 | 0000086312-24-000012 | 2024-02-15 |

## Interest earned on cash balances and pensions

companies with large cash balances or customer float earn less interest income; lower discount rates raise pension liabilities.


No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Falling rates signal weaker demand

rate cuts often come with a slowdown or recession, which hurts cyclical revenue more than lower financing costs help.


No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Competing explanations

- insurer reinvestment yield falls: insurers reinvest premiums and maturing bonds at lower yields, so investment income falls
- interest earned on cash balances and pensions: companies with large cash balances or customer float earn less interest income; lower discount rates raise pension liabilities
- falling rates signal weaker demand: rate cuts often come with a slowdown or recession, which hurts cyclical revenue more than lower financing costs help

## Missing evidence

- interest income on cash and pension discount-rate sensitivity are not in the panel

## Follow-up

- register a fundamental test for 'bank net interest income falls with rates' across the panel
- ask BOT 1 for the missing data named above

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Interest-rate changes reach every sector through a different channel]]
