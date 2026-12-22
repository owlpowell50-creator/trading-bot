---
categories:
  - "[[Research]]"
generated: 2026-12-22T19:33:21Z
source: python -m tools.loop overfit (tools/loop/overfit.py); do not edit by hand
---
# Overfitting check

> [!info] Research only. The audit judges how far a back-test can be believed; it chooses no rule and trades nothing.

Three rules ([[PLAYBOOK]] section 29): don't fit to noise, test once, count the tries. Also: how each strategy did when the market changed. Dashboard: *Overfitting check* in [[Research Loop Dashboard.html]].

## The whole loop

- Rules tried by the loop (every grid point of every version): **40** in 2 families.
- Tries counted repository-wide: **247750** (247729 on the registries + 21 extra holdout looks).
- Best in-sample Sharpe of all of them (2007-2020, over cash): 1.01 (loop:polaris_tactical).
- The same search on noise: p = 0.05 (shuffled days), 0.10 (random walk). A p above 0.05 means the loop's best rule is no better than the best rule on random data.
- Probability of backtest overfitting over all loop rules (build period, CSCV): 0.35.
- The bar at 247750 tries: an in-sample Sharpe of 1.70 before the deflated Sharpe reaches 0.95.

How the bar rises with the tries (14 years of daily data, normal returns):

| tries | Sharpe needed |
|---|---|
| 1 | 0.45 |
| 10 | 0.88 |
| 100 | 1.14 |
| 1000 | 1.33 |
| 10000 | 1.50 |

## Per strategy

| strategy | ver | verdict | tries (family / global) | Sharpe in / out | DSR global | PBO | noise p (shuffle / walk) | holdout looks |
|---|---|---|---|---|---|---|---|---|
| polaris_rotation | 2 | looks like noise | 17 / 247750 | 0.55 / 0.52 | 0.01 | 0.92 | 0.10 / 0.19 | 2 |
| polaris_tactical | 4 | not significant after 247750 tries | 27 / 247750 | 0.65 / 0.63 | 0.04 | 0.24 | 0.05 / 0.05 | 4 |

## After the market changed

Strategy minus SPY in each phase of every SPY fall of 15% or more (calm = 126 days before the peak, crash = peak to low, after = 126 days after the low). A fall counts from the last peak, so 2011 sits inside the 2007-2012 episode (SPY's total return regained its 2007 peak only in 2012). Falls after 2020 are in the validation or holdout years.

| strategy | calm | crash | after | lost less than SPY in the crash |
|---|---|---|---|---|
| polaris_rotation | -7.6% | +23.7% | -27.4% | 5/5 |
| polaris_tactical | -7.2% | +29.8% | -33.6% | 5/5 |

Falls found: 2007-10-09 to 2009-03-09 (-55%, build); 2018-09-20 to 2018-12-24 (-19%, build); 2020-02-19 to 2020-03-23 (-34%, build); 2022-01-03 to 2022-10-12 (-24%, validation); 2025-02-19 to 2025-04-08 (-19%, holdout).

## Method

- Noise: 20 datasets of each kind per family, made from the build period only (shuffled days with the cross-section kept; correlated normal random walks with each series' own mean and volatility). p = (1 + noise winners at or above the real winner) / (1 + draws). Seed 73.
- Holdout: every look is in `state/loop/holdout_looks.jsonl` (hash chain, `python -m tools.loop overfit verify`). The 12 Dec 2026 hunt's quick checks are recorded as informal looks with time_known false; patched versions are second looks. From now on the pipeline refuses a second look by the same version, adds one declared trial for any later look at an idea's holdout, and never passes it.
- Thresholds: noise p above 0.05; PBO at or above 0.5; holdout Sharpe at or below 0 or below 50% of the in-sample Sharpe; deflated Sharpe below 0.95 at the repository-wide count.
- In-sample and holdout Sharpe are the pipeline's recorded split; the deflated Sharpe is recomputed on the same evaluated track at the counts above (extra looks included).

Related: [[A backtest must beat the best rule on random data, not zero]] · [[A patch that fixes a backtest's losers is one more trial, not a cure]] · [[00 - Research Loop]]
