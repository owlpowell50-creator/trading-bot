---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0015"
kind: "mechanism"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0015 Is there evidence for the mechanism 'Companies that spend most of

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0015), 2026-12-07T18:20:25+00:00 to 2026-12-07T18:20:25+00:00 UTC. Stop: question answered within budget.

**Question.** Is there evidence for the mechanism 'Companies that spend most of their cash flow on acquisitions earn lower returns afterwards', and could it become a testable strategy?

**Conclusion.** the premise failed its registered test: record the falsification and keep the idea from being re-proposed

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is there evidence for the mechanism 'Companies that spend most of their cash flow on acquisitions earn lower returns afterwards', and could it become a testable strategy? |
| why it matters | tier 2 score 24: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['00 - PROJECT TITAN Command Center', 'A SPAC merger is a reverse recapitalisation: the target becomes the company and its history', 'Energy sector research', 'Scan 2026-12-05 1357 sp500 long', 'Demo 6 - Evidence for a historical thesis, as known on the day (Cummins, 2019-06-28)']; memory: 0 prior hypotheses, 3 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | Acquisition premiums add assets (goodwill) faster than profits, lowering return on assets for years. / acquirers buy growth that offsets the asset increase |
| investigate the strongest | registered test T5: FALSIFIED / n_acquirers: 542 / n_rest: 3848 / acquirers_median_excess_roa_change: 0.0009516536633538677 |
| search for contradictory evidence | the registered falsification rule was met: acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5) / acquirers share below sector only 46%: close to a coin flip / alternative explanation: acquirers buy growth that offsets the asset increase |
| investment implications | no strategy implication until the open objections or missing data are dealt with |
| confidence and uncertainty | LOW |
| testable hypotheses | [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0015 Is there evidence for the mechanism 'Companies that spend most of]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| TTWO acquisitions, fiscal 2023 (300991% of operating cash flow) | 3.31bn | `PaymentsToAcquireBusinessesNetOfCashAcquired` | 2023-03-31 | 0001628280-25-026694 | 2025-05-20 |
| TTWO ocf for the year ended 2023-03-31 | 1.1m | `NetCashProvidedByUsedInOperatingActivities` | 2023-03-31 | 0001628280-23-019851 | 2023-05-26 |
| LITE acquisitions, fiscal 2024 (2838% of operating cash flow) | 700.9m | `PaymentsToAcquireBusinessesNetOfCashAcquired` | 2024-06-29 | 0001628280-24-038024 | 2024-08-21 |
| LITE ocf for the year ended 2024-06-29 | 24.7m | `NetCashProvidedByUsedInOperatingActivities` | 2024-06-29 | 0001628280-24-038024 | 2024-08-21 |
| BALL acquisitions, fiscal 2016 (1742% of operating cash flow) | 3.38bn | `PaymentsToAcquireBusinessesNetOfCashAcquired` | 2016-12-31 | 0001558370-17-001300 | 2017-03-02 |
| BALL ocf for the year ended 2016-12-31 | 194.0m | `NetCashProvidedByUsedInOperatingActivities` | 2016-12-31 | 0001558370-17-001300 | 2017-03-02 |

## Counterarguments

- the registered falsification rule was met: acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5)
- acquirers share below sector only 46%: close to a coin flip
- alternative explanation: acquirers buy growth that offsets the asset increase

## Sources

- state/fb71/panel.json.gz
- tools/fb71/ideas.py MECHS + registered test T5

FB68 notes retrieved: [[00 - PROJECT TITAN Command Center]], [[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]], [[Energy sector research]], [[Scan 2026-12-05 1357 sp500 long]], [[Demo 6 - Evidence for a historical thesis, as known on the day (Cummins, 2019-06-28)]]

## Connections

- **acquisition spending → return on assets** (REJECTED): heavy acquirers earn lower returns later (T5). T5 FALSIFIED: acquirers' median sector-relative change +0.10% vs +0.00% (542 acquirer-years)

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]]
