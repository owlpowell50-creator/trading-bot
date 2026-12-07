---
categories:
  - "[[Research]]"
type: graph
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
tags:
  - type/research
  - sector/utilities
  - domain/macro
---

# How interest rates reach a utility

A worked path through the reasoning graph: each step is a link with its evidence level. The point is to see which channels are measured, which are only documented, and which the data rejected.

## 10-year Treasury yield → utilities

Monthly sector-fund return sensitivity — **MEASURED**.

- 2000-01..2012-12: beta -0.014 (t -1.4, 156 months)
- 2013-01..2026-11: beta -0.052 (t -4.4, 167 months)
- stable in both windows: False
- Note: a sensitivity of fund returns, not of company fundamentals; it changed between the two windows
- Sources: state/titan/network.json (PROJECT TITAN, sector proxy FSUTX)

## 10-year Treasury yield → real estate (REITs)

Monthly sector-fund return sensitivity — **MEASURED**.

- 2000-01..2012-12: beta -0.022 (t -1.4, 156 months)
- 2013-01..2026-11: beta -0.079 (t -7.8, 167 months)
- stable in both windows: False
- Note: a sensitivity of fund returns, not of company fundamentals; it changed between the two windows
- Sources: state/titan/network.json (PROJECT TITAN, sector proxy VGSIX)

## 10-year Treasury yield → banks

Monthly sector-fund return sensitivity — **MEASURED**.

- 2000-01..2012-12: beta +0.002 (t +0.1, 156 months)
- 2013-01..2026-11: beta +0.069 (t +4.4, 167 months)
- stable in both windows: False
- Note: a sensitivity of fund returns, not of company fundamentals; it changed between the two windows
- Sources: state/titan/network.json (PROJECT TITAN, sector proxy FSRBX)

## 10-year Treasury yield → duration of regulated cash flows

Discounts long-dated, bond-like cash flows — **DOCUMENTED**.

- the utilities beta is negative and larger since 2013 (row above): consistent with bond-like valuation
- Sources: [[A bond portfolio's loss from a rise in yields is about its duration times the change in yield]], [[Interest-rate changes reach every sector through a different channel]]

## interest rates → debt financing cost

Short-term and maturing debt reprices first (t2) — **REJECTED**.

- registered test T2: NOT SUPPORTED; Spearman +0.042 over 300 companies (fiscal 2021-2023)
- utilities only: Spearman +0.053, n 28, median interest growth +42%
- Note: the debt-maturity proxy did not rank who paid more; utility interest cost rose a median 42% anyway (new borrowing for capex)
- Sources: registry T2, [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]]

## utility capital spending → debt financing cost

Capex funded with new debt raises interest cost regardless of repricing — **MEASURED**.

- utilities' median interest-expense growth fiscal 2021-2023: +42% (n 28)
- Sources: registry T2 (utilities subset)

## rate recovery (rate cases) → debt financing cost

Regulators let higher costs into rates, with a lag — **DOCUMENTED**.

- no FB71 figure: rate-case outcomes are not in an allowed structured source
- Sources: [[Utilities sector research]]

## regulated returns (allowed return on rate base) → utility leverage

Stable regulated cash flows carry more debt — **MEASURED**.

- latest fiscal year, debt / EBITDA: utilities median 5.5x (27 companies), industrials median 2.3x (68)
- share above 4x: utilities 81%, industrials 9%
- Sources: [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]], [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]], [[Utilities sector research]]

## utility capital spending → regulated returns (allowed return on rate base)

Capex grows the rate base on which the allowed return is earned — **MEASURED**.

- SO capex +42% in fiscal 2025 (2.1x depreciation)
- DUK capex +14% in fiscal 2025 (1.8x depreciation)
- ETR capex +59% in fiscal 2025 (3.3x depreciation)
- left out: NEE, AEP, D: capex or depreciation missing, or standard-concept capex below half of depreciation (only part of construction spending is in us-gaap XBRL)
- Note: the capex growth is measured; the rate base and allowed ROE are in rate-case filings, NOT IN XBRL
- Sources: state/fb71/panel.json.gz (10-K capex and depreciation), [[Utilities sector research]]

## data-centre power demand → utility capital spending

Data centres need electricity; utilities build for it — **HYPOTHESISED**.

- SO capex +42% in fiscal 2025 (2.1x depreciation)
- DUK capex +14% in fiscal 2025 (1.8x depreciation)
- the link to data centres is not measured: utilities' 10-Ks do not tag capex by customer
- Sources: [[HQ3 - How could an increase in artificial intelligence infrastructure spending create both]]

## utility leverage → credit spreads

High leverage is priced against regulated stability — **DOCUMENTED**.

- FB68 contradiction K6: an industrial threshold flags most utilities by construction
- Sources: [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]], [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]

## credit spreads → funding stress

Spread widening marks system-wide funding stress — **MEASURED**.

- Baa corporate spreads (FRED, PROJECT TITAN labels) were labelled stressed in 3 episodes: 2002-09 to 2002-11; 2008-09 to 2009-07; 2016-02 to 2016-02
- the Chicago Fed financial conditions index peaked at +3.09 on 2008-11-28 in the stored series (positive = tighter than average)
- Sources: state/titan/credit_history.json, state/macro.json (NFCI)

## yield-curve regime → interest rates

Sets the regime in which the other links are measured — **MEASURED**.

- 10-year minus 3-month spread from -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the stored series
- Sources: state/macro.json (FRED T10Y3M), [[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]]

## Reading

Rates reach a utility through its valuation (bond-like, long-dated cash flows: measured as a negative market sensitivity), through its financing (interest cost rises with new borrowing for capex: measured; the debt-maturity channel alone: rejected), and through regulation (rate cases let costs into prices with a lag: documented, not measured). High leverage is normal for the sector because returns are regulated; an industrial threshold misreads it. What FB71 cannot see: allowed returns, rate-case timing and the floating-rate share of debt (NOT IN XBRL).

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Cross-domain reasoning graph]]
- [[Utilities sector research]]
- [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
