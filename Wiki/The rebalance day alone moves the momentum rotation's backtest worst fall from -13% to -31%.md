---
categories:
  - "[[Evergreen]]"
created: 2027-01-01
source: "Research desk test H-110 (1 Jan 2027) on data/history.csv, 1997-06-27 to 2026-12-31, live CORE config (vol cap 22.3%, max 80% per asset, 10% band, 10 bp a side); Newfound Research on rebalance timing luck (https://blog.thinknewfound.com/2018/01/quantifying-timing-luck/, https://blog.thinknewfound.com/2013/08/the-luck-of-the-rebalance-timing/)"
tags:
  - evergreen
---

# The rebalance day alone moves the momentum rotation's backtest worst fall from -13% to -31%

## Idea

The long-term bot picks and trades once a month, on the month-end close. The desk replayed the same rule 21 times on 1 Jan 2027. Each run took its signal a fixed number of trading days after the month-end (0 to 20), with nothing else changed:

- **Sharpe ratio over T-bills:** from 0.647 to 0.878 (median 0.730). The month-end run scored 0.735 and ranked 10th of 21.
- **Yearly return:** from 8.88% to 11.22% (month-end 9.73%).
- **Worst fall:** from -12.8% (18 days after the month-end) to -30.9% (8 days after). The median was -18.0%, and the month-end run's -17.6% sits just on the good side of it.

Spreading the rebalance over the month does reduce the luck. Four sleeves gave a worst fall of -16.3%, and one sleeve a day gave -15.3%. But neither beat the month-end rule in the last 30% of the history, and both did worse in 2008 and 2020, so the tranched rule is dead ([[H-110]], like the two-tranche [[H-017]]).

## Why it matters

The -17.6% "backtest worst fall" used as a limit for the long-term bot is one draw from a wide range, not a property of the rule. On another day of the month the same rule fell -31%. So:

- A live fall a little deeper than -17.6% is not proof that the rule broke. A live fall near -30% is still within what the rule has done.
- A tweak that "improves" a monthly rule by a few hundredths of Sharpe is smaller than the gap between two rebalance days. It must be judged on the same days as the live rule, and preferably across several offsets, before it counts ([[A rule picked from many tests will do worse live]]).
- The late 1 Dec 2026 rebalance (traded on 22 Dec) was a different draw from this same range, not a different strategy ([[H-103]]).

## Related

- [[Buffers that slow CORE's entries or exits have not beaten its plain month-end picks]]
- [[Momentum across asset classes is the long-term bot's edge]]
- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
