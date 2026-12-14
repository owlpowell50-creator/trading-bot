---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/evidence/foundations_audit.py (python -m tools.evidence audit-foundations), state/loop/foundations.json, tools/evidence/errorbars.py; QuantFinanceToGo, Quantitative Finance From Scratch, chapters 8, 18 and 21"
tags:
  - evergreen
---

# A Sharpe ratio is measured over cash and read with its error bar

## Idea

The Sharpe ratio is excess return over the risk-free rate divided by volatility. Leaving the cash rate out flatters every strategy, most in years when cash pays well. On 14 Dec 2026 the audit against the book found the evidence harness's independent risk review computing its Sharpe-type checks on raw returns while the headline Sharpe was over cash (BIL). Over cash, halloween v1's holdout deflated Sharpe fell from 0.961 to 0.828, and term_spread v1's from 0.997 to 0.057. Both had passed that check before the fix; the corrected review fails them. No verdict changed, because all 18 loop families were already rejected or inconclusive for other reasons.

A single Sharpe number also hides how uncertain it is. Over 18 years (2007-07 to 2025-11) a 20-day block bootstrap gives the long-term bot's rule, core@v1, a Sharpe of 0.63 with a 95% range of 0.22 to 1.00, and SPY 0.54 (0.14 to 0.97). The two ranges overlap almost entirely. Four loop strategies' ranges include zero. Annualising by √252 also assumes the days are independent. Lo's correction changes the figure when they are not: core@v1 reads 0.74 with it.

## Why it matters

Compare strategies by excess Sharpe with its range, never by the point estimate alone. When the ranges overlap, the data cannot rank them, however different the headline numbers look. Kelly sizing is worse still: it divides the mean by the variance, so core@v1's Kelly exposure of 5.6x has a 95% range of 1.9x to 9.2x. That is why Kelly here stays a capped recommendation and never sets a size.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A test period can only be used once]]
- [[Quant Foundations]]
