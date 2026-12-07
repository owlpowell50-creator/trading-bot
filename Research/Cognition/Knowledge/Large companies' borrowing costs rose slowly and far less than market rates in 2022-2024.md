---
categories:
  - "[[Research]]"
type: knowledge
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
evidence_level: "MEASURED"
domain: "credit"
tags:
  - type/concept
  - domain/credit
---

# Large companies' borrowing costs rose slowly and far less than market rates in 2022-2024

> [!info] Evidence level: **MEASURED**. Domain: credit. Measured by FB71 on S&P 500 10-K filings unless stated; today's members only (survivorship).

## Idea

The implied interest rate on S&P 500 non-financial companies' debt (interest expense / average debt) was 3.72% in fiscal 2021, 3.58% in 2022, 4.17% in 2023 and 4.46% in 2024: about 0.75 points over three years while market rates rose several points, because most of the debt is long-term and fixed.

## Evidence

- registered chain C1, link C1-L1 ([[INV71-0038 Causal chain C1 Interest rates - financing costs - corporate]]): 317 companies in fiscal 2024

## Limits

- today's S&P 500 members
- interest expense includes capitalised-interest and swap effects as reported

## Connections

- **interest rates → financing costs** (MEASURED): C1-L1: the 2022-2023 tightening cycle raised market rates; companies pay the new rate only as debt matures or floats (see [[Interest-rate changes reach every sector through a different channel]]). registered chain C1, link C1-L1: SUPPORTED (change_2021_2024_pp 0.7469); P(supported) stated beforehand 0.9
- **financing costs → corporate investment** (MEASURED): C1-L2: a higher cost of capital lowers the value of new projects (corporate finance). registered chain C1, link C1-L2: WEAK (spearman -0.0655; partial_given_revenue_growth -0.0396); P(supported) stated beforehand 0.35

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Interest-rate changes reach every sector through a different channel]]
- [[How interest rates reach a utility]]
- [[Financial Brain 71.0 Cognition hub]]
