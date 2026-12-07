---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0007"
kind: "restatement"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0007 FTV's revenue for the year ended 2024-12-31 was later presented 35%

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0007), 2026-12-07T18:20:23+00:00 to 2026-12-07T18:20:23+00:00 UTC. Stop: question answered within budget.

**Question.** FTV's revenue for the year ended 2024-12-31 was later presented 35% differently from its first filing: restatement, discontinued operations or a definition change?

**Conclusion.** a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | FTV's revenue for the year ended 2024-12-31 was later presented 35% differently from its first filing: restatement, discontinued operations or a definition change? |
| why it matters | tier 0 score 26: {"analytical_value": 2, "evidence_quality": 3, "missing_evidence_importance": 3, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 2, "research_cost": 3, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['A backtest must use the numbers as first filed', "A REIT's earnings are measured as funds from operations, not net income", 'Joby Aviation, Inc. (JOBY)', 'Prologis, Inc. (PLD)', 'EV-20261205-SMCI-restatement-or-auditor-0622d1']; memory: 0 prior hypotheses, 2 prior investigations, 0 recorded failures |
| identify missing evidence | the 8-K (item 2.01 or 4.02) or the 10-K note that explains the change; FB71 cannot read filing text |
| generate explanations | discontinued operations after a divestiture or spin-off (prior years re-presented without the business sold) / a merger under common control or a change of reporting entity (prior years re-presented with the business acquired) / an error correction (restatement) / a change in revenue definition (gross vs net, excise taxes) |
| investigate the strongest | revenue for 2024-12-31: first filed $6.23bn on 2025-02-25 (0001659166-25-000024); latest presentation $4.08bn filed 2026-02-25 (-35%) |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | LOW |
| testable hypotheses | none |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0007 FTV's revenue for the year ended 2024-12-31 was later presented 35%]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| FTV revenue for the year ended 2024-12-31 | 6.23bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2024-12-31 | 0001659166-25-000024 | 2025-02-25 |

## Mistakes and lessons

- Lesson: growth rates must be computed on one presentation: first-filed for what investors saw, latest for the business as it is now

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[A backtest must use the numbers as first filed]], [[A REIT's earnings are measured as funds from operations, not net income]], [[Joby Aviation, Inc. (JOBY)]], [[Prologis, Inc. (PLD)]], [[EV-20261205-SMCI-restatement-or-auditor-0622d1]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
