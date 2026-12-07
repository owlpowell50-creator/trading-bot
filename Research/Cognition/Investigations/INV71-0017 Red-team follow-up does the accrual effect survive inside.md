---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0017"
kind: "followup_test"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0017 Red-team follow-up does the accrual effect survive inside

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0023), 2026-12-07T18:20:25+00:00 to 2026-12-07T18:20:26+00:00 UTC. Stop: question answered within budget.

**Question.** Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8)

**Conclusion.** the effect survives the red team's simpler explanation (T8 SUPPORTED); [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] is ready for a formal strategy test by BOT 3

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8) |
| why it matters | tier 1 score 26: {"analytical_value": 3, "evidence_quality": 3, "missing_evidence_importance": 2, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['00 - Financial Brain 69.1 Data Integrity Repair', 'Licensed market data stays inside the run and only derived figures are committed', 'Champion vs Challenger', '00 - Financial Brain 39.0 Self-Improving Trading Intelligence', 'A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately']; memory: 0 prior hypotheses, 1 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | the original effect is real beyond the simpler explanation / the simpler explanation (mean reversion) accounts for it |
| investigate the strongest | registered test T8: SUPPORTED / n: 4919 / bands_negative: 3 |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0017 Red-team follow-up does the accrual effect survive inside]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Sources

- red team (simpler explanation)

FB68 notes retrieved: [[00 - Financial Brain 69.1 Data Integrity Repair]], [[Licensed market data stays inside the run and only derived figures are committed]], [[Champion vs Challenger]], [[00 - Financial Brain 39.0 Self-Improving Trading Intelligence]], [[A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately]]

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
