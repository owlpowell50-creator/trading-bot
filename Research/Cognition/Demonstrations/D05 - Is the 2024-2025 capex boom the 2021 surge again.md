---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D05"
kind: "historical analogy"
tags:
  - type/case-study
  - domain/methods
---

# D05 - Is the 2024-2025 capex boom the 2021 surge again

> [!info] historical analogy. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn?

**Why selected.** proposed by INV71-0014; tier 2 score 21 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2}

## Steps

- [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]]: Analogy, not a forecast: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast. The idea it generated ([[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]) was tested on every slowdown year (T9 SUPPORTED, 4 of 5 vs a 58% base rate): supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| MSFT capex for the year ended 2019-06-30 | 13.93bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2019-06-30 | 0001564590-19-027952 | 2019-08-01 |
| AMZN capex for the year ended 2019-12-31 | 16.86bn | `PaymentsToAcquireProductiveAssets` | 2019-12-31 | 0001018724-20-000004 | 2020-01-31 |
| AMD revenue for the year ended 2019-12-28 | 6.73bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2019-12-28 | 0000002488-20-000008 | 2020-02-04 |
| MSFT capex for the year ended 2020-06-30 | 15.44bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2020-06-30 | 0001564590-20-034944 | 2020-07-30 |
| AMZN capex for the year ended 2020-12-31 | 40.14bn | `PaymentsToAcquireProductiveAssets` | 2020-12-31 | 0001018724-21-000004 | 2021-02-03 |
| AMD revenue for the year ended 2020-12-26 | 9.76bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2020-12-26 | 0001628280-21-001185 | 2021-01-29 |
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| META capital expenditure, fiscal year ended 2025-12-31 | 69.69bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| ORCL capital expenditure, fiscal year ended 2026-05-31 | 55.66bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-05-31 | 0001193125-26-277521 | 2026-06-22 |

## Explanations considered

- supplier revenue moved with spender capex in the same year (registered test T4, correlation 0.78 over 13 years)
- when spender capex growth stalled (2023), supplier revenue fell

## Findings

- similar: supplier inventory days: 125.43 now vs 98.31 in 2021
- different: spender capex growth: 0.67 now vs 0.42 in 2021
- different: capex / operating cash flow: 0.70 now vs 0.52 in 2021
- different: capex / revenue: 0.23 now vs 0.13 in 2021

## Counterarguments

- 2021 was a broad shortage with double ordering across autos, phones and PCs; 2025 is concentrated in a few buyers
- spenders now fund a larger share of operating cash flow with capex, so a stall could come from cash limits, not only demand
- red team: What relevant information is missing? missing: dated capex guidance before the year (8-K exhibits; not in an allowed structured source)
- red team: Could this be a data artifact? sample 5; zero tags, concept switches and restatements could create the pattern

**Conclusion.** Analogy, not a forecast: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast. The idea it generated ([[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]) was tested on every slowdown year (T9 SUPPORTED, 4 of 5 vs a 58% base rate): supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

**Uncertainty.** LOW confidence. Assumptions and gaps: dated capex guidance (8-K exhibits, earnings calls)

## Next research task

- none: the question is closed

## Hypotheses

- [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]: CHALLENGED (DISCOVERED → RESEARCHING → CHALLENGED)

## Notes created

- this note; [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]], [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
