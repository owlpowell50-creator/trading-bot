---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0018"
kind: "analogy"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0021), 2026-12-07T18:20:26+00:00 to 2026-12-07T18:20:26+00:00 UTC. Stop: question answered within budget.

**Question.** Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn?

**Conclusion.** Analogy, not a forecast: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast. The idea it generated ([[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]) was tested on every slowdown year (T9 SUPPORTED, 4 of 5 vs a 58% base rate): supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn? |
| why it matters | tier 2 score 21: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['NUSCALE POWER Corp (SMR)', 'Rumble Inc. (RUM)', 'Verizon Communications Inc (VZ)', 'Dow Inc. (DOW)', 'Conocophillips (COP)']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | dated capex guidance (8-K exhibits, earnings calls) |
| generate explanations | supplier revenue moved with spender capex in the same year (registered test T4, correlation 0.78 over 13 years) / when spender capex growth stalled (2023), supplier revenue fell |
| investigate the strongest | similar: supplier inventory days: 125.43 now vs 98.31 in 2021 / different: spender capex growth: 0.67 now vs 0.42 in 2021 / different: capex / operating cash flow: 0.70 now vs 0.52 in 2021 / different: capex / revenue: 0.23 now vs 0.13 in 2021 |
| search for contradictory evidence | 2021 was a broad shortage with double ordering across autos, phones and PCs; 2025 is concentrated in a few buyers / spenders now fund a larger share of operating cash flow with capex, so a stall could come from cash limits, not only demand |
| investment implications | none: research only |
| confidence and uncertainty | LOW |
| testable hypotheses | [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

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

## Counterarguments

- 2021 was a broad shortage with double ordering across autos, phones and PCs; 2025 is concentrated in a few buyers
- spenders now fund a larger share of operating cash flow with capex, so a stall could come from cash limits, not only demand

## Analogy

Data-centre capex 2025 vs the 2021 surge.

| Measure | Now | Then |
|---|---|---|
| spender capex growth | 0.67 | 0.42 |
| capex / operating cash flow | 0.70 | 0.52 |
| capex / revenue | 0.23 | 0.13 |
| supplier revenue growth | 0.34 | 0.21 |
| supplier inventory days | 125.43 | 98.31 |

- Similar: supplier inventory days: 125.43 now vs 98.31 in 2021
- Different: spender capex growth: 0.67 now vs 0.42 in 2021; capex / operating cash flow: 0.70 now vs 0.52 in 2021; capex / revenue: 0.23 now vs 0.13 in 2021; supplier revenue growth: 0.34 now vs 0.21 in 2021
- May transfer: supplier revenue moved with spender capex in the same year (registered test T4, correlation 0.78 over 13 years); when spender capex growth stalled (2023), supplier revenue fell
- Does not transfer: 2021 was a broad shortage with double ordering across autos, phones and PCs; 2025 is concentrated in a few buyers; spenders now fund a larger share of operating cash flow with capex, so a stall could come from cash limits, not only demand
- Testable idea: supplier revenue declines in the first fiscal year in which the five spenders' combined capex growth falls below 0 (one past case: 2023); test on dated capex guidance when it can be sourced
- Caveat: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast

## Sources

- state/fb71/panel.json.gz
- test T4

FB68 notes retrieved: [[NUSCALE POWER Corp (SMR)]], [[Rumble Inc. (RUM)]], [[Verizon Communications Inc (VZ)]], [[Dow Inc. (DOW)]], [[Conocophillips (COP)]]

## Connections

- **capex slowdown → semiconductors** (ANECDOTE): supplier revenue falls in that year or the next (T9). registered test T9 (SUPPORTED): fell after 3 of 4 slowdowns; base rate 58%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]
