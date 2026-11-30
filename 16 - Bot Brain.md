---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-11-30
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-11-30 (prices through 2026-11-30)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 36%, cash 33%, commodities 31%
- that would mean real estate 0% → 36%; cash 1% → 33%; commodities 23% → 31%; foreign stocks 37% → 0% at the next rebalance (1 Dec)
- real estate would drop out after a 1.4% fall (others unchanged)
- US stocks would get in after a 1.9% rise (others unchanged)
- foreign stocks would get in after a 2.5% rise (others unchanged)
- portfolio volatility 13.1% against a cap of 22.3%
- S&P 500 is +0.0% vs its 200-day average and -6.1% from its 1-year high
- live account -3.7% from its high
- worst stress scenario for today's holdings: equity crash -20.7%
- since 2026-11-12 the live account is -3.7% with US stocks -3.4%; in the 40-year backtest, 11-day stretches with a similar market move left the bot between -3.1% and +1.6% (middle -0.7%) - today's result is worse than most
- tracking: live -3.7% vs -3.7% for the rules' own mix over the same days (gap -0.1%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.6%, a 1-in-20 bad month -6.7%; the average of the worst 1% of months is -19.2%
- after the next rebalance the 1-in-20 bad month would be -4.1% (worst 1% of months -16.3%)
- where the risk comes from: foreign stocks 47%, US stocks 45%, commodities 8% of the portfolio's swings (last year of data)
- unrealised P&L -3,758 USD: US stocks -1,486, foreign stocks -1,427, commodities -845
- day trader last 7 sessions: 14 closed trades, 7 winners, avg R -0.18
- skill pack looked at 84 breakouts; most common decision: time machine (76)
- day trader's current rules expect about +0.15R a trade (2021-now) - no live trades under them yet

## Alerts

- 🟠 real estate is within 1.4% of leaving the portfolio
- 🟠 US stocks is within 1.9% of entering the portfolio
- 🟠 US stocks volatility 32% (1 month) vs 15% normal

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +9.3% (beats T-bills) | 23% | 31% | 6.5% fall → drop out |
| real estate | +3.7% (beats T-bills) | 0% | 36% | 1.4% fall → drop out |
| US stocks | +0.3% | 39% | 0% | 1.9% rise → get in |
| foreign stocks | -0.2% | 37% | 0% | 2.5% rise → get in |
| 7-10y Treasuries | -1.5% | 0% | 0% | 3.8% rise → get in |
| 20y+ Treasuries | -3.4% | 0% | 0% | 5.8% rise → get in |
| gold | -17.5% | 0% | 0% | 23.9% rise → get in |
| cash (T-bills) | +2.2% | 1% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 32% | 20% | 15% |
| foreign stocks | 25% | 17% | 17% |
| 7-10y Treasuries | 7% | 6% | 5% |
| 20y+ Treasuries | 12% | 11% | 10% |
| real estate | 19% | 16% | 14% |
| gold | 34% | 26% | 30% |
| commodities | 20% | 18% | 21% |

Portfolio volatility now **13.1%**, planned **6.6%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Equity crash | -20.7% |
| Credit crisis | -19.9% |
| Everything falls | -13.7% |
| Inflation shock | -5.3% |
| Rate shock | -3.8% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-19, 2026-11-20, 2026-11-23, 2026-11-24, 2026-11-25
- Closed trades 14, winners 7, P&L $-2,040.73, average R -0.18
- Skill pack decisions: time machine (76), news (8)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
