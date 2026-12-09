---
type: research
categories:
  - "[[Research]]"
  - "[[Decisions]]"
updated: 2026-12-09
sources:
  - tools/gh_strategies/PREREG.md
  - tools/gh_strategies/SOURCES.md
  - state/gh_strategies/results.json
  - data/gh_strategies/prices.csv
tags:
  - trading-bot
  - research
  - github-strategies
---

# 26 - GitHub Strategies Check

The owner's ask on 9 Dec 2026: "find a strategies on git hub and test them". We took published strategies from two popular open-source repositories and tested them on the years after they were published. The rules, windows, costs and pass lines were written down and pushed before any price was downloaded ([[tools/gh_strategies/PREREG.md|PREREG.md]], commit a3de8c6; the prices arrived in a later commit, 77300f7). This was research only. Nothing traded and no bot changed.

> [!warning] Bottom line
> **None of the six new strategies beat holding SPY.** From Sep 2018 to Nov 2025, after costs, SPY made 14.3%/yr. The best of the six made 11.3%/yr (VIX spike) and 10.2%/yr (January Barometer). The other four made between -1.5% and 4.2%/yr. Every rule failed at least four of its five pass lines, so all six are logged **dead** (H-052 to H-057). Most of the famous GitHub strategies (MACD, moving-average crossovers, RSI-2, overnight drift, pre-holiday, turn of the month) were not retested, because the ledger had already killed them or was already testing them.

## Where the strategies came from

