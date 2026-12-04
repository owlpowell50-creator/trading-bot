---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-04
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-04 (prices through 2026-12-04)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- the bot holds its T-bill fund under the owner's cash paper policy (Financial Brain 40.0); the experimental rotation, run as a shadow portfolio without orders, would hold real estate 36%, cash 33%, commodities 31% if the month ended today
- foreign stocks would get in after a 0.9% rise (others unchanged)
- US stocks would get in after a 1.7% rise (others unchanged)
- 7-10y Treasuries would get in after a 2.7% rise (others unchanged)
- portfolio volatility 6.0% against a cap of 22.3%
- S&P 500 is -0.6% vs its 200-day average and -6.5% from its 1-year high
- live account -8.0% from its high (-2.3% counting the fund payouts the paper broker never credited)
- worst stress scenario for today's holdings: credit crisis -16.1%
- since 2026-11-12 the live account is -2.3% with US stocks -3.8%; in the 40-year backtest, 15-day stretches with a similar market move left the bot between -3.8% and +2.0% (middle -0.8%) - today's result is worse than most
- tracking check paused: the bot holds cash by the owner's policy, so it is meant to differ from the rotation's mix
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.0%, a 1-in-20 bad month -3.8%; the average of the worst 1% of months is -14.7%
- after the next rebalance the 1-in-20 bad month would be -4.1% (worst 1% of months -16.3%)
- where the risk comes from: real estate 72%, commodities 28% of the portfolio's swings (last year of data)
- unrealised P&L -5,837 USD: commodities -6,500, cash +15, real estate +648
- day trader last 10 sessions: 21 closed trades, 11 winners, avg R -0.12
- skill pack looked at 108 breakouts; most common decision: time machine (95)
- day trader under the current rules: 5 trades, average -0.16R vs +0.027R expected (deflated for 57 variants tested) - far too few trades to judge yet

## Alerts

- 🟠 foreign stocks is within 0.9% of entering the portfolio
- 🟠 US stocks is within 1.7% of entering the portfolio

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +12.3% (beats T-bills) | 18% | 31% | 9.2% fall → drop out |
| real estate | +7.1% (beats T-bills) | 38% | 36% | 4.8% fall → drop out |
| foreign stocks | +1.0% | 0% | 0% | 0.9% rise → get in |
| US stocks | +0.3% | 0% | 0% | 1.7% rise → get in |
| 7-10y Treasuries | -0.7% | 0% | 0% | 2.7% rise → get in |
| 20y+ Treasuries | -1.5% | 0% | 0% | 3.5% rise → get in |
| gold | -9.1% | 0% | 0% | 12.1% rise → get in |
| cash (T-bills) | +1.9% | 43% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 31% | 20% | 15% |
| foreign stocks | 23% | 17% | 17% |
| 7-10y Treasuries | 8% | 7% | 5% |
| 20y+ Treasuries | 13% | 12% | 10% |
| real estate | 16% | 16% | 14% |
| gold | 31% | 26% | 30% |
| commodities | 16% | 19% | 21% |

Portfolio volatility now **6.0%**, planned **6.7%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Credit crisis | -16.1% |
| Equity crash | -12.4% |
| Everything falls | -9.5% |
| Rate shock | -3.1% |
| Inflation shock | -2.8% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-24, 2026-11-25, 2026-11-30, 2026-12-03, 2026-12-04
- Closed trades 21, winners 11, P&L $-1,982.52, average R -0.12
- Skill pack decisions: time machine (95), news (11), bought (2)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
