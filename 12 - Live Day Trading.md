---
type: live-day-trading
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-14
tags:
  - type/live-day-trading
  - department/trading
  - trading-bot
  - day-trading
  - alpaca
---

# 12 - Live Day Trading

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 14 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

> [!warning] No orders since the owner's cash / no-trade paper policy (Financial Brain 40.0, decided 4 Dec 2026, first session 7 Dec)
> No strategy met the activation standard written before the tests, so the account places no new trades. The ORB pair and the skill pack keep running every session as **experiments**: each would-be trade is logged and later scored on real prices, never sent ([[00 - Financial Brain 40.0 Strategy Optimization]]). Until 4 Dec both traded here with real bracket orders in a separate Alpaca paper account (practice money): $500 risk a trade (a second same-direction SPY/QQQ trade gets half), $5,000 a day, flat by 15:55 New York.

**Entry rule (since 27 Nov 2026):** trade only when SPY **and** QQQ have both broken out of their 09:30-09:45 range the same way, and only in the direction of each one's 20-day trend. Target: 3x the opening range (stop: the far side of it). It was picked as the best of 57 variants on 2016-2026, so that history flatters it: allowing for the search it is worth about +0.027R a trade, its 2016-2020 half was flat, and Financial Brain 40.0's independent risk review failed it on 3 of 11 checks ([[19 - Scoreboard]], [[Strategy Audit (Financial Brain 40.0)]]).

## Account

| | |
|---|---|
| Started | 2026-11-17 with $100,000.00 |
| **Equity** | **$98,281.36** (-1.72%, -1,718.64) |
| Trades | 21 (11 winners), -1,700.87 in the ledger below |
| Average R | -0.03 |
| Checked against the broker | the ledger equals the broker's 121 fills since 2026-11-17 (`tools/daytrade_reconcile.py`); the account is -17.77 away from the closed trades: charges, not trades |
| Corrected | 2026-11-18 SPY short: exit 727.64 -> 717.21, P&L +35.10 -> +316.75 (fixed 2026-12-05: the exit fill had been matched to another trade) |

## One-month trial

| | |
|---|---|
| Trial | 2026-11-17 → 2026-12-17 (day 28 of 30) |
| Result so far | -1.72% |
| Expectation | see [[13 - Day Trading Month Simulation]] — the same rules on the previous month of real data |

## Ledger

| Date | Strategy | Sym | Dir | Qty | Entry (UTC) | Exit (UTC) | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| 2026-12-04 | Skill pack | COST | LONG | 88 | 1113.80 (15:15) | 1108.45 (16:52) | -470.80 | -1.18 |
| 2026-12-04 | ORB | SPY | SHORT | 94 | 730.64 (14:50) | 728.81 (20:55) | +171.86 | +0.35 |
| 2026-12-04 | ORB | QQQ | SHORT | 35 | 656.42 (14:50) | 655.24 (20:55) | +41.25 | +0.17 |
| 2026-12-03 | ORB | QQQ | LONG | 106 | 668.29 (15:00) | 671.65 (20:56) | +355.74 | +0.72 |
| 2026-12-03 | Skill pack | V | LONG | 228 | 427.13 (14:50) | 430.31 (16:17) | +725.04 | +1.98 |
| 2026-11-30 | ORB | QQQ | SHORT | 60 | 653.92 (15:15) | 658.28 (16:17) | -261.62 | -1.05 |
| 2026-11-30 | ORB | SPY | SHORT | 143 | 729.91 (15:15) | 733.43 (16:19) | -503.26 | -1.01 |
| 2026-11-25 | ORB | QQQ | LONG | 25 | 617.73 (15:00) | 632.00 (18:46) | +356.69 | +1.48 |
| 2026-11-25 | ORB | SPY | LONG | 66 | 703.19 (15:00) | 714.55 (18:20) | +750.21 | +1.50 |
| 2026-11-24 | ORB | QQQ | LONG | 39 | 642.39 (15:00) | 635.73 (15:25) | -259.60 | -1.04 |
| 2026-11-24 | ORB | SPY | LONG | 84 | 718.91 (14:50) | 697.75 (25 Nov 14:42, held overnight) | -1,777.44 | -3.60 |
| 2026-11-23 | ORB | QQQ | LONG | 35 | 656.79 (15:25) | 637.36 (24 Nov 14:37, held overnight) | -680.14 | -1.38 |
| 2026-11-23 | ORB | SPY | LONG | 39 | 726.68 (15:25) | 713.53 (24 Nov 14:37, held overnight) | -512.86 | -1.04 |
| 2026-11-20 | ORB | SPY | LONG | 28 | 715.49 (14:55) | 711.86 (15:19) | -101.50 | -1.03 |
| 2026-11-20 | ORB | QQQ | LONG | 31 | 640.17 (14:55) | 633.93 (15:18) | -193.36 | -1.07 |
| 2026-11-19 | ORB | QQQ | SHORT | 29 | 667.58 (15:15) | 661.69 (15:31) | +170.73 | +0.93 |
| 2026-11-19 | ORB | SPY | SHORT | 27 | 733.67 (15:15) | 727.64 (15:36) | +162.81 | +1.07 |
| 2026-11-18 | ORB | QQQ | SHORT | 30 | 654.44 (16:40) | 662.01 (17:29) | -226.97 | -0.96 |
| 2026-11-18 | ORB | SPY | SHORT | 27 | 728.94 (14:50) | 717.21 (19 Nov 20:55, held overnight) | +316.75 | +2.22 |
| 2026-11-17 | ORB | QQQ | SHORT | 30 | 658.73 (15:10) | 653.93 (15:40) | +144.03 | +1.16 |
| 2026-11-17 | ORB | SPY | SHORT | 27 | 736.78 (15:10) | 733.39 (15:40) | +91.57 | +1.20 |

