---
categories:
  - "[[Research]]"
type: causal chain
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
chain: "C2"
spec_hash: "38b8649879499dd7"
tags:
  - type/research
  - domain/industry
---

# Causal chain C2 - from technology to profitability

> [!info] Registered before measuring (spec hash `38b8649879499dd7`, measured 2026-12-07T23:22:43+00:00 UTC). Each link keeps its own evidence level: DOCUMENTED MECHANISM (explained, not measured here), MEASURED RELATIONSHIP (an association with its confounder controlled) or SPECULATIVE. A chain is no stronger than its weakest link.

## Links

| Link | From -> to | Verdict | Level | P(supported) stated before | Measured | Timing and reverse causality | Documented mechanism |
|---|---|---|---|---|---|---|---|
| C2-L1 | technological innovation -> lower production costs | NOT MEASURABLE | DOCUMENTED MECHANISM | None | not measurable here | - | learning curves: unit costs fall with cumulative output |
| C2-L2 | lower production costs -> wider access and demand | NOT MEASURABLE | DOCUMENTED MECHANISM | None | not measurable here | - | price elasticity of demand |
| C2-L3 | industry expansion -> profitability (same period) | WEAK | MEASURED RELATIONSHIP | 0.6 | spearman 0.0012; sub_industries 27 | - | operating leverage: fixed costs spread over more revenue |
| C2-L4 | industry expansion -> profitability (the next period) | SUPPORTED | MEASURED RELATIONSHIP | 0.3 | spearman -0.1126; sub_industries 23 | - | entry and competition: high growth attracts capacity that later compresses margins |

## Measurements as registered

- **C2-L1** NOT MEASURABLE with the allowed sources (unit costs are not in 10-K XBRL). Supported if n/a; contradicted if n/a.
- **C2-L2** NOT MEASURABLE with the allowed sources (prices and volumes are not in 10-K XBRL). Supported if n/a; contradicted if n/a.
- **C2-L3** across GICS sub-industries with at least 4 S&P 500 companies reporting both years: Spearman correlation between revenue growth fiscal 2019 -> 2024 (summed) and the change in aggregate operating margin over the same years. Supported if correlation at least +0.20; contradicted if correlation at or below -0.10.
- **C2-L4** the same sub-industries: revenue growth fiscal 2014 -> 2019 vs the change in aggregate operating margin fiscal 2019 -> 2024. Supported if correlation at or below -0.10 (later compression); contradicted if correlation at least +0.20 (growth begets lasting profitability).

## Counterexamples

- C2-L3: Application Software: revenue +88%, operating margin -0.2 pp; Managed Health Care: revenue +77%, operating margin -1.0 pp; Biotechnology: revenue +62%, operating margin -20.5 pp

## Reading

The first two links (cost curves, price elasticity) cannot be measured from 10-K data and stay documented mechanisms. Across 27 sub-industries, revenue growth in fiscal 2019-2024 did not go with margin gains (Spearman 0.0012); several of the fastest-growing ones lost margin. Growth in 2014-2019 went with slightly lower margins later (Spearman -0.1126 across 23), which meets the registered rule for competition compressing margins but is far too weak and small a sample to rely on. Expansion is not profitability.

Investigation: [[INV71-0039 Causal chain C2 Technology - lower production costs - wider access -]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Cross-domain reasoning graph]]
- [[Interest-rate changes reach every sector through a different channel]]
- [[How interest rates reach a utility]]
