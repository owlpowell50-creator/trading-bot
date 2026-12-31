---
categories:
  - "[[Evergreen]]"
created: 2026-12-31
source: "Research desk test H-109 (31 Dec 2026) on data/history.csv, 2007-02-01 to 2026-12-31, live CORE config; DBC rows of data/history.csv (adjclose = close on and after the 21 Dec 2026 ex-date); DBC's $0.8643 distribution, ex 21 Dec 2026 (https://econotimes.com/Invesco-DBC-ETF-Sets-0-8643-Annual-Distribution-for-Dec-28-1788389)"
tags:
  - evergreen
---

# Ranking on raw closes instead of total return changes the momentum rotation's picks at one month-end in five

## Idea

The long-term bot ranks its assets on 3/6/12-month total return. If the price feed drops a fund's distributions, the ranking quietly runs on raw closes instead. The desk replayed CORE both ways on the same days (31 Dec 2026, 2007-2026, live settings):

- The picks differed at 44 of 238 month-ends (18%).
- Raw-close ranking leans away from funds that pay a lot out (real estate, bonds, T-bills). Over this window that lifted the Sharpe ratio (0.67 vs 0.62), but it deepened the worst fall from -17.6% to -20.2%, and 2008 returned +15.4% instead of +20.3%. So it is a different strategy, not a free improvement ([[H-109]], dead).
- A single missed payout is smaller: DBC's $0.8643 distribution on 21 Dec 2026 (about 3% of its price) is missing from `data/history.csv`. That makes the commodity score about 3 points too low (6.6% instead of about 9.6%). The 31 Dec 2026 picks did not change: commodities stayed in, well above T-bills (2.3%).

## Why it matters

A missing adjustment does not crash anything. It only moves an asset near the cut-off to the wrong side of it, and that happens often enough (about one month-end in five) to matter. Before a month-end signal, check that the adjusted series of every fund that went ex in the month has moved away from its raw close. Funds with big year-end payouts (PDBC paid $6.77 in December 2026) are the ones most at risk. This is the ranking side of the same payout problem that the paper broker has on the account side ([[A paper account that skips dividends understates a fund strategy]]).

## Related

- [[A paper account that skips dividends understates a fund strategy]]
- [[Momentum across asset classes is the long-term bot's edge]]
- [[Correlation-aware weights do not beat inverse-volatility weights in the momentum rotation]]
- [[A rule picked from many tests will do worse live]]
