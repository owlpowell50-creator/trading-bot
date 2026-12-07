---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0040"
kind: "challenge"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0051), 2026-12-07T23:25:32+00:00 to 2026-12-07T23:25:32+00:00 UTC. Stop: question answered within budget.

**Question.** Challenge cycle: does 'high accruals precede weaker next-year earnings changes (T3)' (H71-0005) survive 1 registered challenges (mean reversion, time, placebo, confounders)?

**Conclusion.** [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]'s fundamental premise survived 1 of 1 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X9 One-off items: does the accrual effect survive without company-years carrying a large one-off item?: SURVIVES (stated beforehand: P(survive) = 0.75); {"full_difference": -0.0293, "n_full": 4919, "difference_without_one_offs": -0.0247, "n_clean": 4149, "flagged_company_years": 620, "unmeasurable_company_years": 150, "share_of_top_quintile_flagged": 0.1577, "share_of_bottom_quintile_flagged": 0.1485}

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Challenge cycle: does 'high accruals precede weaker next-year earnings changes (T3)' ([[H71-0005 Earnings far above operating cash flow tend to fade the next year]]) survive 1 registered challenges (mean reversion, time, placebo, confounders)? |
| why it matters | tier 0 score 22: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['[[D03 - From cash conversion to a test specification for BOT 3]] - From cash conversion to a test specification for BOT 3', '[[H71-0005 Earnings far above operating cash flow tend to fade the next year]] Earnings far above operating cash flow tend to fade the next year', "[[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]] Is there evidence for the mechanism 'Earnings far above operating", 'Test T8 Follow-up to T3 (red team', '[[INV71-0017 Red-team follow-up does the accrual effect survive inside]] Red-team follow-up does the accrual effect survive inside']; memory: 0 prior hypotheses, 3 prior investigations, 0 recorded failures; lessons consulted: wiki:A recovery after a bad year is mostly mean reversion unless , fb71:falsified:[[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]], fb71:interrupted:Q71-0033, wiki:A hit rate means little without its base rate |
| identify missing evidence | none beyond the stated biases |
| generate explanations | high accruals precede weaker next-year earnings changes (T3) |
| investigate the strongest | X9 One-off items: does the accrual effect survive without company-years carrying a large one-off item?: SURVIVES (stated beforehand: P(survive) = 0.75); {"full_difference": -0.0293, "n_full": 4919, "difference_without_one_offs": -0.0247, "n_clean": 4149, "flagged_company_years": 620, "unmeasurable_company_years": 150, "share_of_top_quintile_flagged": 0.1577, "share_of_bottom_quintile_flagged": 0.1485} |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Sources

- tools/fb71/challenge.py

FB68 notes retrieved: [[D03 - From cash conversion to a test specification for BOT 3]], [[H71-0005 Earnings far above operating cash flow tend to fade the next year]], [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]], [[Test T8 Follow-up to T3 (red team]], [[INV71-0017 Red-team follow-up does the accrual effect survive inside]]

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands
- **one-off items → accruals (earnings above cash)** (MEASURED): gains and impairments move earnings away from cash without an accrual that reverses. X9: 620 of 4919 company-years carry one; the accrual effect without them -0.0247 (with -0.0293)

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
