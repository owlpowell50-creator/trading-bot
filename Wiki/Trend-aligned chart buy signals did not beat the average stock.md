---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "state/technical/backtest.json (replay TA-HISTORY-PROTOCOL-1, GitHub run 47531386361, 5 Dec 2026)"
tags:
  - evergreen
---

# Trend-aligned chart buy signals did not beat the average stock

## Idea

The Technical Market Analyst's buy rule (ta-signal@1: weekly and daily trends both bullish, a breakout above a resistance zone or a pullback that held support, momentum not bearish, at least 2:1 reward-to-risk after costs) was replayed every week from 2016 to November 2026 on today's S&P 500 members, with the test written down before the replay ran. It produced 2,329 buy candidates and 1,547 trades with a result: -0.0035 R per trade after 20 bp of costs (95% interval -0.15 to +0.13), target 1 reached before the stop in only 24% of trades although the plan promised 2.8 R per win, and -0.38% against the same-date average member over 20 sessions. Requiring the weekly trend to agree did not help (daily-only candidates with a non-bullish weekly trend did no worse), and the sell rule (both trends bearish) picked stocks that then beat the average by +0.5% over 20 sessions. None of the six pre-registered tests passed after the Holm correction.

## Why it matters

Textbook chart conditions describe a chart; on large US stocks they did not select better trades, even before survivorship bias (which flatters any long rule here) is accounted for. A technical report is context for a decision, never a reason to buy on its own, and a new technical rule should be assumed to have no edge until a fresh, pre-registered replay says otherwise.

## Related

- [[A rule picked from many tests will do worse live]]
- [[Most simple day-trading rules lose after costs]]
- [[Every trading idea is logged before it is tested]]
- [[Backtest of the technical signal rules v1]]
- [[00 - Technical Analysis Command Center]]
- [[The CIO's growth-and-trend approach trailed SPY from 2017 to 2025]]