## By strategy

| Strategy | Trades | Winners | P&L $ | Avg R |
|---|---|---|---|---|
| ORB | 19 | 10 | -1,955.11 | -0.07 |
| Skill pack | 2 | 1 | +254.24 | +0.40 |

## Skill pack decisions

Every breakout the scanner found and what the pipeline decided. Source: [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT), vendored in the repo.

| Date | Sym | Breakout | Stop / target | Time machine | Decision |
|---|---|---|---|---|---|
| 2026-12-14 | V | 10:20 AM @ 431.43 | 430.16 / 433.97 | target 35% / stop 62%, avg R +0.09 | skipped: time machine: close to break-even |
| 2026-12-14 | CAT | 10:10 AM @ 542.64 | 535.21 / 557.5 | target 7% / stop 46%, avg R -0.13 | skipped: time machine: strongly toward the stop |
| 2026-12-14 | UNH | 9:55 AM @ 343.06 | 341.33 / 346.52 | target 30% / stop 69%, avg R -0.07 | skipped: time machine: close to break-even |
| 2026-12-14 | QCOM | 9:50 AM @ 155.32 | 154.02 / 157.92 | target 26% / stop 74%, avg R -0.22 | skipped: time machine: leans toward the stop |
| 2026-12-14 | MU | 9:50 AM @ 798.15 | 779.94 / 834.57 | target 14% / stop 54%, avg R -0.12 | skipped: time machine: leans toward the stop |
| 2026-12-14 | INTC | 9:50 AM @ 55.22 | 54.39 / 56.88 | target 27% / stop 65%, avg R -0.07 | skipped: time machine: close to break-even |
| 2026-12-14 | CRM | 9:50 AM @ 168.44 | 166.62 / 172.08 | target 17% / stop 64%, avg R -0.22 | skipped: time machine: leans toward the stop |
| 2026-12-14 | MA | 9:50 AM @ 663.07 | 661.31 / 666.59 | target 32% / stop 67%, avg R -0.03 | skipped: time machine: close to break-even |
| 2026-12-14 | AMD | 9:50 AM @ 432.66 | 423.26 / 451.46 | target 17% / stop 57%, avg R -0.11 | skipped: time machine: leans toward the stop |
| 2026-12-14 | AMZN | 9:50 AM @ 255.19 | 252.52 / 260.53 | target 13% / stop 56%, avg R -0.18 | skipped: time machine: leans toward the stop |
| 2026-12-11 | DIS | 10:35 AM @ 133.58 | 133.03 / 134.68 | target 37% / stop 53%, avg R +0.28 | **bought 735** (risk $404) |
| 2026-12-11 | ORCL | 10:35 AM @ 98.17 | 96.83 / 100.85 | target 20% / stop 59%, avg R -0.08 | skipped: time machine: leans toward the stop |
| 2026-12-11 | AVGO | 10:35 AM @ 338.15 | 333.8 / 346.85 | — | skipped: news: earnings (Broadcom Reports October-Quarter Financial Results and Raises AI Revenue Guidance) |
| 2026-12-11 | META | 10:35 AM @ 677.92 | 669.09 / 695.58 | target 8% / stop 38%, avg R -0.07 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | AMZN | 10:35 AM @ 254.58 | 252.37 / 259.0 | target 14% / stop 54%, avg R -0.12 | skipped: time machine: leans toward the stop |
| 2026-12-11 | QCOM | 10:25 AM @ 153.95 | 153.16 / 155.53 | target 27% / stop 73%, avg R -0.20 | skipped: time machine: leans toward the stop |
| 2026-12-11 | MU | 10:25 AM @ 750.53 | 732.95 / 785.69 | target 8% / stop 44%, avg R -0.10 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | NFLX | 10:25 AM @ 60.27 | 59.56 / 61.69 | target 3% / stop 42%, avg R -0.22 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | MA | 10:20 AM @ 664.63 | 661.7 / 670.49 | target 26% / stop 51%, avg R +0.12 | skipped: time machine: close to break-even |
| 2026-12-11 | V | 10:20 AM @ 432.17 | 429.66 / 437.19 | target 14% / stop 40%, avg R +0.07 | skipped: time machine: leans toward the stop |
| 2026-12-11 | BAC | 10:10 AM @ 45.56 | 45.25 / 46.18 | target 11% / stop 63%, avg R -0.32 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | JPM | 10:10 AM @ 304.51 | 302.52 / 308.49 | target 14% / stop 63%, avg R -0.28 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | BA | 10:05 AM @ 160.66 | 159.56 / 162.86 | target 21% / stop 70%, avg R -0.24 | skipped: time machine: leans toward the stop |
| 2026-12-11 | WMT | 10:00 AM @ 126.48 | 125.16 / 129.12 | target 3% / stop 27%, avg R +0.00 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | CRM | 9:55 AM @ 167.51 | 166.72 / 169.09 | target 27% / stop 73%, avg R -0.20 | skipped: time machine: leans toward the stop |
| 2026-12-11 | INTC | 9:50 AM @ 53.93 | 53.36 / 55.07 | target 29% / stop 71%, avg R -0.13 | skipped: time machine: close to break-even |
| 2026-12-11 | ADBE | 9:50 AM @ 204.31 | 201.3 / 210.33 | target 6% / stop 47%, avg R -0.21 | skipped: time machine: strongly toward the stop |
| 2026-12-11 | LLY | 9:50 AM @ 1377.79 | 1369.8 / 1393.77 | target 29% / stop 68%, avg R -0.08 | skipped: time machine: close to break-even |
| 2026-12-11 | AMD | 9:50 AM @ 409.5 | 406.12 / 416.26 | target 29% / stop 71%, avg R -0.14 | skipped: time machine: close to break-even |
| 2026-12-10 | ADBE | 10:10 AM @ 205.85 | 201.25 / 215.05 | — | skipped: news: earnings (Adobe Inc. Reports Fiscal Fourth-Quarter 2026 Results and Provides 2027 Outlook) |
| 2026-12-10 | AVGO | 9:50 AM @ 342.55 | 332.6 / 362.45 | — | skipped: news: earnings (Broadcom Reports Fiscal Fourth-Quarter 2026 Financial Results and Announces $20 Billion Bu) |
| 2026-12-10 | TSLA | 9:50 AM @ 357.55 | 353.02 / 366.61 | target 20% / stop 46%, avg R +0.09 | skipped: time machine: close to break-even |
| 2026-12-08 | AAPL | 10:25 AM @ 352.91 | 350.52 / 357.69 | target 10% / stop 53%, avg R -0.15 | skipped: time machine: strongly toward the stop |
| 2026-12-08 | WMT | 10:10 AM @ 126.25 | 125.53 / 127.69 | — | skipped: news: earnings (Walmart Updates AI Shopping Strategy and Membership Bundling) |
| 2026-12-08 | DIS | 9:55 AM @ 133.54 | 133.07 / 134.48 | target 33% / stop 66%, avg R +0.01 | skipped: time machine: close to break-even |
| 2026-12-08 | UBER | 9:55 AM @ 62.95 | 62.56 / 63.73 | target 29% / stop 66%, avg R -0.06 | skipped: time machine: close to break-even |
| 2026-12-08 | MA | 9:55 AM @ 675.94 | 673.76 / 680.3 | target 33% / stop 65%, avg R +0.01 | skipped: time machine: close to break-even |
| 2026-12-08 | V | 9:55 AM @ 435.27 | 433.42 / 438.97 | target 31% / stop 57%, avg R +0.11 | skipped: time machine: close to break-even |
| 2026-12-08 | PLTR | 9:50 AM @ 185.6 | 180.83 / 195.14 | target 2% / stop 29%, avg R -0.06 | skipped: time machine: strongly toward the stop |
| 2026-12-08 | ADBE | 9:50 AM @ 220.08 | 216.99 / 226.26 | target 7% / stop 45%, avg R -0.14 | skipped: time machine: strongly toward the stop |

## Daily reviews

[[Day Trade Review 2026-12-14|2026-12-14]] · [[Day Trade Review 2026-12-11|2026-12-11]] · [[Day Trade Review 2026-12-10|2026-12-10]] · [[Day Trade Review 2026-12-09|2026-12-09]] · [[Day Trade Review 2026-12-08|2026-12-08]] · [[Day Trade Review 2026-12-07|2026-12-07]] · [[Day Trade Review 2026-12-04|2026-12-04]] · [[Day Trade Review 2026-12-03|2026-12-03]] · [[Day Trade Review 2026-12-02|2026-12-02]] · [[Day Trade Review 2026-11-30|2026-11-30]] · [[Day Trade Review 2026-11-25|2026-11-25]] · [[Day Trade Review 2026-11-24|2026-11-24]] · [[Day Trade Review 2026-11-23|2026-11-23]] · [[Day Trade Review 2026-11-20|2026-11-20]] · [[Day Trade Review 2026-11-19|2026-11-19]] · [[Day Trade Review 2026-11-18|2026-11-18]] · [[Day Trade Review 2026-11-17|2026-11-17]]

Compare with the rule-based replay: [[11 - Day Trading Simulator#Scorecard]] · back to [[00 - Bot Dashboard]]
