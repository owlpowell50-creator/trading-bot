---
categories:
  - "[[Evolution]]"
updated: "2026-12-02"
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
| Multiple testing | Benjamini-Hochberg at 10% false discoveries, then a deflated Sharpe ratio counting all 16,391 bots ever tried | 2700 significant, 0 above 95% |
| Luck control group | 2,000 random traders (no information) put through the same candidate test | 0 passed (0%); 32% looked significant before correction |
| Overfitting | Does a high score predict the next two years? Rank correlation per census | 0.32, -0.20, 0.35, 0.51, -0.04, 0.44, 0.40, 0.60, 0.49, 0.66, 0.53, 0.39, 0.55 |
| Monte Carlo | 5,000 ten-year paths from 12-month blocks of the diversified candidates' pre-2017 returns | 0% chance of losing money |
| Realistic costs | Spread and slippage by asset class (1-4 bp), $1 commission per asset traded, 1% a year to short, T-bill + 1% to borrow, monthly operating expenses | median $328 a month |
| Reproducibility | Fixed random seed, checkpoint after every census, resume tested including a crash right after a census ([[A checkpoint must be saved after the step it records]]) | tests pass; a second seed agrees ([[10 - Robustness]]) |
| Survivorship bias | Every dead bot is kept and counted | the asset list itself is funds that still exist today (a known bias, see limitations) |

## The sealed test (2017 onward)

20 candidates chosen with data up to 2016-12-30. From 2016-12-30 to 2026-12-01: 20 survived, 20 made money, median +6.5% a year (they had +12.2% before), median Sharpe 0.36. The S&P 500 fund made +14.4% a year (+13.9% after the same expenses): 1 candidates beat it before costs were matched, 1 beat it after.

A diversified set of 10 low-correlation candidates (chosen before 2017; average correlation 0.53): before 2017 +12.8% a year, Sharpe 1.32; 2017 onward +7.0% a year, Sharpe 0.52.

Near-duplicates among candidates (monthly correlation above 0.9 with another candidate): 7.

| Bot | Species | Before 2017 | 2017 onward | Sharpe after | Worst fall after |
|---|---|---|---|---|---|
| [[BOT-15504]] | Momentum traders | +15.1% | +17.9% | 0.85 | -17.1% |
| [[BOT-15548]] | Multi-factor investors | +14.4% | +13.3% | 0.73 | -20.4% |
| [[BOT-01481]] | Quantitative traders | +13.8% | +11.1% | 0.65 | -19.9% |
| [[BOT-00987]] | Momentum traders | +15.8% | +12.7% | 0.64 | -24.4% |
| [[BOT-00496]] | Growth investors | +13.4% | +10.3% | 0.59 | -18.9% |
| [[BOT-15547]] | Multi-factor investors | +10.5% | +9.0% | 0.56 | -17.0% |
| [[BOT-01406]] | Quantitative traders | +12.1% | +8.4% | 0.53 | -20.9% |
| [[BOT-01348]] | Quantitative traders | +11.0% | +6.5% | 0.43 | -16.2% |
| [[BOT-01064]] | Momentum traders | +14.5% | +7.9% | 0.43 | -24.1% |
| [[BOT-04880]] | Healthcare specialists | +13.5% | +6.6% | 0.38 | -19.0% |
| [[BOT-00969]] | Momentum traders | +15.3% | +6.6% | 0.35 | -20.7% |
| [[BOT-04864]] | Healthcare specialists | +11.8% | +4.8% | 0.27 | -22.6% |
| [[BOT-05176]] | Healthcare specialists | +12.2% | +4.9% | 0.26 | -25.3% |
| [[BOT-05085]] | Healthcare specialists | +12.3% | +3.8% | 0.17 | -23.0% |
| [[BOT-09050]] | Technical analysts | +11.2% | +3.0% | 0.10 | -17.9% |
| [[BOT-04878]] | Healthcare specialists | +11.6% | +1.9% | -0.00 | -17.7% |
| [[BOT-13927]] | Healthcare specialists | +9.7% | +1.4% | -0.06 | -21.3% |
| [[BOT-05171]] | Healthcare specialists | +11.8% | +1.2% | -0.10 | -19.3% |
| [[BOT-04980]] | Healthcare specialists | +10.5% | +1.1% | -0.10 | -24.9% |
| [[BOT-15532]] | Healthcare specialists | +10.1% | +0.7% | -0.16 | -24.7% |

## Limitations

- Assets are 33 funds, futures and currencies that still exist; funds that closed are missing (asset survivorship bias). Sector and style mutual funds stand in for ETFs before ETFs existed.
- Earnings, news and fundamental species are not simulated: there is no point-in-time data for them here. Value and sentiment are price and VIX proxies.
- Currency bots earn spot moves only (no interest carry); gold uses front-month futures prices; mutual funds are traded at their daily close as if they were ETFs.
- Daily closes only: no intraday prices, no order book, market impact is not modelled beyond the cost per unit traded (all bots are small).
- Checked against a second random seed and a 100,000-bot run: see [[10 - Robustness]].

Related: [[05 - Research Findings]] · [[00 - Survival Dashboard]] · [[A rule picked from many tests will do worse live]]
