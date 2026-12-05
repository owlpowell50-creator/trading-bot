---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "state/reality/demos.json (demonstration A: FB63-CASE-1 counterfactual order on NuScale Power, daily bars from claude-3's committed case files); state/reality/replay_day_trades.json (5 Dec 2026)"
tags:
  - evergreen
---

# A stop fills at the open when the price gaps through it

## Idea

A stop order becomes a market order when the price reaches it, and when the price jumps past it overnight the first trade is at the open, not at the stop. In the FB63 case (a NO TRADE decision on NuScale Power on 30 Sep 2025), the order the research desk would have placed, 92 shares near 36.00 with a stop at 30.60, was stopped out on 7 Nov 2025 when the stock opened at 29.65: the simulated loss with that gap and costs is -587, while a backtest that fills stops at the stop price says -497: it understates the loss by 90, or 18%. The day trader's real stops show the same effect on a smaller scale: COST's stop at 1109.05 on 4 Dec 2026 filled at 1108.45 (a loss of -470.80 against a planned -400).

The execution simulator in `bot/reality/execution.py` fills a gapped stop at the open, and when one bar reaches both the stop and the target it assumes the stop came first and marks the result ambiguous.

## Why it matters

Stops are how a strategy limits its loss, so assuming they always fill at the stop understates exactly the losses a risk limit is meant to bound. A backtest's worst case must include the gap.

## Related

- [[A kill switch belongs in code, not in a prompt]]
- [[A trade ledger must be checked against the broker's fills]]
- [[00 - PROJECT REALITY Command Center]]
- [[A results-date window does not protect a year-long position]]
