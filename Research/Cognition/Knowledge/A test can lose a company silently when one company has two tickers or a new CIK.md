---
categories:
  - "[[Research]]"
type: knowledge
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
evidence_level: "MEASURED"
domain: "model uncertainty"
tags:
  - type/concept
  - domain/methods
---

# A test can lose a company silently when one company has two tickers or a new CIK

> [!info] Evidence level: **MEASURED**. Domain: model uncertainty. Measured by FB71 on S&P 500 10-K filings unless stated; today's members only (survivorship).

## Idea

FB71's first T4 run dropped Alphabet because the panel keyed it as GOOG while the test named GOOGL; ExxonMobil, Honeywell Aerospace and Vylor are listed under CIKs with no 10-K. A test that skips a missing company reports a different sample than it registered.

## Evidence

- [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]]: T4 same-year correlation 0.78 → 0.88, lag 0.27 → 0.13 once Alphabet was included and growth computed over companies reporting in both years
- [[INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]]: three members without filings under their listed CIK

## Limits

- found because a held-out question crashed, not by a routine check; the routine check now stops the test

## Connections

- **ticker and CIK identity → return on assets** (MEASURED): a member with no filings under its CIK is silently missing from every test. XOM is listed under CIK 2115436, which has no 10-K in the panel; the FB68 archive holds CIK 34088 (EXXON MOBIL CORP), no longer listed: possibly a predecessor after a holding-company reorganisation; FB71 does not merge the two; HONA is listed under CIK 2089271 with no 10-K yet; CIK 773840 (HONEYWELL INTERNATIONAL INC) is still a member as HON: HONA is most likely a spin-off of it, not its successor; no history is carried over

Graph: [[Cross-domain reasoning graph]]

## Related

- [[A ticker is an identity only on a date]]
- [[A save step must fail loudly]]
- [[A test that silently drops a named company is a broken test]]
- [[Financial Brain 71.0 Cognition hub]]
