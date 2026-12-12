---
categories:
  - "[[Research]]"
type: research-loop
title: "Research Loop"
tags:
  - research-loop
generated: tools/loop/report.py (never edit by hand)
---

# Research Loop (Financial Brain 73.0)

> [!info] Research only. The loop tests ideas from published research and the owner's confirmed rules, writes post-mortems, patches losers as new versions and remembers everything. It proposes; it never trades, never changes a bot or a limit, and never marks an idea alive. Promotion needs Claude 3's and the Auditor's review and the owner's grant.

Updated 2026-12-12T17:14:01Z. Agents online: **6/6**.

| agent | online | detail |
|---|---|---|
| Library | yes | 18 entries, 6 coded |
| Coder | yes | 6 modules import |
| Backtester | yes | prices to 2026-12-09; 0 errors this cycle |
| Critic | yes | 8 post-mortems this cycle |
| Memory | yes | log chain intact, 18 records |
| Risk lock | yes | limits as approved; no stop active |

## Experiment memory

Loop experiments: tested 8, dead 8, survivors 0, inconclusive 0, promoted 0. Whole memory: 240 experiments and ideas from every registry, 258 failure records, 8 post-mortems.

| source | rows | trials |
|---|---|---|
| loop | 8 | 108 |
| ledger | 66 | 87170 |
| evidence | 16 | 108 |
| autopsy | 258 | - |
| yearsim | 10 | 0 |
| fb40 | 5 | 178 |
| fb46 | 1 | 1 |
| titan | 2 | 2 |
| fb70 | 85 | 23 |
| fb71 | 42 | 35 |
| fb64 | 3 | 2 |
| strategy_search | 1 | 523 |
| gh_strategies | 1 | 6 |

## Scoreboard (latest version of each idea, 2007-07 to 2025-11, net of costs)

| idea | v | verdict | CAGR | Sharpe | SPY Sharpe | worst fall | deflated Sharpe (family) | (global) | PBO | surface | holdout Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|---|
| loop:bll_ma | 1 | rejected | 7.1% | 0.63 | 0.54 | -17.8% | 0.835 at 12 | 0.368 at 390 | 0.60 | narrow ridge | 0.98 |
| loop:donchian | 1 | rejected | 4.2% | 0.52 | 0.54 | -15.3% | 0.716 at 12 | 0.226 at 403 | 0.47 | narrow ridge | 0.59 |
| loop:halloween | 1 | rejected | 5.7% | 0.43 | 0.54 | -28.5% | 0.967 at 1 | 0.124 at 405 | - | single point | 0.54 |
| loop:risk_parity | 1 | rejected | 5.5% | 0.57 | 0.54 | -17.7% | 0.828 at 8 | 0.278 at 414 | 0.75 | broad plateau | 0.77 |
| loop:tsmom | 1 | rejected | 5.9% | 0.57 | 0.54 | -20.5% | 0.740 at 15 | 0.309 at 316 | 0.87 | narrow ridge | 0.30 |
| loop:volmanaged | 3 | rejected | 6.1% | 0.64 | 0.54 | -12.5% | 0.647 at 60 | 0.404 at 378 | 0.74 | broad plateau | 0.71 |

Repository-wide trial count used for the deflated Sharpe ratio: 415 (complete). Pass bar: deflated Sharpe at least 0.95 at both counts, plus every other criterion of the evidence bar (tools/evidence).

## Parameter surfaces

![bll_ma v1](charts/bll_ma-v1-surface.svg)
![donchian v1](charts/donchian-v1-surface.svg)
![halloween v1](charts/halloween-v1-surface.svg)
![risk_parity v1](charts/risk_parity-v1-surface.svg)
![tsmom v1](charts/tsmom-v1-surface.svg)
![volmanaged v3](charts/volmanaged-v3-surface.svg)

## Portfolio

No portfolio: 0 surviving strategies; a portfolio needs at least 2.
Benchmarks over the same window: SPY CAGR 10.6%, Sharpe 0.60, worst fall -55.2%; 60/40 CAGR 8.1%, Sharpe 0.75, worst fall -32.6%.

