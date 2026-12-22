---
type: dashboard
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-08
tags:
  - type/dashboard
  - department/trading
  - trading-bot
  - type/dashboard
---

# Trading Bot — Dashboard

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 8 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

> [!info] 🤖 Bot is ACTIVE — last run 2026-12-08 at 16:09: **NO CHANGE**
> Rebalance due, but holdings are already within the no-trade band.
> Cash paper policy: no rebalances; it holds the T-bill fund and checks prices and risk every weekday. The rotation runs as a shadow portfolio without orders ([[00 - Financial Brain 40.0 Strategy Optimization]]).

**Mode:** `alpaca-paper` · **Region:** `us` · **Paper policy:** cash (T-bill fund), owner's rule since 4 Dec 2026 · **Rotation (CORE):** shadow, no orders · **Data through:** 2026-12-08

## Account

| | |
|---|---|
| Equity (broker) | 91,797 |
| Fund payouts the paper broker never credited | +5,747 (`state/distributions.json`) |
| **Equity counting them** | **97,544** |
| Started with | 100,000 |
| **Return since start** | **-2.5% counting payouts** · broker figure -8.2% |
| Peak (counting payouts) | 99,989 |
| Drawdown | -2.4% counting payouts · broker -8.2% (the halt at -25% uses the broker figure) |

> [!info] Why two figures
> Alpaca's paper accounts do not pay fund dividends: a fund's price drops on its ex-date but the cash never arrives. A real account would get it, so the figure counting payouts is the fair score. Risk limits keep the broker's own, lower figure ([[L-003]]).

## Holdings now

| Asset | Weight | Instrument |
|---|---|---|
| Cash (T-bills) | 100.0% | SGOV (US-listed) |

```mermaid
pie showData title What the bot holds now
    "Cash (T-bills) (SGOV)" : 100.0
```

## Recent runs

| Date | Status | Equity |
|---|---|---|
| [[2026-12-08]] | NO CHANGE | 91,797 |
| [[2026-12-07]] | TRADED | 91,793 |
| [[2026-12-04]] | HOLD | 91,951 |
| [[2026-12-03]] | HOLD | 91,728 |
| [[2026-12-01]] | TRADED | 97,192 |
| [[2026-11-30]] | HOLD | 96,242 |
| [[2026-11-27]] | HOLD | 95,944 |
| [[2026-11-26]] | HOLD | 94,848 |
| [[2026-11-25]] | HOLD | 92,968 |
| [[2026-11-24]] | HOLD | 94,051 |
| [[2026-11-23]] | HOLD | 95,021 |
| [[2026-11-20]] | HOLD | 93,690 |

## Equity
```mermaid
xychart-beta
    title "Paper account value"
    x-axis ["11-12", "11-13", "11-16", "11-17", "11-18", "11-19", "11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01", "12-03", "12-04", "12-07", "12-08"]
    y-axis "Value" 90902 --> 100815
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 91728.1, 91951.0, 91793.2, 91797.4]
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 97475.0, 97697.9, 97540.0, 97544.3]
```
*Lines: first = **Equity** · second = **Counting payouts***

## Notes

- [[06 - One-Month Trial]] — **live paper trial vs the S&P 500**
- [[07 - Trade Log]] — every buy and sell
- [[08 - Last 12 Months Replay]] — every trade it would have made in the past year
- [[09 - Upgrades Tested]] — ideas tested to make it smarter, and why most were rejected
- [[01 - How the Bot Works]] — the rules, in plain words
- [[02 - Risk Limits]] — **edit this to change the bot's settings**
- [[03 - Backtest Report]] — 1997–2026 evidence incl. every crash
- [[04 - How to Run It]] — commands, schedule, going live
- [[05 - Fixes to the Old Engine]] — what was broken and what changed
