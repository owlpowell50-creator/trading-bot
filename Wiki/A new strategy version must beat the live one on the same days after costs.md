---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "python -m tools.gate compare volmanaged@v2 and industry-lead@v1 (report only, 14 Dec 2026); tools/gate/gate.py; Research Loop/Version History.md"
tags:
  - evergreen
---

# A new strategy version must beat the live one on the same days after costs

## Idea

Passing the evidence bar against SPY does not show that a new version is better than the one already running. The only fair comparison puts both versions on the same out-of-sample days, after the same costs, and asks whether the newcomer is clearly ahead: the 14 Dec 2026 gate run shows why. The research loop's best versions looked respectable alone (vol-managed v2: Sharpe 0.69 over cash from Jan 2021 to Nov 2025), but on those same 1,232 days the long-term bot's own momentum rule (core@v1) earned a Sharpe of 0.83 and +76% against the newcomer's +54%. Industry lead v1 was also behind (0.73). Neither would have replaced the live rule, even with every other check waved through.

When nothing is live, the bar is still the bot's fallback: the cash / no-trade policy. A candidate must beat T-bills on the same days and survive its drawdown limit, not just look good on its own chart.

## Why it matters

Swapping a working rule for a merely different one adds risk and costs and gains nothing. A version gate with a frozen spec for every version, a shadow run on new days and the owner's approval keeps the bots on the better rule and makes every change reversible in one step.

## Related

- [[A test period can only be used once]]
- [[A rule picked from many tests will do worse live]]
- [[A patch that fixes a backtest's losers is one more trial, not a cure]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
