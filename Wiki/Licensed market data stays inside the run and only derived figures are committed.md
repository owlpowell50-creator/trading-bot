---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/titan/data.py (commits 2edd43e and 2e8e149, 5 Dec 2026); FRED series page for BAA10Y (licence notice): https://fred.stlouisfed.org/series/BAA10Y; Company/_coordination finding F-021"
tags:
  - evergreen
---

# Licensed market data stays inside the run and only derived figures are committed

## Idea

The repo is public, so anything committed is redistributed. Market data from Alpaca, and some series on FRED such as Moody's corporate bond yields, come with terms that forbid copying, redistributing or storing them for later use. Use the raw series inside the GitHub run, in memory or in a file the save step never commits. Commit only what is derived from it: returns, volatility, beta, drawdown, labels such as "calm" or "stressed", and at most one cited figure with its source and date.

On 5 Dec 2026 the first Titan data run broke this twice. It saved each S&P 500 stock's 4 Dec 2026 close, and it saved 492 monthly values of Moody's Baa and Aaa spreads since 1986. Both were fixed the same day: closes now stay in memory for the valuation step, and the Moody's series goes to `data/titan_credit_history.json`, which is never committed. The regime analyst uses the full series inside the run and the committed monthly labels elsewhere. What was already pushed stays in git history, because the repo is never force-pushed.

## Why it matters

A licence breach does not show up in any test of the numbers: the figures are right, only their place is wrong. So check where a new data file goes before it goes there, and read the source's licence notice when adding a series. Two tests in `tests/test_titan.py` now fail if either file holds raw values again. The same question is still open for the high-yield spread history in `state/macro.json` (finding F-021).

## Related

- [[A save step must fail loudly]]
- [[Recession lights are context, not trading rules]]
- [[A loss has no price-earnings ratio, so it cannot rank as expensive]]
- [[00 - PROJECT TITAN Command Center]]
