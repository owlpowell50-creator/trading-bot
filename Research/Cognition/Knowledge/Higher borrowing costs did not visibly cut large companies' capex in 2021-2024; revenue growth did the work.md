---
categories:
  - "[[Research]]"
type: knowledge
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
evidence_level: "MEASURED"
domain: "capital allocation"
tags:
  - type/concept
  - domain/corporate-finance
---

# Higher borrowing costs did not visibly cut large companies' capex in 2021-2024; revenue growth did the work

> [!info] Evidence level: **MEASURED**. Domain: capital allocation. Measured by FB71 on S&P 500 10-K filings unless stated; today's members only (survivorship).

## Idea

Across 265 S&P 500 non-financial companies, the rise in each one's borrowing cost from fiscal 2021 to 2023 was unrelated to its capex growth to 2024 (Spearman -0.0655; -0.0396 after revenue growth), while capex tracked revenue growth (Spearman 0.4423). The textbook rates -> investment link did not show for large companies in this cycle.

## Evidence

- registered chain C1, link C1-L2 ([[INV71-0038 Causal chain C1 Interest rates - financing costs - corporate]])

## Limits

- one rate cycle
- large companies with mostly fixed-rate debt; small and private companies may behave differently
- cross-sectional: it cannot see an economy-wide effect

## Connections

- **financing costs → corporate investment** (MEASURED): C1-L2: a higher cost of capital lowers the value of new projects (corporate finance). registered chain C1, link C1-L2: WEAK (spearman -0.0655; partial_given_revenue_growth -0.0396); P(supported) stated beforehand 0.35
- **corporate investment → supplier revenue** (MEASURED): C1-L3: one company's capex is a capital-goods maker's revenue (T4 for cloud spenders and chip makers). registered chain C1, link C1-L3: SUPPORTED (same_year_corr 0.6398; partial_given_other_revenue_growth 0.2717; B_leads_A_corr 0.1318; reverse_causality_flag False); P(supported) stated beforehand 0.6

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Interest-rate changes reach every sector through a different channel]]
- [[Free cash flow can fall while revenue rises]]
- [[Financial Brain 71.0 Cognition hub]]
