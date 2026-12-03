---
categories:
  - "[[Evolution]]"
updated: "2026-12-03"
tags:
  - "evolution"
  - "dashboard"
  - "audit"
---

# 06 - False Intelligence Audit

| Safeguard | How | Result |
|---|---|---|
| Look-ahead prevention | Decisions at the close of day t earn day t+1; indicators use data up to t; a test changes all prices after a date and checks nothing before it changes | test passes |
| Walk-forward | Parents are chosen on their past only; children trade only after birth | built in |
| Untouched evaluation data | Nothing bred after 2016; candidates frozen on 2016-12-30 using data before it; 2017 onward only measures them | 20 candidates |
| Multiple testing | Benjamini-Hochberg at 10% false discoveries, then a deflated Sharpe ratio counting all 16,313 bots ever tried | 2338 significant, 0 above 95% |
| Luck control group | 2,000 random traders (no information) put through the same candidate test | 0 passed (0%); 32% looked significant before correction |
| Overfitting | Does a high score predict the next two years? Rank correlation per census | 0.29, -0.17, 0.36, 0.53, 0.04, 0.41, 0.39, 0.57, 0.43, 0.63, 0.49, 0.42, 0.51 |
| Monte Carlo | 5,000 ten-year paths from 12-month blocks of the diversified candidates' pre-2017 returns | 0% chance of losing money |
| Realistic costs | Spread and slippage by asset class (1-4 bp), $1 commission per asset traded, 1% a year to short, T-bill + 1% to borrow, monthly operating expenses | median $338 a month |
| Reproducibility | Fixed random seed, checkpoint after every census, resume tested including a crash right after a census ([[A checkpoint must be saved after the step it records]]) | tests pass; a second seed agrees ([[10 - Robustness]]) |
| Survivorship bias | Every dead bot is kept and counted | the asset list itself is funds that still exist today (a known bias, see limitations) |

## The sealed test (2017 onward)

20 candidates chosen with data up to 2016-12-30. From 2016-12-30 to 2026-12-01: 20 survived, 20 made money, median +5.6% a year (they had +11.6% before), median Sharpe 0.31. The S&P 500 fund made +14.4% a year (+13.8% after the same expenses): 1 candidates beat it before costs were matched, 2 beat it after.

A diversified set of 10 low-correlation candidates (chosen before 2017; average correlation 0.53): before 2017 +13.1% a year, Sharpe 1.22; 2017 onward +6.9% a year, Sharpe 0.47.

Near-duplicates among candidates (monthly correlation above 0.9 with another candidate): 9.

| Bot | Species | Before 2017 | 2017 onward | Sharpe after | Worst fall after |
|---|---|---|---|---|---|
| [[BOT-00784]] | Momentum traders | +14.8% | +14.4% | 0.88 | -17.9% |
| [[BOT-07277]] | Technical analysts | +11.7% | +10.7% | 0.80 | -12.3% |
| [[BOT-10420]] | Momentum traders | +13.8% | +11.9% | 0.72 | -15.6% |
| [[BOT-00484]] | Growth investors | +17.2% | +18.1% | 0.70 | -37.0% |
| [[BOT-09866]] | Live long-term rule (CORE) on proxy funds | +9.8% | +9.7% | 0.68 | -15.4% |
| [[BOT-00403]] | Growth investors | +15.4% | +11.7% | 0.67 | -16.3% |
| [[BOT-15766]] | Dividend investors | +9.3% | +10.1% | 0.61 | -20.4% |
| [[BOT-15461]] | Multi-factor investors | +11.0% | +9.0% | 0.52 | -22.8% |
| [[BOT-09986]] | Live long-term rule (CORE) on proxy funds | +11.0% | +6.8% | 0.39 | -27.1% |
| [[BOT-09966]] | Live long-term rule (CORE) on proxy funds | +10.4% | +6.5% | 0.38 | -26.9% |
| [[BOT-04053]] | Healthcare specialists | +9.7% | +4.1% | 0.23 | -15.2% |
| [[BOT-03943]] | Healthcare specialists | +12.4% | +4.5% | 0.23 | -26.9% |
| [[BOT-00628]] | Momentum traders | +13.5% | +4.6% | 0.23 | -20.5% |
| [[BOT-04020]] | Healthcare specialists | +10.5% | +3.3% | 0.14 | -15.1% |
| [[BOT-00641]] | Momentum traders | +11.4% | +2.2% | 0.03 | -31.6% |
| [[BOT-03952]] | Healthcare specialists | +11.7% | +1.8% | 0.00 | -24.6% |
| [[BOT-11993]] | MACD traders | +12.8% | +1.1% | -0.03 | -29.2% |
| [[BOT-04195]] | Healthcare specialists | +12.3% | +1.5% | -0.08 | -22.5% |
| [[BOT-04199]] | Healthcare specialists | +11.6% | +0.5% | -0.15 | -23.5% |
| [[BOT-04179]] | Healthcare specialists | +11.5% | +0.0% | -0.18 | -33.2% |

## Limitations

- Assets are 33 funds, futures and currencies that still exist; funds that closed are missing (asset survivorship bias). Sector and style mutual funds stand in for ETFs before ETFs existed.
- Earnings, news and fundamental species are not simulated: there is no point-in-time data for them here. Value and sentiment are price and VIX proxies.
- Currency bots earn spot moves only (no interest carry); gold uses front-month futures prices; mutual funds are traded at their daily close as if they were ETFs.
- Daily closes only: no intraday prices, no order book, market impact is not modelled beyond the cost per unit traded (all bots are small).
- Checked against a second random seed and a 100,000-bot run: see [[10 - Robustness]].

Related: [[05 - Research Findings]] · [[00 - Survival Dashboard]] · [[A rule picked from many tests will do worse live]]
