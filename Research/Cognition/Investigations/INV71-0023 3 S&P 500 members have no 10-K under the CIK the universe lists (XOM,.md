---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0023"
kind: "identity_gap"
confidence: "HIGH"
tags:
  - type/research
  - domain/methods
---

# INV71-0023 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0029), 2026-12-07T18:26:58+00:00 to 2026-12-07T18:26:58+00:00 UTC. Stop: question answered within budget.

**Question.** 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM, HONA, VYLR): identity change, new spin-off, or a wrong map?

**Conclusion.** 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM, HONA, VYLR): identity change, new spin-off, or a wrong map? |
| why it matters | tier 0 score 22: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['Exxon Mobil Corp (XOM)', 'Scan 2026-12-05 1356 sp500 swing', 'Scan 2026-12-05 1359 sp500 swing', 'Scan 2026-12-05 1400 sp500 long', 'Scan 2026-12-05 1357 sp500 long']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | holding-company reorganisation (new CIK, same business) / spin-off with no annual report yet / a wrong ticker-to-CIK map |
| investigate the strongest | XOM is listed under CIK 2115436, which has no 10-K in the panel; the FB68 archive holds CIK 34088 (EXXON MOBIL CORP): probably a predecessor after a holding-company reorganisation; FB71 does not merge the two / HONA is listed under CIK 2089271, which has no 10-K in the panel; the FB68 archive holds CIK 773840 (HONEYWELL INTERNATIONAL INC): probably a predecessor after a holding-company reorganisation; FB71 does not merge the two / VYLR (Vylor) is listed under CIK 2128626 with no 10-K yet: most likely a new company or spin-off; no history is invented |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | HIGH |
| testable hypotheses | none |
| next research task | Data request to BOT 1: predecessor identity for XOM (CIK 2115436), HONA (CIK 2089271), VYLR (CIK 2128626) (FD-691-style identity records) |
| record | registry + state/fb71/investigations/[[INV71-0023 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Mistakes and lessons

- Lesson: a ticker's CIK can change under a holding-company reorganisation: a member with no filings is a gap to report, not a company to drop silently

## Next questions

- Data request to BOT 1: predecessor identity for XOM (CIK 2115436), HONA (CIK 2089271), VYLR (CIK 2128626) (FD-691-style identity records)

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[Exxon Mobil Corp (XOM)]], [[Scan 2026-12-05 1356 sp500 swing]], [[Scan 2026-12-05 1359 sp500 swing]], [[Scan 2026-12-05 1400 sp500 long]], [[Scan 2026-12-05 1357 sp500 long]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
