---
type: research
categories:
  - "[[Research]]"
  - "[[Decisions]]"
updated: 2026-12-05
sources:
  - state/evolution.json
  - state/evolution_robustness.json
  - state/daytrade_ecosystem.json
  - state/daytrade_kernels.json
tags:
  - trading-bot
  - research
  - picks
---

# 21 - Best Strategies

The owner's request on 3 Dec 2026: keep testing day-trading and long-term strategies in the survival ecosystem, add wash-sale, Rip Van Winkle, RSI, Stochastic and MACD strategies, and pick the best three of each, the two live bots included.

> [!warning] What "best" means here
> Every pick comes from a rule written before the results were seen: at each yearly (day trading) or two-yearly (long-term) census, take each family's 10 best bots on the data up to that day, hold them to the next census, and rank the families by the Sharpe ratio of that out-of-sample track. A family must beat cash and never fall 50%. Each ecosystem was run twice (seeds 7 and 11). **No family clears the deflated Sharpe bar of 95%**, so these are the best candidates found, not proven edges. They go into the hypothesis ledger as *testing*; only the owner adopts a rule.

> [!warning] Corrected 5 Dec 2026: what the later tests changed
> - **Some day-trading readings below were wrong.** On 4 Dec, Financial Brain 40.0 re-ran every day-trading family with a selection rule written before the test (each family's 10 best setting x symbol combinations on earlier data, re-picked every year; same 5-minute bars and costs). RSI came out best (Sharpe 0.44), breakout with trend 0.43, the ORB pair family 0.37. So "RSI loses money as a day trade" and "no other family beat cash" do not hold as stated. None of them passed either: each loses money or about breaks even at double costs, and the best luck-adjusted (deflated) Sharpe is 0.26 against a 0.95 bar. The honest reading: no day-trading family has a proven edge in either direction ([[00 - Financial Brain 40.0 Strategy Optimization]]).
> - **Statistical arbitrage (intraday pairs), tested 5 Dec: dead** ([[H-039]]): Sharpe -0.68 for ETF pairs, -0.53 for stock pairs, -0.54 for all pairs, out of sample 2017-2026, after costs.
> - **The live rules no longer place orders.** From the 7 Dec sessions both paper bots run the owner's cash / no-trade policy; the CORE rotation, the ORB pair rule and the skill pack keep running as experiments that place no orders.
> - **The long-term picks stand.** The 4 Dec re-test gave the same order (technology 0.63, the live rule's family 0.61, momentum 0.61, growth 0.60), with luck-adjusted confidence of 87% and 86% for the first two: below the 95% bar.

## Long-term: the three picks

Walk-forward tracks over 1999-2026 (336 months, out of sample), before tax. Benchmark: the S&P 500 fund held throughout, paying the same running costs: 7.2% a year, Sharpe 0.41, worst fall -52%; over the sealed decade 2017-2026, 13.9% a year with Sharpe 0.77.

| # | Strategy | Sharpe (seed 7 / 11) | Annual return | Worst fall | 2017-2026 return | After tax: Sharpe, return |
|---|---|---|---|---|---|---|
| 1 | [[Technology specialists]]: the tech sector fund while it is above its long-term average, else Treasuries | 0.63 / 0.60 | +9.2% | -21.5% | +15.3% | 0.37, +6.1% |
| 2 | **Live long-term bot** ([[Live long-term rule (CORE) on proxy funds\|CORE family]]) | 0.61 / 0.60 | +7.9% | -16.9% | +7.8% | 0.35, +5.2% |
| 3 | [[Growth investors]]: momentum among growth funds (Nasdaq-100, tech, semiconductors, growth index) | 0.60 / 0.58 | +9.2% | -29.4% | +13.9% | 0.33, +5.7% |

- **The order is a near-tie.** Technology and the live CORE rule are in the top three in both seeds, before and after tax. The third place is a coin flip between Growth (0.60 / 0.58) and [[Momentum traders]] (0.61 / 0.51); Growth wins on the average of the two seeds and also makes the after-tax top three in seed 7, while [[Semiconductor specialists]] take it after tax in seed 11.
- **The live bot holds up.** Its family is second in both seeds with the smallest worst fall of the three (-16.9%). The live rule's own backtest, measured over the same months, shows Sharpe 0.83 (0.68 paying the ecosystem's running costs), but that rule was chosen on this history, so it is a reference, not a pick.
- **But it trailed the S&P 500 in the sealed decade**: +7.8% a year against +13.9%. Its edge is the smaller falls (-16.9% against -52% for the S&P fund since 1999), not more return in a strong US market.
- **Taxes cut every active family by 2-3 points a year** (29% on short-term gains, 20% long-term, wash-sale rule). Only the passive and tax-aware species keep most of their return.

### How the five requested strategies did (long-term)

| Strategy | Family rank (of 34) | Sharpe (seed 7 / 11) | Annual return | Worst fall | Verdict |
|---|---|---|---|---|---|
| [[MACD traders]] | 11 | 0.46 / 0.43 | +6.4% | -17.5% | Steady but below the live rule; no reason to switch |
| [[Stochastic traders]] | 24 | 0.27 / 0.36 | +3.9% | -26.0% | Dead: well below the benchmark |
| [[RSI traders]] | 27 | 0.20 / 0.17 | +3.1% | -26.3% | Dead; after tax it earns 0.9% a year, less than cash |
| [[Rip Van Winkle investors (buy and sleep)\|Rip Van Winkle (buy and sleep)]] | 28 | 0.16 / 0.19 | +3.2% | -42.4% | Dead as picked here: a random fixed mix, slept on, did worse than simply holding the S&P 500 |
| [[Tax-loss harvesters (wash-sale aware)\|Wash-sale-aware tax-loss harvester]] | 20 (7 after tax) | 0.34 / 0.34 | +6.0% | -55.7% | Fails the 50% worst-fall rule. The most tax-efficient species: median 6.2% a year before tax and 5.6% after (only 0.6 points lost to tax, against 2-3 points for the active families), and no wash-sale losses |

## Day trading: the three picks

Walk-forward tracks over 2017-2026 (120 months, out of sample; 2023-2026 sealed), before tax, from 46,673 simulated day-trading bots on real 5-minute bars ([[12 - Day-Trading Ecosystem]]). Cash earned 2.4% a year over the same months and the S&P 500 fund 14.4%: no day-trading strategy came close to simply holding it.

| # | Strategy | Sharpe | Annual return | Worst fall | 2023-2026 | After tax |
|---|---|---|---|---|---|---|
| 1 | **Live ORB pair rule** (SPY and QQQ break out together, with the 20-day trend, 3x target), replayed exactly. *In-sample: chosen on this history; on 4 Dec it failed 3 of 11 independent risk-review checks* | 0.67 | +7.8% | -7.5% | Sharpe 0.64, +10.0% | Sharpe 0.43, +6.0% |
| 2 | ORB pair family: the same idea with other targets, trend settings and sizes, picked walk-forward | 0.22 / 0.07 (seeds 7 / 11); 0.37 in the 4 Dec re-test | +4.3% (re-test +2.4%) | -35.8% (re-test -22.1%) | Sharpe 0.79 | loses to cash |
| 3 | *Corrected 5 Dec:* RSI, re-picked yearly in the 4 Dec re-test (in this ecosystem no other family beat cash in both seeds, and the evolved RSI bots lost) | 0.44 | +2.7% | -13.2% | — | loses money at double costs (Sharpe -0.19) |

- **The live ORB pair rule is the only day-trading strategy with a positive record**, and it is in-sample: it was chosen from 57 variants on this same history (its honest expectation, deflated for that search, is about +0.03R a trade instead of the backtest's +0.08R; see [[19 - Scoreboard]]). Its first half (2016-2020) was flat (+0.002R a trade over 1,045 trades); the gains came from 2021 on.
- **After tax, no ecosystem family beat cash.** Day-trading gains are all short-term (29%). The live ORB pair rule keeps about 6.0% of its 7.8% a year.
- **The requested indicators as day trades:** in this ecosystem RSI, Stochastic and MACD all lost (Sharpe -0.17 / -1.10, -1.35 / -0.54 and -1.74 / -1.86; random entries -1.76 / -1.51). The 4 Dec re-test confirmed Stochastic (-0.56) and MACD (-1.29) but not RSI: picked as each year's 10 best setting x symbol combinations, RSI made Sharpe 0.44 out of sample, though it loses money at double costs and its luck-adjusted Sharpe is 0.26. Not an edge either way.
- **The live skill pack's mechanical core loses money on history.** Replayed exactly on 30 stocks without its news filter and time machine (which cannot be replayed): 8,110 trades at -0.054R each after costs, Sharpe -0.92, -15.4% a year at live size, worst fall -84.5%. Run every signal together with the ORB pair, the live day trader would have lost about 8.8% a year since 2017. In the live account the time machine skips most of its signals, so its real effect is unknown, but nothing on history supports the core. *Decision for the owner*; no agent changes live rules.
- **Wash sales:** without a wash-sale habit the median day-trading bot had about $16,000 of losses pushed into a later tax year. Skipping a symbol for 30 days after a December loss avoids that; skipping it after every loss helped losing strategies only because they then traded less.

## 5-rule cards

Each strategy in five lines: what it trades, when it gets in, when it gets out, how big, and when it stays out ([[22 - Video Checklist]]).

### Live long-term bot (CORE) — paper orders until 4 Dec; an experiment without orders from 7 Dec, [[H-008]]

1. **Trades:** 7 ETFs: US stocks (VOO), international (IEFA), 7-10-year Treasuries (IEF), 20+-year Treasuries (TLT), real estate (VNQ), gold (GLDM), commodities (PDBC); spare cash in T-bills (SGOV).
2. **Gets in:** at each month-end, ranks the seven by the average of their 3-, 6- and 12-month returns and keeps the top three that beat T-bills.
3. **Gets out:** whatever drops out of the top three, or below T-bills, at the next month-end; a 10% no-trade band skips small changes.
4. **Size:** inverse-volatility weights scaled to at most 22.3% yearly volatility; at most 80% in one ETF; the rest in T-bills; no order under $200.
5. **Stays out:** halts at a 25% drawdown until the owner resumes; skips a rebalance on stale or failed price data; the owner's off switch. Paper equity understates it by the fund payouts Alpaca's paper account never credits ([[A paper account that skips dividends understates a fund strategy]]).

### Technology specialists — pick, [[H-025]] *testing*

1. **Trades:** a technology-sector fund (FSPTX in the test; XLK or VGT are today's ETF equivalents) and intermediate Treasuries.
2. **Gets in:** holds technology while its price is above its 250-day average or less than about 3% below it (six of the ten picked bots; the others use 20-200 days); two of the ten also require technology to have beaten the S&P 500 over 6 months.
3. **Gets out:** below that line it switches to intermediate Treasuries.
4. **Size:** one fund at a time, with 50-100% of the money in it depending on the bot, the rest in cash; no leverage.
5. **Stays out:** checks weekly or monthly only; three of the ten also cut to cash after a 34-39% fall.

### Growth investors — pick, [[H-026]] *testing*

1. **Trades:** growth funds: Nasdaq-100, technology, semiconductors, the growth index and a few sector funds.
2. **Gets in:** ranks them by their return over about 9 months (6-18 months across the picked bots) and holds the top 1-3, only while their return is positive (most bots).
3. **Gets out:** at the next check when a fund leaves the top or turns negative.
4. **Size:** equal weights, 40-100% in one fund depending on the bot, the rest in cash.
5. **Stays out:** checks weekly to quarterly; when nothing is rising it sits in cash.

### Live ORB pair rule — paper orders until 4 Dec; an experiment without orders from 7 Dec, [[H-006]]

1. **Trades:** SPY and QQQ, intraday only.
2. **Gets in:** both close a 5-minute bar outside their 09:30-09:45 range on the same side, and each is on that side of its 20-day average.
3. **Gets out:** stop at the far side of the opening range; target 3x the range height; anything still open is closed at 15:55.
4. **Size:** $500 risk (0.5% of $100,000) on the first trade, half on a second same-direction trade, at most 2x the account; $5,000 a day across all day trades.
5. **Stays out:** no new trades after 15:00; the kill switch (2% daily loss, 8% drawdown, 1% per order); 10% below both bots' combined peak; half risk on longs when the long-term bot holds over 20% US stocks; no order on data more than 8 minutes old; the off switch.

### Live skill pack — paper orders until 4 Dec; an experiment without orders from 7 Dec; core not supported by history ([[H-033]], [[H-007]])

1. **Trades:** 30 large US stocks, long only.
2. **Gets in:** a 5-minute close above the 09:30-09:45 high between 09:50 and 10:45, if the news check is clear and the time machine (past look-alike setups) does not lean toward the stop.
3. **Gets out:** stop at the middle of the opening range, target 2R, flat by 15:55.
4. **Size:** $500 risk, at most 1x the account, at most 3 trades a day.
5. **Stays out:** the same kill switch, combined limit, fresh-data rule and off switch as the ORB pair.

### ORB pair family (other settings) — runner-up, [[H-035]] *dead*

1. **Trades:** SPY and QQQ, intraday.
2. **Gets in:** same pair confirmation as the live rule; the trend filter is on or off depending on the bot.
3. **Gets out:** stop at the far side of the range; target 1.5x, 3x or none (exit at 15:55).
4. **Size:** fixed notional, 0.5x-4x the account split across the two ETFs (not risk-based like the live rule).
5. **Stays out:** depending on the bot, a 5-day pause after a 2% losing day, or a permanent stop at 2% a day / 8% drawdown.

## Logged in the hypothesis ledger

- *Testing* (candidates, not adopted): [[H-025]] technology trend timing, [[H-026]] growth-fund momentum.
- *Dead*: long-term [[H-027]] MACD, [[H-028]] stochastic, [[H-029]] RSI, [[H-030]] Rip Van Winkle, [[H-031]] wash-sale-aware tax-loss harvesting; day trading [[H-032]] intraday RSI, stochastic and MACD, [[H-033]] the skill pack's mechanical core, [[H-034]] other intraday families, [[H-035]] other ORB pair settings, [[H-036]] wash-sale habits.
- *Dead* (5 Dec): [[H-039]] intraday pairs trading (statistical arbitrage).
- Unchanged in the ledger: the live rules [[H-006]] (ORB pair) and [[H-008]] (CORE) stay *alive*; [[H-007]] (the skill pack's time machine) stays *testing*. Since the owner's 4 Dec cash / no-trade policy they run only as experiments, from the 7 Dec sessions.

## Limits

- Long-term funds are mutual-fund and index proxies back to 1995; day-trading stocks are today's large companies (survivorship favours buying them before 2020).
- Day-trading kernels add each symbol's day separately; shared buying power and order of fills inside a bot are not modelled. Costs: 2 bp a round trip on ETFs, 4 bp on stocks, no borrow fees.
- Taxes are a model: US federal rates of 29% short-term and 20% long-term, $3,000 a year of net losses against salary, the forward wash-sale window only, no state tax, no Section 475 election.
- Two seeds agree on the leaders but not on every place; the day-trading families below the ORB pair change order between seeds.

Related: [[11 - Family Ranking]] · [[12 - Day-Trading Ecosystem]] · [[10 - Robustness]] · [[17 - Day Trader Research]] · [[18 - Long-Term Research]] · [[A rule picked from many tests will do worse live]]
