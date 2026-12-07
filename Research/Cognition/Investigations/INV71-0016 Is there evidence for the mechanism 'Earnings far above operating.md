---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0016"
kind: "mechanism"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0016 Is there evidence for the mechanism 'Earnings far above operating

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0013), 2026-12-07T18:20:25+00:00 to 2026-12-07T18:20:25+00:00 UTC. Stop: question answered within budget.

**Question.** Is there evidence for the mechanism 'Earnings far above operating cash flow tend to fade the next year', and could it become a testable strategy?

**Conclusion.** supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is there evidence for the mechanism 'Earnings far above operating cash flow tend to fade the next year', and could it become a testable strategy? |
| why it matters | tier 2 score 22: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 1, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Scan 2026-12-05 1357 sp500 long', '12 - Day-Trading Ecosystem', 'Post-Trade Reviews', 'EV-20261204-1868878-results-0b8995', 'EV-20261205-AVT-results-1c4998']; memory: 0 prior hypotheses, 3 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up. / mean reversion of unusually high or low profits |
| investigate the strongest | registered test T3: SUPPORTED / n: 4919 / companies: 390 / low_accrual_median_next_change: 0.027493475289474816 |
| search for contradictory evidence | alternative explanation: mean reversion of unusually high or low profits |
| investment implications | no strategy implication until the open objections or missing data are dealt with |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] |
| next research task | Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8) |
| record | registry + state/fb71/investigations/[[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| GEN net_income for the year ended 2020-04-03 | 3.89bn | `NetIncomeLoss` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN ocf for the year ended 2020-04-03 | -861.0m | `NetCashProvidedByUsedInOperatingActivities` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN net_income for the year ended 2021-04-02 | 554.0m | `NetIncomeLoss` | 2021-04-02 | 0000849399-21-000010 | 2021-05-21 |
| EBAY net_income for the year ended 2021-12-31 | 13.61bn | `NetIncomeLoss` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY ocf for the year ended 2021-12-31 | 2.66bn | `NetCashProvidedByUsedInOperatingActivities` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY net_income for the year ended 2022-12-31 | -1.27bn | `NetIncomeLoss` | 2022-12-31 | 0001065088-23-000006 | 2023-02-23 |

## Counterarguments

- alternative explanation: mean reversion of unusually high or low profits

## Next questions

- Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8)

## Sources

- state/fb71/panel.json.gz
- tools/fb71/ideas.py MECHS + registered test T3

FB68 notes retrieved: [[Scan 2026-12-05 1357 sp500 long]], [[12 - Day-Trading Ecosystem]], [[Post-Trade Reviews]], [[EV-20261204-1868878-results-0b8995]], [[EV-20261205-AVT-results-1c4998]]

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
