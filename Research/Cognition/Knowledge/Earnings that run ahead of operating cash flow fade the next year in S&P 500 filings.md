---
categories:
  - "[[Research]]"
type: knowledge
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
evidence_level: "MEASURED"
domain: "accounting"
tags:
  - type/concept
  - domain/accounting
---

# Earnings that run ahead of operating cash flow fade the next year in S&P 500 filings

> [!info] Evidence level: **MEASURED**. Domain: accounting. Measured by FB71 on S&P 500 10-K filings unless stated; today's members only (survivorship).

## Idea

Accruals (net income minus operating cash flow, scaled by assets) predicted weaker earnings changes the next year in today's S&P 500 members, and the effect held inside every profitability band.

## Evidence

- T3: top accrual quintile -0.18% vs bottom +2.75% median next-year change in net income / assets, 4919 company-years, 390 companies
- T8: negative in 3 of 3 return-on-assets bands (the red team's mean-reversion objection)
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] is READY FOR FORMAL TESTING; BOT 3 holds the specification

## Limits

- a replication of Sloan (1996), not a discovery
- fundamentals only: whether prices already reflect it is BOT 3's test
- survivorship: today's members

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands
- **one-off items → accruals (earnings above cash)** (MEASURED): gains and impairments move earnings away from cash without an accrual that reverses. X9: 620 of 4919 company-years carry one; the accrual effect without them -0.0247 (with -0.0293)

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Free cash flow can fall while revenue rises]]
- [[A backtest must use the numbers as first filed]]
- [[Financial Brain 71.0 Cognition hub]]
