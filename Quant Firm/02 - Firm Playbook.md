---
categories:
  - "[[Bot docs]]"
tags: [firm, playbook]
---
# Firm Playbook

> [!info] Rules, not expertise
> Each rule names where it comes from and has a check the code runs on every
> paper fill. Mode: **SHADOW** (scores and logs; the bots' order path is unchanged). Account limits come from
> `bot/killswitch.py`: 2% daily loss, 8% drawdown, 1% risk per order.

| # | Rule | Source | Why |
|---|---|---|---|
| P1 | Risk at most 1% of equity per trade | Turtle Traders (Faith, 2007); Van Tharp position sizing | Survival first: a string of 20 losses at 1% costs about 18%, not ruin. |
| P2 | Know the exit before the entry | Turtle rules; Seykota; every systematic trend school | A trade without a stop or exit rule has unlimited intended risk. |
| P3 | Buy only in an uptrend (price above its 200-day average) | Faber (2007) timing model; Dow theory lineage | Trend filters historically cut the deepest drawdowns, at the cost of whipsaws. |
| P4 | Never add to a losing position | Livermore; Turtle pyramiding only into profits | Averaging down concentrates risk exactly when the market says you are wrong. |
| P5 | No single holding above 25% of equity | Diversification (Markowitz); prop-desk concentration limits | One position should not be able to end the firm. |
| P6 | Total open risk (heat) at most 6% of equity | Turtle unit limits; portfolio heat (Tharp) | Correlated positions fail together; cap the sum, not just each one. |
| P7 | No new risk past the kill-switch limits (2% day, 8% drawdown) | bot/killswitch.py; prop-firm loss limits | The firm's hard stop. Mandatory; never loosened. |
| P8 | Cool off 5 trading days after a kill-switch event | Prop-desk practice after a max-loss day | Stops revenge trading; forces a review before risk returns. |
| P9 | No leverage, no shorting: buys paid from cash | Cash-account discipline | Paper results must be reachable with the money the firm actually has. |
| P10 | Trade only strategies that passed the gate or the owner approved as a trial | Pre-registration (research practice) | Stops a backtest-only idea from reaching the account. |
| P11 | Orders only while the market is open | Execution practice | Off-hours orders fill at stale or gapped prices. |
| P12 | Only instruments on the approved list | Liquidity and operational risk control | Thin or unknown instruments break sizing and stops. |
| P13 | Trade in the last 30 minutes before the close | Closing-auction liquidity; backtests use closing prices | Spreads are tightest and fills land near the price the research assumed. |
| P14 | Rebalance about monthly, not more often | Cost control (Novy-Marx & Velikov 2016, trading costs of anomalies) | Turnover is the silent tax: most paper edges die from costs, not from bad ideas. |
| P15 | Liquid instruments only (big ETFs, or stocks trading over $50M a day) | Execution practice; capacity research | Illiquid names cost more to trade than the edge is worth. |
| P16 | Size by volatility: no position above 1.5x the average position's risk | Risk parity (Qian); Turtle unit sizing | Equal money is not equal risk; a volatile asset should get less of it. |

P13 to P16 score fills from 2026-12-10; earlier fills were made under the old schedule.
UNKNOWN means the data to check the rule was missing for that trade. It is counted, never treated as a pass.

## Firm-level rules

| # | Rule | Where it is checked |
|---|---|---|
| F1 | Combine strategies that do not move together (monthly return correlation below 0.5) | Grinold & Kahn, breadth; the research desk reports the correlation of every candidate with CORE |
| F2 | Only rules registered before testing, judged on data they never saw, after costs | Pre-registration, hold-out testing and the deflated Sharpe ratio (Bailey & Lopez de Prado) |
| F3 | Stay out of stocks when the market is below its 200-day average (applies to stock strategies) | Faber 2007; same filter as P3, tested as E4 in the stock family |
| F4 | Real money starts small: at most 10% of the planned amount, stepped up only after 3 months inside every limit | Prop-firm scaling practice; the decision stays Oliver's |
