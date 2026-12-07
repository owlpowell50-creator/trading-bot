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

# Debt maturity alone did not rank who paid more interest when rates rose in 2022-2023

> [!info] Evidence level: **MEASURED**. Domain: credit. Measured by FB71 on S&P 500 10-K filings unless stated; today's members only (survivorship).

## Idea

The share of debt due within a year did not predict interest-expense growth from fiscal 2021 to 2023; floating-rate debt classified as long-term and new borrowing hide the repricing channel.

## Evidence

- T2 NOT SUPPORTED: Spearman +0.042 (300 companies); top tercile median growth +31% vs bottom +16%
- utilities: Spearman +0.053, median growth +42%
- the floating-rate share is NOT IN XBRL: data request sent to BOT 1

## Limits

- one rate cycle
- swaps are invisible in XBRL

## Connections

- **interest rates → debt financing cost** (REJECTED): short-term and maturing debt reprices first (T2). registered test T2: NOT SUPPORTED; Spearman +0.042 over 300 companies (fiscal 2021-2023); utilities only: Spearman +0.053, n 28, median interest growth +42%
- **utility capital spending → debt financing cost** (MEASURED): capex funded with new debt raises interest cost regardless of repricing. utilities' median interest-expense growth fiscal 2021-2023: +42% (n 28)
- **rate recovery (rate cases) → debt financing cost** (DOCUMENTED): regulators let higher costs into rates, with a lag. no FB71 figure: rate-case outcomes are not in an allowed structured source

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Interest-rate changes reach every sector through a different channel]]
- [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- [[Financial Brain 71.0 Cognition hub]]
