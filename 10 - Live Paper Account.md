---
type: live-account
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-31
tags:
  - type/live-account
  - department/trading
  - trading-bot
  - live-account
  - alpaca
---

# 10 - Live Paper Account

> [!success] Real data from Alpaca (ALPACA-PAPER) — pulled 2026-12-31 15:33 UTC
> Every number on this page comes from the broker's API: the trades really happened in Alpaca's paper-trading account, at real market prices. Paper means the $100,000 is practice money, not your savings.

## Account

| | |
|---|---|
| Account | •••PJMU · ACTIVE · USD |
| Started with | $100,000.00 on 2026-11-12 |
| **Worth now, fund payouts counted** | **$97,090.65** |
| **Since start, fund payouts counted** | **-2,909.35 (-2.91%)** |
| Fund payouts the paper broker never credited | +6,048.46 (`state/distributions.json`) |
| The figure at the broker | $91,042.19 |
| Since start, by that figure | -8,957.81 (-8.96%) |
| Change today | +520.45 (+0.57%) |
| Invested | $89,622.32 |
| Cash | $1,419.87 |
| Unrealised P&L (open positions) | -638.97 |
| Realised P&L (closed lots) | -8,314.92 |

> [!info] Alpaca's paper accounts do not pay dividends: a fund's price drops on its ex-date but no cash arrives. A real account would get it, so the first figure is the fairer score. The kill switch and every risk limit still use the broker's own equity.

## Positions

| ETF | What it is | Shares | Avg cost | Price | Value | Weight | P&L $ | P&L % | Today |
|---|---|---|---|---|---|---|---|---|---|
| **VNQ** | US real estate | 341.196 | $95.81 | $95.36 | $32,537.23 | 35.7% | -152.75 | -0.47% | -0.77% |
| **SGOV** | Cash (T-bills) | 293.365 | $100.48 | $100.44 | $29,467.06 | 32.4% | -10.27 | -0.03% | +0.04% |
| **PDBC** | Commodities | 2,572.709 | $10.92 | $10.73 | $27,618.03 | 30.3% | -475.95 | -1.69% | +2.83% |

## Ledger

