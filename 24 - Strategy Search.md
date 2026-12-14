---
type: research
categories:
  - "[[Research]]"
  - "[[Decisions]]"
updated: 2026-12-09
sources:
  - tools/strategy_search/PREREG.md
  - state/strategy_search/results.json
  - state/strategy_search/trials_A.csv
  - state/strategy_search/trials_B.csv
tags:
  - trading-bot
  - research
  - strategy-search
---

# 24 - Strategy Search

The owner's ask on 9 Dec 2026: "research as many strategies and dont stop until you find the best more profitble one". This note is the answer: 525 strategies tested on two data sets, with the rules for picking the winner written down and pushed before anything was run ([[tools/strategy_search/PREREG.md|PREREG.md]], commits 22e5d0d and 0799421). Research only: nothing traded and no bot changed.

> [!warning] Bottom line
> **No strategy proved it beats simply holding the market.** The pre-registered winner of each data set failed on the years it had not seen, and so did "switch every year to whatever backtested best". The most promising idea that held up out of sample, **small-cap value with a market trend filter**, was found by looking at results afterwards, so it is a candidate for a forward shadow test, not a rule. Its worst fall (-28%) is far beyond the bots' 8% kill switch.

## What was tested

| Set | Data | Trials | Picked on | Judged on | Benchmark there |
|---|---|---|---|---|---|
| A: long US history | Ken French data library (monthly 1949-2016): US market, 12 industries, 18 size-value and size-momentum portfolios, the momentum, value and size factors | 290 | 1954-1989 | 1990-2016 | US market 9.4%/yr, worst fall -50% |
| B: tradable funds | 23 Vanguard and Fidelity funds already in `data/universe.csv` | 233 | 1988-2005 | 2006-2016 | S&P 500 fund 7.6%/yr, worst fall -51% |
| Round 2 | walk-forward picker over each set's trials | 2 | rolling | same | same |

Families: buy and hold, fixed mixes (60/40, permanent portfolio, inverse volatility), market trend filters, dual momentum, cross-asset momentum, industry and sector momentum, style momentum, low volatility, short- and long-term reversal, seasonality (November-April, January), volatility targeting, canary risk-on/off, factor sleeves, factor momentum, leverage, trend filters on every holding, combinations, and the ledger's own CORE ([[H-008]]), technology trend ([[H-025]]) and growth momentum ([[H-026]]). Costs: 10 bp a side on every trade, plus a yearly drag for the turnover inside each portfolio; every holdout number was also re-run at double costs.

The windows avoid what earlier work used up: FB72 used 2017-2020 and Jul 2021-May 2024, and the owner's 9 Dec rule keeps Dec 2025-Dec 2026 for replay only. Set B's 2006-2016 holdout overlaps the survival ecosystem's 1999-2026 run on the same funds, so set A's holdout carries more weight.

## Results

### The pre-registered picks (best return with a worst fall within 25%)

| | Pick | Picking years | Unseen years | Beta | Deflated Sharpe | Pass lines met |
|---|---|---|---|---|---|---|
| A | Top 4 of 12 industries by last month's return, if above T-bills | 13.5%/yr, worst fall -19.7% | **7.8%/yr** vs 9.4%, worst fall -33.5% | 0.62 | 0.94 | 0 of 5 |
| B | Top 3 of 11 sector funds by 9-month return | 20.5%/yr, worst fall -20.9% | **7.1%/yr** vs 7.6%, worst fall -50.6% | 0.98 | 0.88 | 0 of 5 |
| Round 2, A | Each December, switch to the trial with the best 10-year record | 16.9%/yr | **8.1%/yr** vs 9.4%, worst fall -42% | 0.66 | 0.83 | 0 of 5 |
| Round 2, B | same, on the funds | 10.5%/yr | **9.0%/yr** vs 7.6%, worst fall -21% (p = 0.38) | 0.36 | 0.25 | 3 of 5 |

- **Ranking by past return did not carry forward for funds.** The rank correlation between a trial's return in 1988-2005 and in 2006-2016 was 0.07: close to none. In the long US history it was 0.72, but mostly because riskier portfolios (small caps) stayed riskier and earned more in both halves.
- **Luck check across all trials (White's reality check):** in set A the chance that no trial truly beat the market in 1954-1989 was 1.4% (the momentum factor sleeve did); in set B it was 11%, so the funds showed no significant winner at all.
- **Effective number of independent tries:** about 83 in set A and 104 in set B (trials are correlated). The deflated Sharpe ratio used all of them.

### What held up out of sample (found afterwards, so weaker evidence)

The highest-Sharpe trials of set A (shown in the plan but not the pick) all beat the market in 1990-2016:

| Strategy | 1954-1989 | 1990-2016 | Worst fall 1990-2016 | Beta | p vs market |
|---|---|---|---|---|---|
| Small-cap value while the market is above its 10-month average, else T-bills | 18.0%/yr | **15.2%/yr** | -28.5% | 0.55 | 0.039 |
| Small-cap winners while above their own 10-month average | 20.5%/yr | 15.4%/yr | -28.6% | 0.61 | 0.059 |
| Small-cap value, November to April only | 20.7%/yr | 14.4%/yr | -47.7% | 0.44 | 0.083 |
| Market plus a long-short momentum sleeve (needs shorting) | 21.3%/yr | 14.3%/yr | -58.2% | 0.71 | 0.048 |
| US market, buy and hold | 11.7%/yr | 9.4%/yr | -50.5% | 1.00 | |

After correcting for the handful of results looked at afterwards, none of these p-values is significant. Two more cautions: the small-cap value portfolio is the smallest fifth of US stocks, much of it hard to trade at size, and its post-2016 record could not be checked here (no small-value fund is in the repo's data).

In set B, the low-drawdown rotations held up in 2006-2016 but not after: the CORE-like rule made 11.3%/yr with a worst fall of -10.9% (S&P fund 7.6%, -51%), then 9.3%/yr in 2017-2025 against 15.1% for the S&P fund. The canary rule (top 3 risky funds while emerging markets and bonds both rise) was similar: 10.8%, then 6.9%.

## Answer to the question

1. **Most profitable proven strategy: none.** After 525 tries and the luck correction, nothing beat buy-and-hold of the US market with confidence on unseen years.
2. **Best candidate for a forward shadow test:** small-cap value with a 10-month market trend filter ([[H-051]], *testing*). It roughly matched the market's return path with half its beta and about half its worst fall in 1990-2016. It needs a tradable version (a small-cap value ETF), a check on 2017-2026 data, and a forward shadow run before anyone considers it, and it does not fit the 8% kill switch.
   *Update 9 Dec 2026:* that check failed (0 of 4 pass lines on the IJS ETF, 2017-2025), and H-051 is now *dead*. See [[25 - Small-Cap Value Check]].
3. **Dead:** the two pre-registered picks and the walk-forward picker ([[H-048]], [[H-049]], [[H-050]]).

Only the owner marks a hypothesis alive or changes what a bot runs.

## How to rerun

```bash
pip install linearmodels   # ships the Ken French data used by set A
python -m tools.strategy_search run
```

Related: [[21 - Best Strategies]], [[A rule picked from many tests will do worse live]], [[A test period can only be used once]].
