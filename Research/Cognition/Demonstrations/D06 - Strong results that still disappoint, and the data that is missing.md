---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D06"
kind: "expectations"
tags:
  - type/case-study
  - domain/methods
---

# D06 - Strong results that still disappoint, and the data that is missing

> [!info] expectations. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is there evidence for the mechanism 'Strong results can still disappoint when expectations were higher', and could it become a testable strategy?

**Why selected.** self-generated (intake scan); tier 2 score 17 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 1, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 1, "financial_significance": 3, "research_cost": 2, "misleading_risk": 1}

## Steps

- [[INV71-0019 Is there evidence for the mechanism 'Strong results can still]]: This hypothesis is not ready because we lack credible pre-event estimates. Reported growth and price moves are measured (registered test T6), but what investors expected is not in any allowed source; a data request is filed.
- [[INV71-0021 BOT 1's consensus interface (built 2026-12-06T130123Z) does it pass]]: This hypothesis is still not ready because we lack credible pre-event estimates: BOT 1's interface has 1 point-in-time estimate among 24 releases. 3 of 5 beats were followed by a loss against SPY, which illustrates the mechanism and proves nothing. Data request to BOT 1: extend the interface's coverage and keep pre-release previews.

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| FICO net_income for the year ended 2025-09-30 | 651.9m | `NetIncomeLoss` | 2025-09-30 | 0000814547-25-000030 | 2025-11-07 |
| FICO net_income for the year ended 2026-09-30 | 835.0m | `NetIncomeLoss` | 2026-09-30 | 0000814547-26-000042 | 2026-11-06 |
| FICO ocf for the year ended 2025-09-30 | 778.8m | `NetCashProvidedByUsedInOperatingActivities` | 2025-09-30 | 0000814547-25-000030 | 2025-11-07 |
| FICO ocf for the year ended 2026-09-30 | 1.07bn | `NetCashProvidedByUsedInOperatingActivities` | 2026-09-30 | 0000814547-26-000042 | 2026-11-06 |
| INTU net_income for the year ended 2025-07-31 | 3.87bn | `NetIncomeLoss` | 2025-07-31 | 0000896878-25-000035 | 2025-09-03 |
| INTU net_income for the year ended 2026-07-31 | 4.57bn | `NetIncomeLoss` | 2026-07-31 | 0000896878-26-000037 | 2026-09-09 |
| INTU ocf for the year ended 2025-07-31 | 6.21bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-07-31 | 0000896878-25-000035 | 2025-09-03 |
| INTU ocf for the year ended 2026-07-31 | 8.84bn | `NetCashProvidedByUsedInOperatingActivities` | 2026-07-31 | 0000896878-26-000037 | 2026-09-09 |
| BSX net_income for the year ended 2024-12-31 | 1.85bn | `ProfitLoss` | 2024-12-31 | 0000885725-25-000011 | 2025-02-18 |
| BSX net_income for the year ended 2025-12-31 | 2.89bn | `ProfitLoss` | 2025-12-31 | 0000885725-26-000010 | 2026-02-17 |

## Explanations considered

- A stock priced for very high growth falls when growth is merely high; the gap between expected and actual drives the move.
- valuation multiples fell for all growth stocks (rates), not for missed expectations
- the expectations gap: beats that were smaller than the whisper or the guidance investors held
- guidance, not the quarter, moves the price
- noise: five releases cannot separate any explanation

## Findings

- registered test T6: DESCRIPTIVE ONLY
- n: 85
- fell: 22
- share_fell: 0.25882352941176473
- BOT 1's FB57 consensus interface: 24 releases (COST, NVDA, V); 5 carry an estimate that passed BOT 1's cross-checks, 1 of them published before the release
- 3 of 5 beats were followed by a loss against SPY
- COST 2026-05-28: revenue beat +1.0%, return vs SPY -4.2% (surprise measurement only (estimate seen after the release))
- NVDA 2026-05-20: revenue beat +3.0%, return vs SPY -2.0% (decision-time expectations)

## Counterarguments

- share fell only 26%: close to a coin flip
- alternative explanation: valuation multiples fell for all growth stocks (rates), not for missed expectations
- 19 releases rejected as unsupported or stale; with one point-in-time estimate there is no sample
- red team: What relevant information is missing? missing: pre-event consensus estimates: NOT available in any allowed source

**Conclusion.** This hypothesis is still not ready because we lack credible pre-event estimates: BOT 1's interface has 1 point-in-time estimate among 24 releases. 3 of 5 beats were followed by a loss against SPY, which illustrates the mechanism and proves nothing. Data request to BOT 1: extend the interface's coverage and keep pre-release previews.

**Uncertainty.** LOW confidence. Assumptions and gaps: pre-event consensus estimates: NOT available in any allowed source; point-in-time consensus for more than one release; coverage beyond NVDA, COST and V

## Next research task

- Data request (BOT 1 or the owner): pre-event consensus estimates: NOT available in any allowed source
- Data request to BOT 1: extend the FB57 consensus interface beyond NVDA, COST and V, and keep pre-release previews (point-in-time estimates)

## Hypotheses

- [[H71-0007 Strong results can still disappoint when expectations were higher]]: EVIDENCE INCOMPLETE (DISCOVERED → RESEARCHING → EVIDENCE INCOMPLETE → RESEARCHING → EVIDENCE INCOMPLETE)

## Notes created

- this note; [[INV71-0019 Is there evidence for the mechanism 'Strong results can still]], [[INV71-0021 BOT 1's consensus interface (built 2026-12-06T130123Z) does it pass]], [[H71-0007 Strong results can still disappoint when expectations were higher]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
