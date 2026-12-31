---
type: live-day-trading
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-31
tags:
  - type/live-day-trading
  - department/trading
  - trading-bot
  - day-trading
  - alpaca
---

# 12 - Live Day Trading

> [!success] Real orders in a separate Alpaca paper account
> One strategy sends orders: the Opening Range Breakout rules from [[11 - Day Trading Simulator]] on SPY and QQQ, under the owner's paper exception OX-0001 ([[Approval List]]): it has **not** passed the evidence tests. The skill pack ([[14 - Skill Pack Day Trader]]) only logs what it would have done. Real bracket orders, practice money. Risk: **$500 per trade (a second same-direction SPY/QQQ trade gets half), $5,000 a day** (losses so far + what open trades could lose at their stops). Flat every day by 15:55 New York (checked, with an alert if anything is left open). Every entry also passes the locked risk guard and the Financial Brain 46.0 risk officer first (`bot/cro_gate.py`), which refuse it during a stop, on stale data or past the size limits; the officer's decisions are in `state/fb46/gate_day-trader.jsonl`.

> [!note] The account also carries the learning trades ([[Learning Lab]]), -252.58 so far. They are small, kept in their own record, and are not in the ledger below.

**Entry rule (since 27 Nov 2026):** trade only when SPY **and** QQQ have both broken out of their 09:30-09:45 range the same way, and only in the direction of each one's 20-day trend. Target: 3x the opening range (stop: the far side of it). It was picked as the best of 57 variants on 2016-2026, so that history flatters it: allowing for the search it is worth about +0.027R a trade, its 2016-2020 half was flat, and Financial Brain 40.0's independent risk review failed it on 3 of 11 checks ([[19 - Scoreboard]], [[Strategy Audit (Financial Brain 40.0)]]).

## Account

| | |
|---|---|
| Started | 2026-11-17 with $100,000.00 |
| **Equity** | **$98,260.61** (-1.74%, -1,739.39) |
| Trades | 23 (13 winners), -1,463.69 in the ledger below |
| Average R | +0.00 |
| Ledger vs account | the account moved -1,739.39, the ledger's closed trades -1,463.69: -23.12 is in neither the ledger nor the learning trades; run the Day trader fill check |
| Corrected | 2026-11-18 SPY short: exit 727.64 -> 717.21, P&L +35.10 -> +316.75 (fixed 2026-12-05: the exit fill had been matched to another trade) |

## One-month trial

| | |
|---|---|
| Trial | 2026-11-17 → 2026-12-17 (day 30 of 30) |
| Result so far | -1.74% |
| Expectation | see [[13 - Day Trading Month Simulation]] — the same rules on the previous month of real data |

## Ledger

| Date | Strategy | Sym | Dir | Qty | Entry (UTC) | Exit (UTC) | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| 2026-12-28 | ORB | QQQ | LONG | 53 | 676.96 (15:15) | 678.70 (20:55) | +92.22 | +0.37 |
| 2026-12-28 | ORB | SPY | LONG | 181 | 737.54 (15:15) | 738.34 (20:55) | +144.96 | +0.29 |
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
| ORB | 21 | 12 | -1,717.93 | -0.03 |
| Skill pack | 2 | 1 | +254.24 | +0.40 |

## Skill pack decisions

Every breakout the scanner found and what the pipeline decided. Source: [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT), vendored in the repo.

