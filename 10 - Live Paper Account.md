---
type: live-account
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-04
tags:
  - type/live-account
  - department/trading
  - trading-bot
  - live-account
  - alpaca
---

# 10 - Live Paper Account

> [!success] Real data from Alpaca (ALPACA-PAPER) — pulled 2026-12-04 16:06 UTC
> Every number on this page comes from the broker's API: the trades really happened in Alpaca's paper-trading account, at real market prices. Paper means the $100,000 is practice money, not your savings.

## Account

| | |
|---|---|
| Account | •••PJMU · ACTIVE · USD |
| Started with | $100,000.00 on 2026-11-12 |
| **Equity now** | **$91,954.69** |
| Change since start | -8,045.31 (-8.05%) |
| Change today | +111.17 (+0.12%) |
| Invested | $91,089.41 |
| Cash | $865.28 |
| Unrealised P&L (open positions) | -5,836.56 |
| Realised P&L (closed lots) | -2,207.20 |
| Fund payouts the paper broker never credited | +5,746.87 (`state/distributions.json`) |
| Equity with those payouts | $97,701.56 (-2.30% since start) |

> [!info] Alpaca's paper accounts do not pay dividends: a fund's price drops on its ex-date but no cash arrives. A real account would get it, so the second figure is the fairer score. The kill switch and every risk limit still use the broker's own equity.

## Positions

| ETF | What it is | Shares | Avg cost | Price | Value | Weight | P&L $ | P&L % | Today |
|---|---|---|---|---|---|---|---|---|---|
| **SGOV** | Cash (T-bills) | 386.376 | $100.42 | $100.46 | $38,815.30 | 42.2% | +15.46 | +0.04% | +0.02% |
| **VNQ** | US real estate | 366.006 | $94.74 | $96.51 | $35,323.27 | 38.4% | +647.83 | +1.87% | +0.83% |
| **PDBC** | Commodities | 1,280.759 | $18.31 | $13.23 | $16,950.84 | 18.4% | -6,499.85 | -27.72% | -1.08% |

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
| 2026-12-04 | $91,954.69 | +0.12% | -8.05% | -8.05% |

## Scorecard

| Metric | Target | Actual |
|---|---|---|
| Total return | — | -8.05% |
| Max drawdown | better than −25% (halt level) | -8.16% |
| Sharpe (annualised) | > 0.5 | needs 20+ days |
| Best / worst day | — | +2.48% / -5.88% |
| Trading days tracked | — | 17 |
| Filled orders | — | 7 |

Updated automatically after every bot run. See also [[00 - Bot Dashboard]], [[07 - Trade Log]], [[06 - One-Month Trial]].
