---
type: dashboard
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-31
tags:
  - type/dashboard
  - department/trading
  - trading-bot
  - type/dashboard
---

# Trading Bot — Dashboard

Every account at a glance, and whether this page is current: [[00 - Start Here]]

> [!info] 🤖 Bot is ACTIVE — last run 2026-12-31 at 15:33: **HOLD**
> No rebalance due (signal of 2026-11-30 already acted on).
> Next scheduled rebalance: **2027-01-01** (first trading day of the month). Every other weekday it checks prices and risk, and writes a journal.

**Mode:** `alpaca-paper` · **Region:** `us` · **Strategy:** `PAPER: core@v1 (experimental: not validated)` · **Data through:** 2026-12-31

## Account

| | |
|---|---|
| **Worth now, fund payouts counted** | **97,091** |
| **Return since start** | **-2.9%** |
| Started with | 100,000 |
| The broker's own figure | 91,043, or -9.0% |
| Fund payouts it never credited | +6,048 (`state/distributions.json`) |
| Peak (counting payouts) | 99,989 |
| Drawdown | -2.9% counting payouts · broker -8.9% (the halt at -25% uses the broker figure) |

> [!info] Why two figures
> Alpaca's paper accounts do not pay fund dividends: a fund's price drops on its ex-date but the cash never arrives. A real account would get it, so the figure counting payouts is the fair score. Risk limits keep the broker's own, lower figure ([[L-003]]).

## Holdings now

| Asset | Weight | Instrument |
|---|---|---|
| US real estate | 35.7% | VNQ (US-listed) |
| Cash (T-bills) | 33.9% | SGOV (US-listed) |
| Commodities | 30.3% | PDBC (US-listed) |

```mermaid
pie showData title What the bot holds now
    "US real estate (VNQ)" : 35.7
    "Cash (T-bills) (SGOV)" : 33.9
    "Commodities (PDBC)" : 30.3
```

## Recent runs

| Date | Status | Equity |
|---|---|---|
| [[2026-12-31]] | HOLD | 91,043 |
| [[2026-12-30]] | HOLD | 90,826 |
| [[2026-12-29]] | HOLD | 91,609 |
| [[2026-12-28]] | HOLD | 91,754 |
| [[2026-12-24]] | HOLD | 91,908 |
| [[2026-12-23]] | HOLD | 91,389 |
| [[2026-12-22]] | TRADED | 91,629 |
| [[2026-12-08]] | NO CHANGE | 91,797 |
| [[2026-12-07]] | TRADED | 91,793 |
| [[2026-12-04]] | HOLD | 91,951 |
| [[2026-12-03]] | HOLD | 91,728 |
| [[2026-12-01]] | TRADED | 97,192 |

## Equity
```mermaid
xychart-beta
    title "Paper account value"
    x-axis ["11-12", "11-13", "11-16", "11-17", "11-18", "11-19", "11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01", "12-03", "12-04", "12-07", "12-08", "12-22", "12-23", "12-24", "12-28", "12-29", "12-30", "12-31"]
    y-axis "Value" 89910 --> 100905
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 97475.0, 97697.9, 97540.0, 97544.3, 97677.9, 97437.2, 97956.7, 97802.1, 97657.0, 96874.9, 97091.1]
    line [99989.1, 99470.6, 99230.9, 97159.3, 96244.1, 95888.9, 93690.1, 95020.8, 94050.6, 92968.3, 94848.3, 95944.1, 96242.1, 97191.6, 91728.1, 91951.0, 91793.2, 91797.4, 91629.4, 91388.8, 91908.2, 91753.6, 91608.5, 90826.5, 91042.6]
```
*Lines: first = **Counting payouts** · second = **Broker's figure***

## Notes

- [[06 - One-Month Trial]] — **live paper trial vs the S&P 500**
- [[07 - Trade Log]] — every buy and sell
- [[08 - Last 12 Months Replay]] — every trade it would have made in the past year
- [[09 - Upgrades Tested]] — ideas tested to make it smarter, and why most were rejected
- [[01 - How the Bot Works]] — the rules, in plain words
- [[02 - Risk Limits]] — **edit this to change the bot's settings**
- [[03 - Backtest Report]] — 1997–2026 evidence incl. every crash
- [[04 - How to Run It]] — the bots' day, and your buttons
- [[05 - Fixes to the Old Engine]] — what was broken and what changed