| Date | Sym | Breakout | Stop / target | Time machine | Decision |
|---|---|---|---|---|---|
| 2026-12-31 | QCOM | 10:00 AM @ 160.07 | 159.29 / 161.63 | target 25% / stop 75%, avg R -0.26 | skipped: time machine: leans toward the stop |
| 2026-12-31 | MU | 10:00 AM @ 695.61 | 690.37 / 706.09 | target 27% / stop 73%, avg R -0.20 | skipped: time machine: leans toward the stop |
| 2026-12-31 | AVGO | 10:00 AM @ 391.18 | 389.73 / 394.08 | target 26% / stop 74%, avg R -0.23 | skipped: time machine: leans toward the stop |
| 2026-12-30 | AMZN | 10:25 AM @ 275.27 | 274.1 / 277.61 | target 28% / stop 72%, avg R -0.16 | skipped: time machine: leans toward the stop |
| 2026-12-30 | XOM | 10:15 AM @ 162.2 | 161.94 / 162.72 | target 30% / stop 70%, avg R -0.09 | skipped: time machine: close to break-even |
| 2026-12-30 | BA | 10:10 AM @ 161.6 | 160.88 / 163.04 | target 30% / stop 69%, avg R -0.08 | skipped: time machine: close to break-even |
| 2026-12-30 | ADBE | 9:55 AM @ 205.74 | 204.56 / 208.1 | target 30% / stop 69%, avg R -0.09 | skipped: time machine: close to break-even |
| 2026-12-30 | CRM | 9:55 AM @ 158.59 | 156.96 / 161.85 | target 15% / stop 67%, avg R -0.30 | skipped: time machine: strongly toward the stop |
| 2026-12-30 | MSFT | 9:55 AM @ 464.97 | 461.58 / 471.75 | target 14% / stop 72%, avg R -0.38 | skipped: time machine: strongly toward the stop |
| 2026-12-30 | PLTR | 9:50 AM @ 214.76 | 211.89 / 220.5 | — | skipped: news: deal (Surf Air Mobility to Acquire Tuvoli, Expanding SurfOS Capabilities Powered by Palantir) |
| 2026-12-30 | ORCL | 9:50 AM @ 116.75 | 115.6 / 119.05 | target 22% / stop 76%, avg R -0.32 | skipped: time machine: leans toward the stop |
| 2026-12-29 | PLTR | 10:30 AM @ 209.34 | 207.99 / 212.04 | target 30% / stop 69%, avg R -0.08 | skipped: time machine: close to break-even |
| 2026-12-29 | META | 10:15 AM @ 727.35 | 725.18 / 731.69 | target 27% / stop 73%, avg R -0.18 | skipped: time machine: leans toward the stop |
| 2026-12-29 | CAT | 10:05 AM @ 587.05 | 585.95 / 589.25 | target 22% / stop 78%, avg R -0.35 | skipped: time machine: leans toward the stop |
| 2026-12-29 | BAC | 10:05 AM @ 47.34 | 47.26 / 47.5 | target 28% / stop 72%, avg R -0.17 | skipped: time machine: leans toward the stop |
| 2026-12-29 | QCOM | 10:00 AM @ 163.96 | 163.04 / 165.8 | target 25% / stop 75%, avg R -0.25 | skipped: time machine: leans toward the stop |
| 2026-12-29 | INTC | 10:00 AM @ 58.17 | 57.81 / 58.89 | target 27% / stop 73%, avg R -0.18 | skipped: time machine: leans toward the stop |
| 2026-12-29 | MA | 10:00 AM @ 684.35 | 683.5 / 686.05 | target 31% / stop 69%, avg R -0.06 | skipped: time machine: close to break-even |
| 2026-12-29 | JPM | 10:00 AM @ 311.83 | 311.51 / 312.47 | target 28% / stop 72%, avg R -0.17 | skipped: time machine: leans toward the stop |
| 2026-12-29 | BA | 9:55 AM @ 162.53 | 161.96 / 163.67 | target 31% / stop 68%, avg R -0.06 | skipped: time machine: close to break-even |
| 2026-12-29 | DIS | 9:50 AM @ 135.58 | 135.08 / 136.58 | — | skipped: news: deal (Reports Link Disney to Potential DAZN Partnership or Acquisition) |
| 2026-12-29 | WMT | 9:50 AM @ 124.47 | 124.1 / 125.21 | target 37% / stop 63%, avg R +0.11 | skipped: time machine: close to break-even |
| 2026-12-29 | XOM | 9:50 AM @ 162.55 | 162.21 / 163.23 | target 37% / stop 63%, avg R +0.10 | skipped: time machine: close to break-even |
| 2026-12-28 | BA | 10:35 AM @ 161.93 | 161.46 / 162.87 | target 32% / stop 68%, avg R -0.03 | skipped: time machine: close to break-even |
| 2026-12-28 | CRM | 10:30 AM @ 155.34 | 154.8 / 156.42 | target 32% / stop 68%, avg R -0.04 | skipped: time machine: close to break-even |
| 2026-12-28 | UNH | 10:25 AM @ 351.67 | 350.72 / 353.57 | — | skipped: news: deal (Surgery Partners Determines UnitedHealth Group's Unsolicited Bid Likely to Lead to Superio) |
| 2026-12-28 | ADBE | 10:20 AM @ 208.54 | 207.82 / 209.98 | target 33% / stop 67%, avg R -0.00 | skipped: time machine: close to break-even |
| 2026-12-28 | V | 10:20 AM @ 447.73 | 447.07 / 449.05 | target 40% / stop 60%, avg R +0.21 | **bought 219** (risk $145) |
| 2026-12-28 | QCOM | 10:15 AM @ 164.15 | 163.22 / 166.01 | target 27% / stop 73%, avg R -0.19 | skipped: time machine: leans toward the stop |
| 2026-12-28 | INTC | 10:15 AM @ 57.27 | 56.52 / 58.77 | target 26% / stop 67%, avg R -0.10 | skipped: time machine: close to break-even |
| 2026-12-28 | AMD | 10:15 AM @ 475.64 | 471.58 / 483.76 | target 28% / stop 72%, avg R -0.15 | skipped: time machine: leans toward the stop |
| 2026-12-28 | AMZN | 10:10 AM @ 273.59 | 272.54 / 275.69 | target 25% / stop 74%, avg R -0.23 | skipped: time machine: leans toward the stop |
| 2026-12-28 | NVDA | 10:05 AM @ 139.78 | 138.58 / 142.18 | target 24% / stop 75%, avg R -0.27 | skipped: time machine: leans toward the stop |
| 2026-12-28 | PLTR | 10:00 AM @ 206.24 | 204.6 / 209.52 | target 28% / stop 71%, avg R -0.14 | skipped: time machine: close to break-even |
| 2026-12-28 | META | 10:00 AM @ 730.4 | 725.37 / 740.46 | — | skipped: news: risk (Credit Default Swap Prices for Meta Platforms and Other Tech Giants Reach New Highs) |
| 2026-12-28 | MU | 9:55 AM @ 739.59 | 732.0 / 754.77 | target 27% / stop 73%, avg R -0.20 | skipped: time machine: leans toward the stop |
| 2026-12-23 | LLY | 10:35 AM @ 1332.24 | 1327.89 / 1340.94 | target 28% / stop 72%, avg R -0.17 | skipped: time machine: leans toward the stop |
| 2026-12-23 | XOM | 10:35 AM @ 158.91 | 158.11 / 160.51 | target 14% / stop 68%, avg R -0.31 | skipped: time machine: strongly toward the stop |
| 2026-12-23 | DIS | 10:30 AM @ 134.66 | 133.93 / 136.12 | target 30% / stop 45%, avg R +0.28 | **bought 684** (risk $499) |
| 2026-12-23 | CAT | 10:05 AM @ 576.63 | 573.28 / 583.33 | target 23% / stop 76%, avg R -0.29 | skipped: time machine: leans toward the stop |

## Daily reviews

[[Day Trade Review 2026-12-31|2026-12-31]] · [[Day Trade Review 2026-12-30|2026-12-30]] · [[Day Trade Review 2026-12-29|2026-12-29]] · [[Day Trade Review 2026-12-28|2026-12-28]] · [[Day Trade Review 2026-12-23|2026-12-23]] · [[Day Trade Review 2026-12-22|2026-12-22]] · [[Day Trade Review 2026-12-14|2026-12-14]] · [[Day Trade Review 2026-12-11|2026-12-11]] · [[Day Trade Review 2026-12-10|2026-12-10]] · [[Day Trade Review 2026-12-09|2026-12-09]] · [[Day Trade Review 2026-12-08|2026-12-08]] · [[Day Trade Review 2026-12-07|2026-12-07]] · [[Day Trade Review 2026-12-04|2026-12-04]] · [[Day Trade Review 2026-12-03|2026-12-03]] · [[Day Trade Review 2026-12-02|2026-12-02]] · [[Day Trade Review 2026-11-30|2026-11-30]] · [[Day Trade Review 2026-11-25|2026-11-25]] · [[Day Trade Review 2026-11-24|2026-11-24]] · [[Day Trade Review 2026-11-23|2026-11-23]] · [[Day Trade Review 2026-11-20|2026-11-20]] · [[Day Trade Review 2026-11-19|2026-11-19]] · [[Day Trade Review 2026-11-18|2026-11-18]] · [[Day Trade Review 2026-11-17|2026-11-17]]

Compare with the rule-based replay: [[11 - Day Trading Simulator#Scorecard]] · back to [[00 - Bot Dashboard]]
