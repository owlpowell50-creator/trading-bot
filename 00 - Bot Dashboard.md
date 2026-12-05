---
type: dashboard
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-04
tags:
  - type/dashboard
  - department/trading
  - trading-bot
  - type/dashboard
---

# Trading Bot — Dashboard

> [!info] 🤖 Bot is ACTIVE — last run 2026-12-04 at 16:05: **HOLD**
> No rebalance due (signal of 2026-11-30 already acted on).
> Next run (the first weekday run after the owner's 4 Dec decision, **7 Dec 2026**): moves everything into the T-bill fund (SGOV) under the cash paper policy. After that it holds T-bills; the rotation keeps running as a shadow portfolio without orders ([[00 - Financial Brain 40.0 Strategy Optimization]]).

**Mode:** `alpaca-paper` · **Region:** `us` · **Paper policy:** cash (T-bill fund), owner's rule since 4 Dec 2026 · **Rotation (CORE):** shadow, no orders · **Data through:** 2026-12-04

## Account

| | |
|---|---|
| Equity (broker) | 91,951 |
| Fund payouts the paper broker never credited | +5,747 (`state/distributions.json`) |
| **Equity counting them** | **97,698** |
| Started with | 100,000 |
| **Return since start** | **-2.3% counting payouts** · broker figure -8.0% |
| Peak (counting payouts) | 99,989 |
| Drawdown | -2.3% counting payouts · broker -8.0% (the halt at -25% uses the broker figure) |

> [!info] Why two figures
> Alpaca's paper accounts do not pay fund dividends: a fund's price drops on its ex-date but the cash never arrives. A real account would get it, so the figure counting payouts is the fair score. Risk limits keep the broker's own, lower figure ([[L-003]]).

## Holdings now

| Asset | Weight | Instrument |
|---|---|---|
| Cash (T-bills) | 43.2% | SGOV (US-listed) |
| US real estate | 38.4% | VNQ (US-listed) |
| Commodities | 18.4% | PDBC (US-listed) |

```mermaid
pie showData title What the bot holds now
    "Cash (T-bills) (SGOV)" : 43.2
    "US real estate (VNQ)" : 38.4
    "Commodities (PDBC)" : 18.4
```

## Recent runs

| Date | Status | Equity |
|---|---|---|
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
| [[2026-11-19]] | HOLD | 95,889 |
| [[2026-11-18]] | HOLD | 96,244 |

## Equity
```mermaid
xychart-beta
    title "Paper account value"
    x-axis ["11-12", "11-13", "11-16", "11-17", "11-18", "11-19", "11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01", "12-03", "12-04"]
    y-axis "Value" 90902 --> 100815
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 91728.1, 91951.0]
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 97475.0, 97697.9]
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
