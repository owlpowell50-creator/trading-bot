---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/titan/data.py and tools/titan/pipeline.py (PROJECT TITAN valuation snapshot, first run 5 Dec 2026); state/titan/valuation.json; commit 0e82f0b"
tags:
  - evergreen
---

# A loss has no price-earnings ratio, so it cannot rank as expensive

## Idea

Ranking companies by earnings yield (earnings divided by price) puts the lowest yields at the "most expensive" end. A company that lost money has a negative earnings yield, so a plain sort puts it at the very bottom and labels it the most expensive company in its sector, even though it has no price-earnings ratio at all. Rank only profitable companies, and list loss-makers separately.

In the first Titan valuation run (S&P 500 at the 4 Dec 2026 close), 30 of the 500 companies had a loss in their latest annual 10-K. International Paper, with an earnings yield of -21%, came out as the most expensive company in Materials. With loss-makers left out, 72 companies passed the "improving fundamentals, elevated valuation" screen instead of 76.

A related trap sits at the other end: a P/E on near-zero earnings explodes. 12 of those 72 had a P/E above 100, for example CoStar at about 1,670 on 2 cents of 2025 earnings per share. A P/E like that measures depressed earnings, not a high price.

## Why it matters

A valuation screen that mislabels loss-makers as expensive sends attention to the wrong companies and hides the real ones further down the list. The same sign problem hits any ratio with a denominator that can turn negative or approach zero: price to earnings, price to free cash flow, EV to EBITDA. Check the sign and size of the denominator before ranking. The test `test_loss_making_companies_are_not_ranked_most_expensive` in `tests/test_titan.py` guards this one.

## Related

- [[A backtest must use the numbers as first filed]]
- [[A ticker is an identity only on a date]]
- [[Licensed market data stays inside the run and only derived figures are committed]]
- [[00 - PROJECT TITAN Command Center]]