Correlation of daily returns, every tested idea (information only):

| | bll_ma | donchian | halloween | risk_parity | tsmom | volmanaged |
|---|---|---|---|---|---|---|
| bll_ma | 1.00 | 0.38 | 0.40 | 0.43 | 0.45 | 0.71 |
| donchian | 0.38 | 1.00 | 0.20 | 0.73 | 0.72 | 0.33 |
| halloween | 0.40 | 0.20 | 1.00 | 0.43 | 0.14 | 0.31 |
| risk_parity | 0.43 | 0.73 | 0.43 | 1.00 | 0.61 | 0.32 |
| tsmom | 0.45 | 0.72 | 0.14 | 0.61 | 1.00 | 0.43 |
| volmanaged | 0.71 | 0.33 | 0.31 | 0.32 | 0.43 | 1.00 |

## Latest post-mortems

### Volatility-managed stock market exposure v1: what went wrong

- Over the whole track it returned 8.4% a year with a worst fall of -32.2%; the verdict was **rejected**.
- 26 of the 78 trades that ended by 2022-12-31 lost money (an average loss of -5.4% each).
  - SPY bought 2008-09-30, sold 2008-12-31: -21.6%
  - SPY bought 2020-02-28, sold 2020-03-31: -12.5%
  - SPY bought 2022-03-31, sold 2022-04-29: -8.8%
