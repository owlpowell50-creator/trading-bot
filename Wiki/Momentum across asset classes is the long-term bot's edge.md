---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "01 - How the Bot Works.md, state/hypotheses.json H-008"
tags:
  - evergreen
---

# Momentum across asset classes is the long-term bot's edge

## Idea

The long-term bot (rule CORE) looks at 7 asset classes once a month: US stocks, other developed-market stocks, 7-10 year Treasuries, 20+ year Treasuries, US real estate, gold and commodities. It scores each by the average of its 3-, 6- and 12-month returns and holds the top 3, but only those beating T-bills. Weights are set by inverse volatility, total volatility is capped (22% with the current, riskier settings), and changes smaller than 10 points are skipped. From 1987 to 2026 this gave about 9.6% a year with a worst month-end fall of -17.6% ([[H-008]]).

## Why it matters

Trend-following across asset classes has worked for decades and stepped aside in 2000-02, 2008 and most of 2022. It trades rarely and cheaply, which matters more than cleverness. The test for any change is whether it beats this simple rule.

## Related

- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[01 - How the Bot Works]]
- [[18 - Long-Term Research]]
