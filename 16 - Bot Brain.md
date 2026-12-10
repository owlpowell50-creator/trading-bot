---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-10
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-10 (prices through 2026-12-10)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 35%, cash 33%, commodities 32%
- that would mean real estate 0% → 35%; cash 100% → 33%; commodities 0% → 32% at the next rebalance (1 Jan)
- 7-10y Treasuries would get in after a 1.7% rise (others unchanged)
- 20y+ Treasuries would get in after a 1.9% rise (others unchanged)
- real estate would drop out after a 2.6% fall (others unchanged)
- portfolio volatility 0.0% against a cap of 22.3%
- S&P 500 is -3.9% vs its 200-day average and -9.6% from its 1-year high
- live account -8.2% from its high (-2.4% counting the fund payouts the paper broker never credited)
- worst stress scenario for today's holdings: equity crash +0.0%
- since 2026-11-12 the live account is -2.4% with US stocks -4.3%; in the 40-year backtest, 17-day stretches with a similar market move left the bot between -4.1% and +2.0% (middle -0.9%) - today's result is normal
- tracking: live -2.4% vs -3.6% for the rules' own mix over the same days (gap +1.2%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -0.0%, a 1-in-20 bad month -0.0%; the average of the worst 1% of months is -0.0%
- after the next rebalance the 1-in-20 bad month would be -4.2% (worst 1% of months -16.2%)
- unrealised P&L +29 USD: cash +29
- day trader last 10 sessions: 21 closed trades, 11 winners, avg R -0.03
- skill pack looked at 108 breakouts; most common decision: time machine (95)
- day trader under the current rules: 5 trades, average -0.16R vs +0.027R expected (deflated for 54 variants tested) - far too few trades to judge yet

## Alerts

- 🟠 7-10y Treasuries is within 1.7% of entering the portfolio
- 🟠 20y+ Treasuries is within 1.9% of entering the portfolio

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +10.6% (beats T-bills) | 0% | 32% | 7.7% fall → drop out |
| real estate | +4.7% (beats T-bills) | 0% | 35% | 2.6% fall → drop out |
| 7-10y Treasuries | +0.3% | 0% | 0% | 1.7% rise → get in |
| 20y+ Treasuries | +0.1% | 0% | 0% | 1.9% rise → get in |
| foreign stocks | -1.9% | 0% | 0% | 4.0% rise → get in |
| US stocks | -3.0% | 0% | 0% | 5.1% rise → get in |
| gold | -11.3% | 0% | 0% | 15.0% rise → get in |
| cash (T-bills) | +2.0% | 100% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 27% | 21% | 15% |
| foreign stocks | 21% | 18% | 17% |
| 7-10y Treasuries | 7% | 6% | 5% |
| 20y+ Treasuries | 12% | 12% | 10% |
| real estate | 15% | 16% | 14% |
| gold | 33% | 27% | 30% |
| commodities | 16% | 18% | 21% |

Portfolio volatility now **0.0%**, planned **7.0%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Equity crash | +0.0% |
| Credit crisis | +0.0% |
| Inflation shock | +0.0% |
| Rate shock | +0.0% |
| Everything falls | +0.0% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-24, 2026-11-25, 2026-11-30, 2026-12-03, 2026-12-04
- Closed trades 21, winners 11, P&L $-1,700.87, average R -0.03
- Skill pack decisions: time machine (95), news (11), bought (2)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
