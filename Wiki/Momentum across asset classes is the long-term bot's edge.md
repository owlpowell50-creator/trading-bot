---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "01 - How the Bot Works.md, state/hypotheses.json H-008, H-047 (research desk 2026-12-08), H-058 (research desk 2026-12-09)"
updated: 2026-12-09
tags:
  - evergreen
---

# Momentum across asset classes is the long-term bot's edge

## Idea

The long-term bot (rule CORE) looks at 7 asset classes once a month: US stocks, other developed-market stocks, 7-10 year Treasuries, 20+ year Treasuries, US real estate, gold and commodities. It scores each by the average of its 3-, 6- and 12-month returns and holds the top 3, but only those beating T-bills. Weights are set by inverse volatility, total volatility is capped (22% with the current, riskier settings), and changes smaller than 10 points are skipped. From 1987 to 2026 this gave about 9.6% a year with a worst month-end fall of -17.6% ([[H-008]]).

**What the T-bill hurdle buys** ([[H-047]], tested 8 Dec 2026 on data from Jan 1987 to 8 Dec 2026): dropping the "must beat T-bills" test and always holding the top 3 changed the rule at 102 of 479 month-ends (21%) and cut average cash from 17% to 4%. Sharpe went up only slightly: 0.69 to 0.71 overall, 0.56 to 0.61 in the last 30%, and 0.65 to 0.68 at double costs. In 2022 the result was worse, -10.8% against -6.9%, and the worst fall was deeper, -18.1% against -17.6%. A block bootstrap gave the hurdle-free version an 88% chance of beating CORE, with a 5th-percentile gap of -0.19 points a year. The hurdle earns little return, but it is what keeps the rule shallower in a year when stocks and bonds fall together.

**Adding a correlated asset does not help** ([[H-058]], tested 9 Dec 2026 on data from Apr 2000 to 11 Nov 2026, the last QQQ price in `data/history.csv`): putting the Nasdaq-100 (QQQ) in the universe as an eighth asset changed the rule at 55% of month-ends (Nasdaq-100 average weight 16%) and raised the yearly return from 9.68% to 10.14%. But Sharpe over T-bills fell from 0.74 to 0.72. It also fell in the first half (0.81 to 0.75), in the last 30% (0.82 to 0.74) and at double costs (0.70 to 0.68). The worst fall deepened from -17.6% to -22.2%. A second US stock index mostly doubles the bet on stocks instead of adding a new source of trend.

## Why it matters

Trend-following across asset classes has worked for decades and stepped aside in 2000-02, 2008 and most of 2022. It trades rarely and cheaply, which matters more than cleverness. The test for any change is whether it beats this simple rule.

## Related

- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[01 - How the Bot Works]]
- [[18 - Long-Term Research]]
