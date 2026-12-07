---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0005"
kind: "restatement"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0005 TKO's revenue for the year ended 2024-12-31 was later presented 74%

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0005), 2026-12-07T18:20:22+00:00 to 2026-12-07T18:20:22+00:00 UTC. Stop: question answered within budget.

**Question.** TKO's revenue for the year ended 2024-12-31 was later presented 74% differently from its first filing: restatement, discontinued operations or a definition change?

**Conclusion.** a large INCREASE on re-presentation points to an entity change (common-control merger or change of reporting entity), not organic growth

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | TKO's revenue for the year ended 2024-12-31 was later presented 74% differently from its first filing: restatement, discontinued operations or a definition change? |
| why it matters | tier 0 score 26: {"analytical_value": 2, "evidence_quality": 3, "missing_evidence_importance": 3, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 2, "research_cost": 3, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['A backtest must use the numbers as first filed', "A REIT's earnings are measured as funds from operations, not net income", 'Joby Aviation, Inc. (JOBY)', 'Magnolia Oil & Gas Corp (MGY)', 'Real Estate sector research']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | the 8-K (item 2.01 or 4.02) or the 10-K note that explains the change; FB71 cannot read filing text |
| generate explanations | discontinued operations after a divestiture or spin-off (prior years re-presented without the business sold) / a merger under common control or a change of reporting entity (prior years re-presented with the business acquired) / an error correction (restatement) / a change in revenue definition (gross vs net, excise taxes) |
| investigate the strongest | revenue for 2024-12-31: first filed $2.80bn on 2025-02-26 (0000950170-25-027778); latest presentation $4.88bn filed 2026-02-25 (+74%) |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | LOW |
| testable hypotheses | none |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0005 TKO's revenue for the year ended 2024-12-31 was later presented 74%]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| TKO revenue for the year ended 2024-12-31 | 2.80bn | `Revenues` | 2024-12-31 | 0000950170-25-027778 | 2025-02-26 |

## Mistakes and lessons

- Lesson: growth rates must be computed on one presentation: first-filed for what investors saw, latest for the business as it is now

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[A backtest must use the numbers as first filed]], [[A REIT's earnings are measured as funds from operations, not net income]], [[Joby Aviation, Inc. (JOBY)]], [[Magnolia Oil & Gas Corp (MGY)]], [[Real Estate sector research]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