Every filled order in the account, oldest first (from Alpaca's order history).

| # | Filled (UTC) | Side | ETF | Shares | Price | Value | Order id |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-12 16:41 | 🟢 BUY | **PDBC** | 1,280.7586 | $18.31 | $23,450.69 | `849465fd` |
| 2 | 2026-11-12 16:41 | 🟢 BUY | **IEFA** | 380.5897 | $97.05 | $36,936.23 | `1856c75f` |
| 3 | 2026-11-12 16:41 | 🟢 BUY | **VOO** | 55.9604 | $698.94 | $39,113.05 | `a93fcb6b` |
| 4 | 2026-12-01 16:58 | 🔴 SELL | **IEFA** | 380.5897 | $94.18 | $35,843.94 | `8843034c` |
| 5 | 2026-12-01 16:58 | 🔴 SELL | **VOO** | 55.9604 | $679.02 | $37,998.14 | `170f017c` |
| 6 | 2026-12-01 16:58 | 🟢 BUY | **SGOV** | 386.3756 | $100.42 | $38,799.84 | `c0ce64c5` |
| 7 | 2026-12-01 16:58 | 🟢 BUY | **VNQ** | 366.0063 | $94.74 | $34,675.44 | `e21a4446` |
| 8 | 2026-12-07 19:58 | 🔴 SELL | **PDBC** | 1,280.7586 | $13.14 | $16,829.17 | `e1f591c7` |
| 9 | 2026-12-07 19:58 | 🔴 SELL | **VNQ** | 366.0063 | $96.38 | $35,275.69 | `17e61e98` |
| 10 | 2026-12-07 19:58 | 🟢 BUY | **SGOV** | 516.0566 | $100.48 | $51,853.37 | `44af24e8` |
| 11 | 2026-12-22 15:34 | 🔴 SELL | **SGOV** | 609.0671 | $100.30 | $61,089.43 | `b11e2da7` |
| 12 | 2026-12-22 15:34 | 🟢 BUY | **PDBC** | 2,572.7088 | $10.92 | $28,093.98 | `18a5c31c` |
| 13 | 2026-12-22 15:34 | 🟢 BUY | **VNQ** | 341.1959 | $95.81 | $32,689.98 | `965e87af` |

## Equity curve

| Date | Equity | Day change | From start | Drawdown from peak |
|---|---|---|---|---|
| 2026-11-11 | $100,000.00 | — | +0.00% | 0.00% |
| 2026-11-12 | $99,853.09 | -0.15% | -0.15% | -0.15% |
| 2026-11-13 | $99,666.30 | -0.19% | -0.33% | -0.33% |
| 2026-11-16 | $98,004.65 | -1.67% | -2.00% | -2.00% |
| 2026-11-17 | $97,116.30 | -0.91% | -2.88% | -2.88% |
| 2026-11-18 | $96,118.20 | -1.03% | -3.88% | -3.88% |
| 2026-11-19 | $94,926.95 | -1.24% | -5.07% | -5.07% |
| 2026-11-20 | $92,517.95 | -2.54% | -7.48% | -7.48% |
| 2026-11-23 | $94,809.21 | +2.48% | -5.19% | -5.19% |
| 2026-11-24 | $94,627.00 | -0.19% | -5.37% | -5.37% |
| 2026-11-25 | $94,848.32 | +0.23% | -5.15% | -5.15% |
| 2026-11-27 | $96,133.48 | +1.35% | -3.87% | -3.87% |
| 2026-11-30 | $96,122.80 | -0.01% | -3.88% | -3.88% |
| 2026-12-01 | $97,256.60 | +1.18% | -2.74% | -2.74% |
| 2026-12-02 | $97,579.06 | +0.33% | -2.42% | -2.42% |
| 2026-12-03 | $91,843.52 | -5.88% | -8.16% | -8.16% |
| 2026-12-04 | $92,102.19 | +0.28% | -7.90% | -7.90% |
| 2026-12-07 | $91,783.05 | -0.35% | -8.22% | -8.22% |
| 2026-12-08 | $91,801.10 | +0.02% | -8.20% | -8.20% |
| 2026-12-09 | $91,801.10 | +0.00% | -8.20% | -8.20% |
| 2026-12-10 | $91,810.12 | +0.01% | -8.19% | -8.19% |
| 2026-12-11 | $91,855.24 | +0.05% | -8.14% | -8.14% |
| 2026-12-14 | $91,864.27 | +0.01% | -8.14% | -8.14% |
| 2026-12-15 | $91,873.29 | +0.01% | -8.13% | -8.13% |
| 2026-12-16 | $91,882.32 | +0.01% | -8.12% | -8.12% |
| 2026-12-17 | $91,882.32 | +0.00% | -8.12% | -8.12% |
| 2026-12-18 | $91,620.61 | -0.28% | -8.38% | -8.38% |
| 2026-12-21 | $91,629.63 | +0.01% | -8.37% | -8.37% |
| 2026-12-22 | $91,636.47 | +0.01% | -8.36% | -8.36% |
| 2026-12-23 | $91,762.02 | +0.14% | -8.24% | -8.24% |
| 2026-12-24 | $91,972.40 | +0.23% | -8.03% | -8.03% |
| 2026-12-28 | $91,780.23 | -0.21% | -8.22% | -8.22% |
| 2026-12-29 | $91,233.28 | -0.60% | -8.77% | -8.77% |
| 2026-12-30 | $90,521.74 | -0.78% | -9.48% | -9.48% |
| 2026-12-31 | $91,042.19 | +0.57% | -8.96% | -8.96% |

## Scorecard

| Metric | Target | Actual |
|---|---|---|
| Total return | — | -8.96% |
| Max drawdown | better than −25% (halt level) | -9.48% |
| Sharpe (annualised) | > 0.5 | -3.25 |
| Best / worst day | — | +2.48% / -5.88% |
| Trading days tracked | — | 35 |
| Filled orders | — | 13 |

Updated automatically after every bot run. See also [[00 - Bot Dashboard]], [[07 - Trade Log]], [[06 - One-Month Trial]].
