---
type: replay
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-24
tags:
  - type/replay
  - department/trading
  - trading-bot
  - backtest
---

# 08 - Last 12 Months: Every Trade the Bot Would Have Made

> [!note] This is a replay, not live trading
> The current rules run on real market prices from the past year, starting with 10,000 on 2025-12-01. Costs included. The live paper account is in [[06 - One-Month Trial]] and [[07 - Trade Log]].

> [!success] Result: bot +17.0% (worst fall -10.4%) vs S&P 500 +10.3% (worst fall -11.6%)

```mermaid
xychart-beta
    title "10,000 invested: bot vs S&P 500"
    x-axis ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12", "2026-12-24"]
    y-axis "Value" 9428 --> 12539
    line [10000.0, 10250.1, 10654.7, 11431.0, 11361.0, 11774.5, 11903.1, 11406.6, 11870.9, 12279.6, 12257.3, 12183.6, 11705.6, 11701.8]
    line [10000.0, 10072.3, 10252.8, 10119.6, 9686.9, 10653.9, 11214.1, 11053.5, 11230.1, 11291.0, 11351.9, 11175.2, 10981.3, 11031.5]
```
*Lines: first = **Bot** · second = **S&P 500***

## Month by month

### 2025-12-01 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🟢 BUY | **GLDM** (Gold) | +20.1 pts | 20.1% |
| 🟢 BUY | **IEFA** (Developed ex-US stocks) | +41.4 pts | 41.4% |
| 🟢 BUY | **VOO** (US stocks (S&P 500)) | +38.5 pts | 38.5% |

Holdings: IEFA 41%, VOO 38%, GLDM 20%
Until the next rebalance: **bot +6.5%** vs S&P 500 +2.5%

### 2026-02-02 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🟢 BUY | **SGOV** (Cash (T-bills)) | +1.1 pts | 1.1% |
| 🟢 BUY | **PDBC** (Commodities) | +35.9 pts | 35.9% |
| 🟢 BUY | **GLDM** (Gold) | +0.6 pts | 20.7% |
| 🟢 BUY | **IEFA** (Developed ex-US stocks) | +0.9 pts | 42.3% |
| 🔴 SELL | **VOO** (US stocks (S&P 500)) | -38.5 pts | 0.0% |

Holdings: IEFA 42%, PDBC 36%, GLDM 21%, SGOV 1%
Until the next rebalance: **bot +7.3%** vs S&P 500 -1.3%

### 2026-03-02 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🔴 SELL | **SGOV** (Cash (T-bills)) | -1.1 pts | 0.0% |
| 🔴 SELL | **PDBC** (Commodities) | -3.1 pts | 32.8% |
| 🔴 SELL | **GLDM** (Gold) | -0.9 pts | 19.8% |
| 🟢 BUY | **IEFA** (Developed ex-US stocks) | +5.1 pts | 47.4% |

Holdings: IEFA 47%, PDBC 33%, GLDM 20%
Until the next rebalance: **bot +3.0%** vs S&P 500 +5.3%

### 2026-05-01 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🟢 BUY | **PDBC** (Commodities) | +3.2 pts | 36.0% |
| 🔴 SELL | **GLDM** (Gold) | -4.1 pts | 15.7% |
| 🔴 SELL | **IEFA** (Developed ex-US stocks) | -47.4 pts | 0.0% |
| 🟢 BUY | **VOO** (US stocks (S&P 500)) | +48.4 pts | 48.4% |

Holdings: VOO 48%, PDBC 36%, GLDM 16%
Until the next rebalance: **bot +1.1%** vs S&P 500 +5.3%

### 2026-06-01 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🔴 SELL | **PDBC** (Commodities) | -5.6 pts | 30.4% |
| 🔴 SELL | **GLDM** (Gold) | -15.7 pts | 0.0% |
| 🟢 BUY | **IEFA** (Developed ex-US stocks) | +25.4 pts | 25.4% |
| 🔴 SELL | **VOO** (US stocks (S&P 500)) | -4.1 pts | 44.2% |

Holdings: VOO 44%, PDBC 30%, IEFA 25%
Until the next rebalance: **bot +3.2%** vs S&P 500 +0.7%

### 2026-09-01 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🔴 SELL | **PDBC** (Commodities) | -2.0 pts | 28.4% |
| 🟢 BUY | **IEFA** (Developed ex-US stocks) | +7.2 pts | 32.5% |
| 🔴 SELL | **VOO** (US stocks (S&P 500)) | -5.2 pts | 39.1% |

Holdings: VOO 39%, IEFA 33%, PDBC 28%
Until the next rebalance: **bot -4.7%** vs S&P 500 -2.7%

### 2026-12-01 — rebalance

| Action | ETF | Change | New weight |
|---|---|---|---|
| 🟢 BUY | **SGOV** (Cash (T-bills)) | +36.3 pts | 36.3% |
| 🔴 SELL | **PDBC** (Commodities) | -0.5 pts | 27.9% |
| 🔴 SELL | **IEFA** (Developed ex-US stocks) | -32.5 pts | 0.0% |
| 🟢 BUY | **VNQ** (US real estate) | +35.9 pts | 35.9% |
| 🔴 SELL | **VOO** (US stocks (S&P 500)) | -39.1 pts | 0.0% |

Holdings: SGOV 36%, VNQ 36%, PDBC 28%
Until the next rebalance: **bot -0.0%** vs S&P 500 +0.5%

Back to [[00 - Bot Dashboard]] · Full 30-year evidence: [[03 - Backtest Report]]
