---
categories:
  - "[[Evergreen]]"
created: 2026-12-09
source: "GitHub strategies check 2026-12-09: tools/gh_strategies/PREREG.md and SOURCES.md; je-suis-tm/quant-trading commit 611b73f2c3f5 (Shooting Star backtest.py, Parabolic SAR backtest.py); QuantConnect/Tutorials commit 4a341890296f"
tags:
  - evergreen
---

# Strategy code from public repositories must be read before its backtest is trusted

## Idea

A popular GitHub strategy repository is not a vetted source. On 9 Dec 2026 we read 14 strategies from two popular repositories, je-suis-tm/quant-trading and QuantConnect's strategy library, before running any of them. Reading turned up problems that their published charts never show:

- The Shooting Star script decides on day t using day t+1's high and close (`shift(-1)`). That is look-ahead, so its backtest cannot be traded.
- The Bollinger W-bottom script uses fixed thresholds of 0.0001 in price units. These were built for a currency pair and mean nothing on a $500 ETF.
- Every script trades at the close of the bar that produced the signal. You cannot know that close until the market has closed.
- The scripts set values with chained assignment (`df['x'][i] = ...`). In pandas 3 that silently does nothing, so running them as written gives wrong signals with no error.

Most of the rest were textbook rules that our ledger had already killed: MACD and moving-average crossovers (H-027), RSI-2 (H-029), the overnight drift (H-021) and pre-holiday drift (H-037). Only six were new. All six failed on the years after they were published (H-052 to H-057).

## Why it matters

Next time, check the ledger first, then read the code for `shift(-1)`, same-bar fills, absolute price thresholds and silent pandas no-ops. Rewrite the rule and test the rewrite against the original on fixed synthetic bars. Never run a repository's install script or notebook. A backtest chart in a README is an advert, not evidence.

## Related

- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A rule picked from many tests will do worse live]]
- [[Published calendar effects in SPY are too weak to beat holding it]]
