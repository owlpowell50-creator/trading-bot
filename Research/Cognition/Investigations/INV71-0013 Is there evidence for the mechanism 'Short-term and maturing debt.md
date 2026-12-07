---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0013"
kind: "mechanism"
confidence: "LOW"
tags:
  - type/research
  - domain/methods
---

# INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0012), 2026-12-07T18:20:24+00:00 to 2026-12-07T18:20:25+00:00 UTC. Stop: question answered within budget.

**Question.** Is there evidence for the mechanism 'Short-term and maturing debt decides who pays for a rate rise first', and could it become a testable strategy?

**Conclusion.** not ready: the evidence the mechanism needs is not in an allowed source; file a data request

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is there evidence for the mechanism 'Short-term and maturing debt decides who pays for a rate rise first', and could it become a testable strategy? |
| why it matters | tier 2 score 24: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Utility leverage is judged against the rate base and cash flow, not against industrial companies', 'Interest-rate changes reach every sector through a different channel', 'Demo 8 - Cross-sector effects of the 2022 rate increases', 'EV-20261205-market-restructuring-b06407', 'Financials sector research']; memory: 0 prior hypotheses, 1 prior investigations, 0 recorded failures |
| identify missing evidence | floating-rate share (NOT in XBRL; 10-K debt footnotes) |
| generate explanations | Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock. / interest growth driven by new borrowing, not repricing |
| investigate the strongest | registered test T2: NOT SUPPORTED / n: 300 / spearman: 0.042378667874314546 / bottom_tercile_median_growth: 0.1635699773529219 |
| search for contradictory evidence | spearman +0.04: weak / bottom tercile max share only 1%: close to a coin flip / top tercile min share only 9%: close to a coin flip |
| investment implications | no strategy implication until the open objections or missing data are dealt with |
| confidence and uncertainty | LOW |
| testable hypotheses | [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]] |
| next research task | Data request (BOT 1 or the owner): floating-rate share (NOT in XBRL; 10-K debt footnotes) |
| record | registry + state/fb71/investigations/[[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| ADI interest, fiscal 2021 | 184.8m | `InterestExpense` | 2021-10-30 | 0000006281-21-000294 | 2021-12-03 |
| ADI interest, fiscal 2023 | 264.6m | `InterestExpense` | 2023-10-28 | 0000006281-23-000203 | 2023-11-21 |
| ADI short_borrowings for the year ended 2021-10-30 | 516.7m | `DebtCurrent` | 2021-10-30 | 0000006281-22-000250 | 2022-11-22 |
| BIIB interest, fiscal 2021 | 253.6m | `InterestExpense` | 2021-12-31 | 0000875045-22-000007 | 2022-02-03 |
| BIIB interest, fiscal 2023 | 246.9m | `InterestExpense` | 2023-12-31 | 0000875045-24-000009 | 2024-02-14 |
| BIIB short_borrowings for the year ended 2021-12-31 | 999.1m | `DebtCurrent` | 2021-12-31 | 0000875045-22-000007 | 2022-02-03 |
| ADBE interest, fiscal 2021 | 113.0m | `InterestExpense` | 2021-12-03 | 0000796343-22-000032 | 2022-01-21 |
| ADBE interest, fiscal 2023 | 113.0m | `InterestExpense` | 2023-12-01 | 0000796343-24-000006 | 2024-01-17 |

## Counterarguments

- spearman +0.04: weak
- bottom tercile max share only 1%: close to a coin flip
- top tercile min share only 9%: close to a coin flip
- alternative explanation: interest growth driven by new borrowing, not repricing

## Next questions

- Data request (BOT 1 or the owner): floating-rate share (NOT in XBRL; 10-K debt footnotes)

## Sources

- state/fb71/panel.json.gz
- tools/fb71/ideas.py MECHS + registered test T2

FB68 notes retrieved: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]], [[Interest-rate changes reach every sector through a different channel]], [[Demo 8 - Cross-sector effects of the 2022 rate increases]], [[EV-20261205-market-restructuring-b06407]], [[Financials sector research]]

## Connections

- **interest rates → debt financing cost** (REJECTED): short-term and maturing debt reprices first (T2). registered test T2: NOT SUPPORTED; Spearman +0.042 over 300 companies (fiscal 2021-2023); utilities only: Spearman +0.053, n 28, median interest growth +42%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]]
