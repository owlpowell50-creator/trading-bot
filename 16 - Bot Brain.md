---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-31
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-31 (prices through 2026-12-31)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 35%, cash 33%, commodities 31%
- no big changes expected at the next rebalance (1 Jan)
- US stocks would get in after a 2.4% rise (others unchanged)
- real estate would drop out after a 3.3% fall (others unchanged)
- foreign stocks would get in after a 3.3% rise (others unchanged)
- portfolio volatility 7.4% against a cap of 22.3%
- S&P 500 is -1.6% vs its 200-day average and -6.9% from its 1-year high
- live account -8.9% from its high (-2.9% counting the fund payouts the paper broker never credited)
- worst stress scenario for today's holdings: credit crisis -18.3%
- since 2026-11-12 the live account is -2.9% with US stocks -4.2%; in the 40-year backtest, 33-day stretches with a similar market move left the bot between -4.2% and +3.1% (middle -0.7%) - today's result is worse than most
- tracking: live -2.9% vs -5.3% for the rules' own mix over the same days (gap +2.4%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.1%, a 1-in-20 bad month -4.0%; the average of the worst 1% of months is -16.2%
- after the next rebalance the 1-in-20 bad month would be -4.1% (worst 1% of months -16.3%)
- where the risk comes from: commodities 66%, real estate 34% of the portfolio's swings (last year of data)
- unrealised P&L -639 USD: commodities -476, real estate -153, cash -10
- day trader last 10 sessions: 21 closed trades, 11 winners, avg R -0.11
- skill pack looked at 91 breakouts; most common decision: time machine (78)
- day trader under the current rules: 7 trades, average -0.02R vs +0.030R expected (deflated for 57 variants tested) - far too few trades to judge yet

## Alerts

- 🟠 live account is +2.4% away from what the rules' mix returned since 2026-11-12 - look for a missed trade, odd fills or idle cash

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +6.4% (beats T-bills) | 30% | 31% | 3.9% fall → drop out |
| real estate | +5.8% (beats T-bills) | 36% | 35% | 3.3% fall → drop out |
| US stocks | -0.1% | 0% | 0% | 2.4% rise → get in |
| foreign stocks | -1.0% | 0% | 0% | 3.3% rise → get in |
| 7-10y Treasuries | -1.3% | 0% | 0% | 3.6% rise → get in |
| 20y+ Treasuries | -4.0% | 0% | 0% | 6.5% rise → get in |
| gold | -14.3% | 0% | 0% | 19.3% rise → get in |
| cash (T-bills) | +2.3% | 34% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 20% | 22% | 16% |
| foreign stocks | 16% | 18% | 17% |
| 7-10y Treasuries | 6% | 6% | 5% |
| 20y+ Treasuries | 10% | 11% | 10% |
| real estate | 13% | 16% | 15% |
| gold | 25% | 26% | 30% |
| commodities | 19% | 18% | 22% |

Portfolio volatility now **7.4%**, planned **7.4%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Credit crisis | -18.3% |
| Equity crash | -13.5% |
| Everything falls | -10.2% |
| Rate shock | -2.9% |
| Inflation shock | -1.3% |

*Scenarios: asset moves in past crashes, applied to the holdings above. More in [[15 - Crisis Simulation]].*

## Day trader

- Sessions reviewed: 2026-11-25, 2026-11-30, 2026-12-03, 2026-12-04, 2026-12-28
- Closed trades 21, winners 11, P&L $-1,699.29, average R -0.11
- Skill pack decisions: time machine (78), news (10), bought (3)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[01 - How the Bot Works]] · [[02 - Risk Limits]]
