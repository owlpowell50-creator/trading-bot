---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-22
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-22 (prices through 2026-12-22)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 36%, cash 33%, commodities 31%
- no big changes expected at the next rebalance (1 Jan)
- US stocks would get in after a 1.5% rise (others unchanged)
- 7-10y Treasuries would get in after a 2.3% rise (others unchanged)
- foreign stocks would get in after a 3.1% rise (others unchanged)
- portfolio volatility 7.3% against a cap of 22.3%
- S&P 500 is -0.5% vs its 200-day average and -6.2% from its 1-year high
- live account -8.4% from its high (-2.3% counting the fund payouts the paper broker never credited)
- worst stress scenario for today's holdings: credit crisis -18.4%
- since 2026-11-12 the live account is -2.3% with US stocks -3.5%; in the 40-year backtest, 27-day stretches with a similar market move left the bot between -4.0% and +2.6% (middle -0.6%) - today's result is worse than most
- tracking: live -2.3% vs -4.6% for the rules' own mix over the same days (gap +2.3%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.1%, a 1-in-20 bad month -4.0%; the average of the worst 1% of months is -16.2%
- after the next rebalance the 1-in-20 bad month would be -4.1% (worst 1% of months -16.3%)
- where the risk comes from: commodities 67%, real estate 33% of the portfolio's swings (last year of data)
- unrealised P&L -44 USD: cash -42, real estate -2, commodities +0
- day trader last 10 sessions: 21 closed trades, 11 winners, avg R -0.03
- skill pack looked at 108 breakouts; most common decision: time machine (95)
- day trader under the current rules: 5 trades, average -0.16R vs +0.027R expected (deflated for 54 variants tested) - far too few trades to judge yet

## Alerts

- 🟠 US stocks is within 1.5% of entering the portfolio
- 🟠 live account is +2.3% away from what the rules' mix returned since 2026-11-12 - look for a missed trade, odd fills or idle cash

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +8.1% (beats T-bills) | 31% | 31% | 5.5% fall → drop out |
| real estate | +7.4% (beats T-bills) | 36% | 36% | 4.9% fall → drop out |
| US stocks | +0.7% | 0% | 0% | 1.5% rise → get in |
| 7-10y Treasuries | -0.2% | 0% | 0% | 2.3% rise → get in |
| foreign stocks | -0.9% | 0% | 0% | 3.1% rise → get in |
| 20y+ Treasuries | -1.5% | 0% | 0% | 3.7% rise → get in |
| gold | -13.6% | 0% | 0% | 18.2% rise → get in |
| cash (T-bills) | +2.2% | 34% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 26% | 22% | 16% |
| foreign stocks | 18% | 18% | 17% |
| 7-10y Treasuries | 6% | 6% | 5% |
| 20y+ Treasuries | 11% | 11% | 10% |
| real estate | 12% | 16% | 14% |
| gold | 28% | 27% | 30% |
| commodities | 19% | 18% | 22% |

Portfolio volatility now **7.3%**, planned **7.3%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Credit crisis | -18.4% |
| Equity crash | -13.5% |
| Everything falls | -10.2% |
| Rate shock | -2.9% |
| Inflation shock | -1.2% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-24, 2026-11-25, 2026-11-30, 2026-12-03, 2026-12-04
- Closed trades 21, winners 11, P&L $-1,700.87, average R -0.03
- Skill pack decisions: time machine (95), news (11), bought (2)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
