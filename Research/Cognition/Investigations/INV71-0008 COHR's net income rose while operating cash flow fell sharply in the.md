---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0008"
kind: "earnings_quality"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0008 COHR's net income rose while operating cash flow fell sharply in the

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0008), 2026-12-07T18:20:23+00:00 to 2026-12-07T18:20:23+00:00 UTC. Stop: question answered within budget.

**Question.** COHR's net income rose while operating cash flow fell sharply in the year ended 2026-06-30: temporary working capital, one-off gains, or weaker earnings quality?

**Conclusion.** working capital grew faster than revenue: cash is lagging profit; this is the pattern registered test T3 links to weaker next-year earnings

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | COHR's net income rose while operating cash flow fell sharply in the year ended 2026-06-30: temporary working capital, one-off gains, or weaker earnings quality? |
| why it matters | tier 1 score 20: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 2, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Free cash flow can fall while revenue rises', 'PROCTER & GAMBLE Co (PG)', 'Flowserve Corp (FLS)', 'NUSCALE POWER Corp (SMR)', 'Enovix Corp (ENVX)']; memory: 0 prior hypotheses, 0 prior investigations, 1 recorded failures |
| identify missing evidence | the income-statement detail of other income and gains (partly in XBRL, not in the panel) |
| generate explanations | working capital build (receivables or inventory growing faster than revenue) / a non-cash or one-off gain in net income / timing of tax or other payments |
| investigate the strongest | revenue +23% / working capital: receivables: +39%, inventory: +80%, payables: +125% |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | LOW |
| testable hypotheses | none |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0008 COHR's net income rose while operating cash flow fell sharply in the]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| COHR net_income for the year ended 2025-06-30 | 49.4m | `NetIncomeLoss` | 2025-06-30 | 0000820318-25-000014 | 2025-08-15 |
| COHR net_income for the year ended 2026-06-30 | 805.0m | `NetIncomeLoss` | 2026-06-30 | 0000820318-26-000020 | 2026-08-14 |
| COHR ocf for the year ended 2025-06-30 | 633.6m | `NetCashProvidedByUsedInOperatingActivities` | 2025-06-30 | 0000820318-25-000014 | 2025-08-15 |
| COHR ocf for the year ended 2026-06-30 | 79.5m | `NetCashProvidedByUsedInOperatingActivities` | 2026-06-30 | 0000820318-26-000020 | 2026-08-14 |
| COHR revenue for the year ended 2025-06-30 | 5.81bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2025-06-30 | 0000820318-25-000014 | 2025-08-15 |
| COHR revenue for the year ended 2026-06-30 | 7.12bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2026-06-30 | 0000820318-26-000020 | 2026-08-14 |

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[Free cash flow can fall while revenue rises]], [[PROCTER & GAMBLE Co (PG)]], [[Flowserve Corp (FLS)]], [[NUSCALE POWER Corp (SMR)]], [[Enovix Corp (ENVX)]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
