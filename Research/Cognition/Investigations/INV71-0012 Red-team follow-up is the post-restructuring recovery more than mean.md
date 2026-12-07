---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0012"
kind: "followup_test"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0019), 2026-12-07T18:20:24+00:00 to 2026-12-07T18:20:24+00:00 UTC. Stop: question answered within budget.

**Question.** Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7)

**Conclusion.** the red team was right: Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge? -> FALSIFIED; [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] is falsified and stays in memory so it is not re-proposed

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7) |
| why it matters | tier 1 score 26: {"analytical_value": 3, "evidence_quality": 3, "missing_evidence_importance": 2, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['Post Holdings, Inc. (POST)', 'Mean reversion traders', 'BOT-01794', 'BOT-01652', 'Champion vs Challenger']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | the original effect is real beyond the simpler explanation / the simpler explanation (mean reversion) accounts for it |
| investigate the strongest | registered test T7: FALSIFIED / pairs: 78 / treated: 81 / median_difference: -0.01050504578651723 |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| HAL operating_income for the year ended 2019-12-31 | -448.0m | `OperatingIncomeLoss` | 2019-12-31 | 0000045012-20-000031 | 2020-02-11 |
| HAL restructuring for the year ended 2019-12-31 | 2.51bn | `RestructuringCharges` | 2019-12-31 | 0000045012-20-000031 | 2020-02-11 |
| EXE operating_income for the year ended 2019-12-31 | -31.0m | `OperatingIncomeLoss` | 2019-12-31 | 0000895126-20-000061 | 2020-02-27 |
| EXE restructuring for the year ended 2019-12-31 | 12.0m | `RestructuringCharges` | 2019-12-31 | 0000895126-20-000061 | 2020-02-27 |
| TTWO operating_income for the year ended 2024-03-31 | -3.59bn | `OperatingIncomeLoss` | 2024-03-31 | 0001628280-24-024623 | 2024-05-22 |
| TTWO restructuring for the year ended 2024-03-31 | 104.6m | `RestructuringCharges` | 2024-03-31 | 0001628280-24-024623 | 2024-05-22 |
| ECHO operating_income for the year ended 2024-12-31 | -304.1m | `OperatingIncomeLoss` | 2024-12-31 | 0001558370-25-001663 | 2025-02-27 |

## Mistakes and lessons

- Lesson: a recovery after a bad year is mostly mean reversion unless a matched control says otherwise

## Sources

- red team (simpler explanation)
- state/fb71/panel.json.gz

FB68 notes retrieved: [[Post Holdings, Inc. (POST)]], [[Mean reversion traders]], [[BOT-01794]], [[BOT-01652]], [[Champion vs Challenger]]

## Connections

- **mean reversion → margin recovery** (MEASURED): a matched control with an equally low margin recovers as much (T7). T7: treated minus matched control -1.05% over 78 pairs; treated better in 47%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0001 Margins recover after a restructuring year by more than the charge itself]]