- Regimes where it lost money (and did worse than SPY or SPY rose): bear: lost -2.2% (SPY 3.4%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 15 | 0.4% | 2.2% | 1.8% | 0.223 |
| bought below the 200-day average | 23 | -0.4% | 2.8% | 3.2% | 0.144 |
| bought while the 20-day volatility was above its one-year median | 43 | 0.7% | 3.3% | 2.6% | 0.157 |
| bought after a losing month (21-day return below zero) | 36 | 0.8% | 2.8% | 2.1% | 0.223 |
| bought after a run-up: more than 8% above the 50-day average | 2 | 6.8% | 1.8% | -5.0% | - |
| bought while the US market (SPY) was below its 200-day average | 23 | -0.4% | 2.8% | 3.2% | 0.144 |

**Diagnosis:** the losers share one entry-time trait: bought below the 200-day average. **Patch (v2):** do not hold an ETF while it is below its 200-day average. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v2 rejected; validation Sharpe 0.20 -> 0.27.

### Volatility-managed stock market exposure v2 (patched: below_200d): what went wrong

- Over the whole track it returned 7.7% a year with a worst fall of -17.1%; the verdict was **rejected**.
- 18 of the 43 trades that ended by 2022-12-31 lost money (an average loss of -3.2% each).
  - SPY bought 2018-11-30, sold 2018-12-31: -8.8%
  - SPY bought 2022-03-31, sold 2022-04-29: -8.8%
  - SPY bought 2010-03-31, sold 2010-05-28: -6.5%

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 0 | - | 3.2% | - | - |
| bought while the 20-day volatility was above its one-year median | 18 | 0.7% | 5.0% | 4.3% | 0.086 |
| bought after a losing month (21-day return below zero) | 13 | 1.8% | 3.8% | 2.0% | 0.255 |
| bought after a run-up: more than 8% above the 50-day average | 1 | 1.8% | 3.2% | 1.4% | - |
| bought while the US market (SPY) was below its 200-day average | 0 | - | 3.2% | - | - |

**Diagnosis:** the losers share one entry-time trait: bought while the 20-day volatility was above its one-year median. **Patch (v3):** do not hold an ETF while its 20-day volatility is above its one-year median. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v3 rejected; validation Sharpe 0.27 -> 0.77.

### Time-series momentum across asset classes v1: what went wrong

- Over the whole track it returned 5.9% a year with a worst fall of -20.5%; the verdict was **rejected**.
- 276 of the 651 trades that ended by 2022-12-31 lost money (an average loss of -3.2% each).
  - VNQ bought 2008-09-30, sold 2008-10-31: -31.7%
  - DBC bought 2008-06-30, sold 2008-08-29: -15.7%
  - DBC bought 2011-08-31, sold 2011-09-30: -14.6%

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 65 | 0.7% | 0.8% | 0.1% | 1.0 |
| bought below the 200-day average | 84 | 0.9% | 0.7% | -0.2% | 1.0 |
| bought while the 20-day volatility was above its one-year median | 249 | 0.6% | 0.9% | 0.3% | 1.0 |
| bought after a losing month (21-day return below zero) | 172 | 0.7% | 0.8% | 0.0% | 1.0 |
| bought after a run-up: more than 8% above the 50-day average | 34 | 0.8% | 0.8% | -0.0% | 1.0 |
| bought while the US market (SPY) was below its 200-day average | 100 | 0.6% | 0.8% | 0.2% | 1.0 |

**Diagnosis:** no entry-time trait separates the losing trades from the winners under the fixed rule, so no patch is proposed: a filter chosen anyway would be fitted to noise.

### Volatility-managed stock market exposure v3 (patched: below_200d, high_vol): what went wrong

- Over the whole track it returned 6.1% a year with a worst fall of -12.5%; the verdict was **rejected**.
- 12 of the 31 trades that ended by 2022-12-31 lost money (an average loss of -1.7% each).
  - SPY bought 2019-04-30, sold 2019-05-31: -6.4%
  - SPY bought 2007-08-31, sold 2008-01-31: -6.0%
  - SPY bought 2014-08-29, sold 2014-09-30: -1.4%

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 0 | - | 3.5% | - | - |
| bought after a losing month (21-day return below zero) | 5 | 6.2% | 2.9% | -3.2% | - |
| bought after a run-up: more than 8% above the 50-day average | 0 | - | 3.5% | - | - |
| bought while the US market (SPY) was below its 200-day average | 0 | - | 3.5% | - | - |

**Diagnosis:** no entry-time trait separates the losing trades from the winners under the fixed rule, so no patch is proposed: a filter chosen anyway would be fitted to noise.

### Variable-length moving-average rule v1: what went wrong

- Over the whole track it returned 7.1% a year with a worst fall of -17.8%; the verdict was **rejected**.
- 7 of the 13 trades that ended by 2022-12-31 lost money (an average loss of -4.4% each).
  - SPY bought 2022-02-02, sold 2022-02-23: -7.7%
  - SPY bought 2015-10-28, sold 2016-01-07: -6.6%
  - SPY bought 2018-11-09, sold 2018-11-20: -4.9%
- Regimes where it lost money (and did worse than SPY or SPY rose): bear: lost -3.0% (SPY 3.4%); high volatility: lost -17.6% (SPY -5.4%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 0 | - | 10.3% | - | - |
| bought below the 200-day average | 0 | - | 10.3% | - | - |
| bought while the 20-day volatility was above its one-year median | 11 | 10.5% | 9.0% | -1.5% | - |
| bought after a losing month (21-day return below zero) | 2 | -4.5% | 13.0% | 17.5% | - |
| bought after a run-up: more than 8% above the 50-day average | 1 | 45.4% | 7.4% | -38.0% | - |
| bought while the US market (SPY) was below its 200-day average | 0 | - | 10.3% | - | - |

**Diagnosis:** no entry-time trait separates the losing trades from the winners under the fixed rule, so no patch is proposed: a filter chosen anyway would be fitted to noise.

## What the failures teach (across strategies)

- patch `below_200d`: tried 1, improved the validation years 1, survived 0
- patch `high_vol`: tried 1, improved the validation years 1, survived 0
- regimes in which strategies lost money: bear (2 strategies); high volatility (1 strategy)

## Memory map

```mermaid
graph LR
  loop_tsmom_v1["loop:tsmom@v1 rejected"]
  loop_volmanaged_v1["loop:volmanaged@v1 rejected"]
  loop_volmanaged_v2["loop:volmanaged@v2 rejected"]
  loop_volmanaged_v3["loop:volmanaged@v3 rejected"]
  loop_bll_ma_v1["loop:bll_ma@v1 rejected"]
  loop_donchian_v1["loop:donchian@v1 rejected"]
  loop_halloween_v1["loop:halloween@v1 rejected"]
  loop_risk_parity_v1["loop:risk_parity@v1 rejected"]
  loop_volmanaged_v1 --> loop_volmanaged_v2
  loop_volmanaged_v2 --> loop_volmanaged_v3
```

## Library

| id | strategy | source | status |
|---|---|---|---|
| MOP2012-TSMOM | Time-series momentum across asset classes | T. J. Moskowitz, Y. H. Ooi, L. H. Pedersen (2012), whole paper | implemented |
| MM2017-VOLMAN | Volatility-managed stock market exposure | A. Moreira, T. Muir (2017), whole paper | implemented |
| BLL1992-VMA | Variable-length moving-average rule | W. Brock, J. Lakonishok, B. LeBaron (1992), whole paper | implemented |
| KS2018-3.15-CHANNEL | Channel (Donchian) breakout | Z. Kakushadze, J. A. Serur (2018), 3.15 Channel | implemented |
| BJ2002-HALLOWEEN | Halloween indicator (sell in May) | S. Bouman, B. Jacobsen (2002), whole paper | implemented |
| AFP2012-RP | Risk parity (unlevered) | C. S. Asness, A. Frazzini, L. H. Pedersen (2012), whole paper | implemented |
| F2007-GTAA | Tactical asset allocation with a 10-month average | M. T. Faber (2007), whole paper | already tested: H-060 dead |
| A2012-GEM | Dual momentum (global equities momentum) | G. Antonacci (2012), whole paper | already tested: H-059 dead |
| KS2018-4.1-SECTOR | Sector momentum rotation | Z. Kakushadze, J. A. Serur (2018), 4.1 Sector momentum rotation | already tested: H-048, H-049 dead |
| KS2018-4.1.1-SECTOR-MA | Sector momentum rotation with a moving-average filter | Z. Kakushadze, J. A. Serur (2018), 4.1.1 Sector momentum rotation with MA filter | blocked: sector ETF prices not in the repository |
| CA2009-RSI2 | Short-term RSI(2) pullbacks | L. Connors, C. Alvarez (2009), RSI(2) chapter | already tested: H-029 dead |
| LS1988-TOM | Turn of the month | J. Lakonishok, S. Smidt (1988), whole paper | already tested: H-024 (testing; forward shadow) |
| KS2018-4.4-IBS | ETF mean reversion on the internal bar strength | Z. Kakushadze, J. A. Serur (2018), 4.4 Mean-reversion (ETFs) | blocked: needs daily high and low |
| KS2018-3.14-PIVOT | Support and resistance (pivot points) | Z. Kakushadze, J. A. Serur (2018), 3.14 Support and resistance | blocked: needs daily high and low |
| KS2018-3.13-3MA | Three moving averages | Z. Kakushadze, J. A. Serur (2018), 3.13 Three moving averages | queued: a later cycle (close relative of BLL1992-VMA, counted in the same family) |
| AHXZ2006-LOWVOL | Low-volatility anomaly | A. Ang, R. J. Hodrick, Y. Xing, X. Zhang (2006), whole paper | already tested: H-042 dead |
| KS2018-7.2-VIXBASIS | VIX futures basis | Z. Kakushadze, J. A. Serur (2018), 7.2 VIX futures basis trading | out of scope: futures |
| KS2018-2-OPTIONS | Option strategies (chapter 2: spreads, straddles, condors...) | Z. Kakushadze, J. A. Serur (2018), 2 Options | out of scope: options |

How it works: PLAYBOOK section 29 and `tools/loop/__init__.py`. Cycles: `Research Loop/Cycles/`.
