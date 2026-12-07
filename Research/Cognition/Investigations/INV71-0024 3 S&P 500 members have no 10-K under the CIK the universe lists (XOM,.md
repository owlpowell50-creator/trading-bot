---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0024"
kind: "identity_gap"
confidence: "HIGH"
tags:
  - type/research
  - domain/methods
---

# INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0031), 2026-12-07T18:27:12+00:00 to 2026-12-07T18:27:13+00:00 UTC. Stop: question answered within budget.

**Question.** 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM, HONA, VYLR): identity change, new spin-off, or a wrong map?

**Conclusion.** 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed

> [!warning] Supersedes [[INV71-0023 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]]: the earlier record stays as it was written.

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM, HONA, VYLR): identity change, new spin-off, or a wrong map? |
| why it matters | tier 0 score 22: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['Exxon Mobil Corp (XOM)', 'Scan 2026-12-05 1356 sp500 swing', 'Scan 2026-12-05 1359 sp500 swing', 'Scan 2026-12-05 1400 sp500 long', 'Scan 2026-12-05 1357 sp500 long']; memory: 0 prior hypotheses, 1 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | holding-company reorganisation (new CIK, same business) / spin-off with no annual report yet / a wrong ticker-to-CIK map |
| investigate the strongest | XOM is listed under CIK 2115436, which has no 10-K in the panel; the FB68 archive holds CIK 34088 (EXXON MOBIL CORP), no longer listed: possibly a predecessor after a holding-company reorganisation; FB71 does not merge the two / HONA is listed under CIK 2089271 with no 10-K yet; CIK 773840 (HONEYWELL INTERNATIONAL INC) is still a member as HON: HONA is most likely a spin-off of it, not its successor; no history is carried over / VYLR (Vylor) is listed under CIK 2128626 with no 10-K yet: most likely a new company or spin-off; no history is invented |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | HIGH |
| testable hypotheses | none |
| next research task | Data request to BOT 1: predecessor identity for XOM (CIK 2115436), HONA (CIK 2089271), VYLR (CIK 2128626) (FD-691-style identity records) |
| record | registry + state/fb71/investigations/[[INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Mistakes and lessons

- Mistake: INV71-0023 called a spin-off's parent its predecessor (it did not check whether the parent is still listed): interpretation corrected
- Lesson: a ticker's CIK can change under a holding-company reorganisation, and a spin-off gets a new CIK while its parent stays listed: check which before reading a gap

## Next questions

- Data request to BOT 1: predecessor identity for XOM (CIK 2115436), HONA (CIK 2089271), VYLR (CIK 2128626) (FD-691-style identity records)

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[Exxon Mobil Corp (XOM)]], [[Scan 2026-12-05 1356 sp500 swing]], [[Scan 2026-12-05 1359 sp500 swing]], [[Scan 2026-12-05 1400 sp500 long]], [[Scan 2026-12-05 1357 sp500 long]]

## Connections

- **ticker and CIK identity → return on assets** (MEASURED): a member with no filings under its CIK is silently missing from every test. XOM is listed under CIK 2115436, which has no 10-K in the panel; the FB68 archive holds CIK 34088 (EXXON MOBIL CORP), no longer listed: possibly a predecessor after a holding-company reorganisation; FB71 does not merge the two; HONA is listed under CIK 2089271 with no 10-K yet; CIK 773840 (HONEYWELL INTERNATIONAL INC) is still a member as HON: HONA is most likely a spin-off of it, not its successor; no history is carried over

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
