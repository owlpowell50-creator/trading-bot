---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0010"
kind: "earnings_quality"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0010 SOLV's net income rose while operating cash flow fell sharply in the

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0010), 2026-12-07T18:20:23+00:00 to 2026-12-07T18:20:24+00:00 UTC. Stop: question answered within budget.

**Question.** SOLV's net income rose while operating cash flow fell sharply in the year ended 2025-12-31: temporary working capital, one-off gains, or weaker earnings quality?

**Conclusion.** working capital does not explain the gap; look for a non-cash gain or one-off item in the income statement

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | SOLV's net income rose while operating cash flow fell sharply in the year ended 2025-12-31: temporary working capital, one-off gains, or weaker earnings quality? |
| why it matters | tier 1 score 20: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 2, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['NUSCALE POWER Corp (SMR)', 'Free cash flow can fall while revenue rises', 'Flowserve Corp (FLS)', 'Enovix Corp (ENVX)', 'Vivmark Residential (EQR)']; memory: 0 prior hypotheses, 2 prior investigations, 1 recorded failures |
| identify missing evidence | the income-statement detail of other income and gains (partly in XBRL, not in the panel) |
| generate explanations | working capital build (receivables or inventory growing faster than revenue) / a non-cash or one-off gain in net income / timing of tax or other payments |
| investigate the strongest | revenue +1% / working capital: receivables: -1%, inventory: +10%, payables: +11% |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | LOW |
| testable hypotheses | none |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0010 SOLV's net income rose while operating cash flow fell sharply in the]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| SOLV net_income for the year ended 2024-12-31 | 479.0m | `NetIncomeLoss` | 2024-12-31 | 0001964738-25-000019 | 2025-02-28 |
| SOLV net_income for the year ended 2025-12-31 | 1.56bn | `NetIncomeLoss` | 2025-12-31 | 0001964738-26-000007 | 2026-02-27 |
| SOLV ocf for the year ended 2024-12-31 | 1.19bn | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0001964738-25-000019 | 2025-02-28 |
| SOLV ocf for the year ended 2025-12-31 | 369.0m | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001964738-26-000007 | 2026-02-27 |
| SOLV revenue for the year ended 2024-12-31 | 8.25bn | `Revenues` | 2024-12-31 | 0001964738-25-000019 | 2025-02-28 |
| SOLV revenue for the year ended 2025-12-31 | 8.32bn | `Revenues` | 2025-12-31 | 0001964738-26-000007 | 2026-02-27 |

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[NUSCALE POWER Corp (SMR)]], [[Free cash flow can fall while revenue rises]], [[Flowserve Corp (FLS)]], [[Enovix Corp (ENVX)]], [[Vivmark Residential (EQR)]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
