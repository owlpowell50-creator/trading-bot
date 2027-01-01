---
type: trial
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-31
tags:
  - type/trial
  - department/trading
  - trading-bot
  - paper-trial
---

# 06 - One-Month Paper Trial

<!-- old-page warning, written by tools/front_page.py -->
> [!note] Finished. This page is a record and no longer changes.
> Today's numbers are in [[00 - Start Here]].

**2026-11-12 → 2026-12-12** · account `alpaca-paper` starting at 100,000 · settings: worst month 15% (vol cap 22.3%), max 80% per ETF, region `us`

> [!success] Finished: bot -2.9% counting fund payouts vs S&P 500 -4.5%: ahead by 1.6 points
> Broker figure -9.0% (behind by 4.5 points) leaves out 6,048 of fund payouts Alpaca's paper account never credits; a real account would have them, so the first figure is the fair comparison (the S&P 500 line is a price index, without dividends). Equity 91,043 (broker) · prices through 2026-12-31

## Daily log

| Run | Prices through | Equity (broker) | Bot (broker) | Bot counting payouts | S&P 500 | Difference |
|---|---|---|---|---|---|---|
| [[2026-11-12]] | 2026-11-12 | 99,989 | -0.0% | -0.0% | +0.0% | -0.0% |
| [[2026-11-13]] | 2026-11-13 | 99,471 | -0.5% | -0.5% | -1.3% | +0.7% |
| [[2026-11-16]] | 2026-11-13 | 99,231 | -0.8% | -0.8% | -0.8% | +0.1% |
| [[2026-11-17]] | 2026-11-17 | 97,159 | -2.8% | -2.8% | -4.0% | +1.2% |
| [[2026-11-18]] | 2026-11-18 | 96,244 | -3.8% | -3.8% | -3.9% | +0.2% |
| [[2026-11-19]] | 2026-11-19 | 95,889 | -4.1% | -4.1% | -4.2% | +0.1% |
| [[2026-11-20]] | 2026-11-20 | 93,690 | -6.3% | -6.3% | -7.1% | +0.7% |
| [[2026-11-23]] | 2026-11-23 | 95,021 | -5.0% | -5.0% | -4.8% | -0.1% |
| [[2026-11-24]] | 2026-11-24 | 94,051 | -5.9% | -5.9% | -6.2% | +0.3% |
| [[2026-11-25]] | 2026-11-25 | 92,968 | -7.0% | -7.0% | -8.2% | +1.2% |
| [[2026-11-26]] | 2026-11-25 | 94,848 | -5.2% | -5.2% | -5.8% | +0.6% |
| [[2026-11-27]] | 2026-11-27 | 95,944 | -4.1% | -4.1% | -4.6% | +0.6% |
| [[2026-11-30]] | 2026-11-30 | 96,242 | -3.8% | -3.8% | -3.8% | +0.1% |
| [[2026-12-01]] | 2026-12-01 | 97,192 | -2.8% | -2.8% | -2.9% | +0.1% |
| [[2026-12-03]] | 2026-12-03 | 91,728 | -8.3% | -2.5% | -2.8% | +0.2% |
| [[2026-12-04]] | 2026-12-04 | 91,951 | -8.0% | -2.3% | -4.0% | +1.7% |
| [[2026-12-07]] | 2026-12-07 | 91,793 | -8.2% | -2.5% | -5.5% | +3.0% |
| [[2026-12-08]] | 2026-12-08 | 91,797 | -8.2% | -2.5% | -5.3% | +2.9% |
| [[2026-12-22]] | 2026-12-22 | 91,629 | -8.4% | -2.3% | -4.0% | +1.6% |
| [[2026-12-23]] | 2026-12-23 | 91,389 | -8.6% | -2.6% | -3.8% | +1.2% |
| [[2026-12-24]] | 2026-12-24 | 91,908 | -8.1% | -2.0% | -2.4% | +0.4% |
| [[2026-12-28]] | 2026-12-28 | 91,754 | -8.2% | -2.2% | -2.8% | +0.6% |
| [[2026-12-29]] | 2026-12-29 | 91,609 | -8.4% | -2.3% | -2.7% | +0.4% |
| [[2026-12-30]] | 2026-12-30 | 90,826 | -9.2% | -3.1% | -3.2% | +0.0% |
| [[2026-12-31]] | 2026-12-31 | 91,043 | -9.0% | -2.9% | -4.5% | +1.6% |

```mermaid
xychart-beta
    title "Return since start (%)"
    x-axis ["11-12", "11-13", "11-16", "11-17", "11-18", "11-19", "11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01", "12-03", "12-04", "12-07", "12-08", "12-22", "12-23", "12-24", "12-28", "12-29", "12-30", "12-31"]
    y-axis "%" -10 --> 1
    line [-0.0, -0.5, -0.8, -2.8, -3.8, -4.1, -6.3, -5.0, -5.9, -7.0, -5.2, -4.1, -3.8, -2.8, -2.5, -2.3, -2.5, -2.5, -2.3, -2.6, -2.0, -2.2, -2.3, -3.1, -2.9]
    line [0.0, -1.3, -0.8, -4.0, -3.9, -4.2, -7.1, -4.8, -6.2, -8.2, -5.8, -4.6, -3.8, -2.9, -2.8, -4.0, -5.5, -5.3, -4.0, -3.8, -2.4, -2.8, -2.7, -3.2, -4.5]
    line [-0.0, -0.5, -0.8, -2.8, -3.8, -4.1, -6.3, -5.0, -5.9, -7.0, -5.2, -4.1, -3.8, -2.8, -8.3, -8.0, -8.2, -8.2, -8.4, -8.6, -8.1, -8.2, -8.4, -9.2, -9.0]
```
*Lines: first = **Bot counting payouts** · second = **S&P 500** · third = **Bot (broker)***

## How to read this

- One month is **noise**, not evidence. In the 30-year backtest the bot trailed the S&P 500 in about half of all months and still finished with similar returns and a third of the crash damage.
- The bot rebalances once a month, on the first trading day after the month-end. Expect one rebalance inside this trial.
- What to check: that it ran every weekday, followed its rules, and that the journal explains every trade. That is what this month can prove.

Related: [[00 - Bot Dashboard]] · [[03 - Backtest Report]] · [[02 - Risk Limits]]
