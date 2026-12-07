---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D07"
kind: "risk reasoning"
tags:
  - type/case-study
  - domain/methods
---

# D07 - Who pays for a rate rise first

> [!info] risk reasoning. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is there evidence for the mechanism 'Short-term and maturing debt decides who pays for a rate rise first', and could it become a testable strategy?

**Why selected.** self-generated (intake scan); tier 2 score 24 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2}

## Steps

- [[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]]: not ready: the evidence the mechanism needs is not in an allowed source; file a data request

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| ADI interest, fiscal 2021 | 184.8m | `InterestExpense` | 2021-10-30 | 0000006281-21-000294 | 2021-12-03 |
| ADI interest, fiscal 2023 | 264.6m | `InterestExpense` | 2023-10-28 | 0000006281-23-000203 | 2023-11-21 |
| ADI short_borrowings for the year ended 2021-10-30 | 516.7m | `DebtCurrent` | 2021-10-30 | 0000006281-22-000250 | 2022-11-22 |
| BIIB interest, fiscal 2021 | 253.6m | `InterestExpense` | 2021-12-31 | 0000875045-22-000007 | 2022-02-03 |
| BIIB interest, fiscal 2023 | 246.9m | `InterestExpense` | 2023-12-31 | 0000875045-24-000009 | 2024-02-14 |
| BIIB short_borrowings for the year ended 2021-12-31 | 999.1m | `DebtCurrent` | 2021-12-31 | 0000875045-22-000007 | 2022-02-03 |
| ADBE interest, fiscal 2021 | 113.0m | `InterestExpense` | 2021-12-03 | 0000796343-22-000032 | 2022-01-21 |
| ADBE interest, fiscal 2023 | 113.0m | `InterestExpense` | 2023-12-01 | 0000796343-24-000006 | 2024-01-17 |

## Explanations considered

- Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock.
- interest growth driven by new borrowing, not repricing

## Findings

- registered test T2: NOT SUPPORTED
- n: 300
- spearman: 0.042378667874314546
- bottom_tercile_median_growth: 0.1635699773529219

## Counterarguments

- spearman +0.04: weak
- bottom tercile max share only 1%: close to a coin flip
- top tercile min share only 9%: close to a coin flip
- alternative explanation: interest growth driven by new borrowing, not repricing
- red team: What relevant information is missing? missing: floating-rate share (NOT in XBRL; 10-K debt footnotes)

**Conclusion.** not ready: the evidence the mechanism needs is not in an allowed source; file a data request

**Uncertainty.** LOW confidence. Assumptions and gaps: floating-rate share (NOT in XBRL; 10-K debt footnotes)

## Next research task

- Data request (BOT 1 or the owner): floating-rate share (NOT in XBRL; 10-K debt footnotes)

## Hypotheses

- [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]]: EVIDENCE INCOMPLETE (DISCOVERED → RESEARCHING → EVIDENCE INCOMPLETE)

## Notes created

- this note; [[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]], [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