| Source | License | Strategies read | New to us |
|---|---|---|---|
| [je-suis-tm/quant-trading](https://github.com/je-suis-tm/quant-trading) ("17+ strategies"), commit 611b73f | Apache-2.0 | 14 | Parabolic SAR, Heikin-Ashi |
| [QuantConnect/Tutorials](https://github.com/QuantConnect/Tutorials) strategy library, commit 4a34189 | Apache-2.0 | about 80 (most need stock, futures, FX or fundamental data) | option-expiry week, January Barometer, VIX spike, lunar cycle |
| [handiko RSI-2](https://github.com/handiko/RSI-2-Stock-Trading-Strategy), [backtesting.py](https://github.com/kernc/backtesting.py) README | none / AGPL | 2 | none (RSI-2 is H-029 and the moving-average crossover is H-027, both dead) |

We downloaded the code into a scratch folder, read it, and copied only the files we used into `tools/gh_strategies/vendor/`, together with their licenses. We ran no install script or notebook. We rewrote the rules in `rules.py`. For the two je-suis-tm rules, a self-test checks the rewrite against the original functions on fixed synthetic bars, and they match exactly. The full screening list, with the reason each strategy was kept or skipped, is in [[tools/gh_strategies/PREREG.md|PREREG.md]].

Reading the code found problems that the repositories' charts do not show. The Shooting Star script looks at the next day's prices before it decides. Every script trades at the close of the very bar that created the signal. Under pandas 3, the scripts' way of setting values silently does nothing. See [[Strategy code from public repositories must be read before its backtest is trusted]].

## How they were judged

- **Test window:** Sep 2018 to Nov 2025. All of these rules were published in 2018, so their authors could not have tuned them on this period. The earlier years are shown only to measure how much each rule faded after publication. Dec 2025 onwards was not touched (the owner's 9 Dec rule). The window overlaps other studies' windows (FB72 and H-051), but none of those studies tested these rules.
- **Fills:** a signal from day t's close is traded at day t+1's open. The sources traded at day t's close, which needs that close before it exists. That version is shown below as a sensitivity.
- **Long only:** where a source shorted, our version holds cash instead. Costs are 10 bp a side, and double costs are 20 bp. Cash earns the T-bill rate.
- **Pass lines (all five needed):** (1) higher CAGR than SPY; (2) higher Sharpe than SPY with a bootstrap p-value that survives Holm's correction for 6 tests; (3) worst fall no deeper than 25%; (4) still beats SPY at double costs; (5) beats SPY in both halves of the window.

## Results, Sep 2018 - Nov 2025 (after costs)

Benchmarks: **SPY 14.3%/yr, Sharpe 0.66, worst fall -32.0%**; VTI 13.6%/yr, Sharpe 0.61, -33.9%; EEM 5.8%/yr, Sharpe 0.25, -40.3%.

| | Strategy | Source | CAGR | Sharpe | Worst fall | Time invested | CAGR at double costs | p (Sharpe > SPY) | CAGR before publication | Pass lines | Ledger |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | Parabolic SAR | je-suis-tm | 4.2% | 0.19 | -28.4% | 61% | 1.0% | 0.92 | -2.0% | 0 of 5 | [[H-052]] dead |
| G2 | Heikin-Ashi | je-suis-tm | 2.8% | 0.07 | -28.8% | 19% | 1.3% | 0.99 | 5.1% | 0 of 5 | [[H-053]] dead |
| G3 | Option-expiry week | QuantConnect | 1.0% | -0.18 | -20.3% | 19% | -1.4% | 0.98 | 4.7% | 1 of 5 | [[H-054]] dead |
| G4 | January Barometer | QuantConnect | 10.2% | 0.64 | -19.8% | 62% | 10.1% | 0.53 | 7.5% | 1 of 5 | [[H-055]] dead |
| G5 | VIX spike | QuantConnect | 11.3% | 0.54 | -29.2% | 78% | 11.3% | 0.84 | 7.1% | 0 of 5 | [[H-056]] dead |
| G6 | Lunar cycle (EEM) | QuantConnect | -1.5% | -0.22 | -22.9% | 51% | -3.9% | 0.99 | 7.0% | 1 of 5 | [[H-057]] dead |

Before publication (1993 to Aug 2018; EEM from 2003), SPY made 9.7%/yr. The only line any rule passed was the worst-fall limit: G3, G4 and G6 stayed within 25%. They did so by sitting in cash for long stretches, and they earned much less for it.

- **Fading after publication:** option-expiry week fell from 4.7% to 1.0%/yr, the lunar cycle from 7.0% to -1.5%, and Heikin-Ashi from 5.1% to 2.8%. Parabolic SAR lost money even before publication (-2.0%/yr).
- **Halves:** no rule beat SPY in either half (SPY made 15.7% and 13.3%). The January Barometer's 18.8%/yr in Apr 2022 - Nov 2025 came after only 2.2%/yr in Sep 2018 - Mar 2022. It sat in cash from February to December in 2020, 2021 and 2022, because each of those Januaries fell.
- **Trading at the signal's own close** (the sources' timing, which needs the close before it exists) changes little: SAR 5.5%, Heikin-Ashi 2.2%, VIX spike 11.8%/yr.
- **Option-expiry week on OEF** (the source's own fund) made 2.1%/yr.
- **January Barometer, read with care:** its Sharpe ratio (0.64) almost matched SPY's (0.66), and its worst fall was 19.8% against 32.0%. But this rests on about seven yearly decisions. It is one of six tests and failed four of its five lines. It is not a candidate, and per the owner's 9 Dec rule no new rule may be picked from these years.

> [!note] Multiple testing
> Six rules were tested, each once with its source's parameters. None was tuned. The smallest p-value was 0.53, far above the Holm threshold of 0.0083, so no correction could change any verdict.

## What this means

The popular open-source strategy repositories mostly hold textbook rules, and this repo has already tested and killed most of them. The six rules that were new failed on fresh years as well. None of them should be added to a bot, and nothing needs the owner's decision. If more open-source strategies are wanted, the next places to look are cross-sectional stock factors with point-in-time data (FB69/FB70) rather than single-ETF chart rules.

## Reproduce

```bash
python -m tools.gh_strategies run      # rewrites state/gh_strategies/results.json from data/gh_strategies/prices.csv
python -m unittest tests.test_gh_strategies
```

Prices come from the workflow *GitHub strategies data* (`.github/workflows/gh_strategies.yml`). Related: [[24 - Strategy Search]], [[A rule picked from many tests will do worse live]], [[Published calendar effects in SPY are too weak to beat holding it]].
