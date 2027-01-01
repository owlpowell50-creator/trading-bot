---
categories:
  - "[[Evergreen]]"
created: 2026-12-28
source: "state/hypotheses.json H-085 (research desk 2026-12-14) and H-106 (research desk 2026-12-28), data/history.csv via bot.data.build_series, 1997-05-30 to 2026-12-28"
tags:
  - evergreen
---

# Buffers that slow CORE's entries or exits have not beaten its plain month-end picks

## Idea

A buffer makes it harder for CORE to change what it holds. It can ask more of a new asset before it enters, or let a held asset stay after it slips. Two kinds of buffer have now been tested on the long-term bot's 7 asset classes. Neither beat the plain rule: hold the top 3 by 3/6/12-month momentum, each only if it beats T-bills. CORE trades only about 2.3 times a year, so a buffer has little turnover to save. The few months it changes are often the start of a new trend.

## Why it matters

Both tests used the live settings: top 3, vol cap 22.3%, at most 80% per asset, 10% band and 10 bp costs.

| Test (Sharpe: CORE vs buffer) | Full period | Second half | Last 30% |
|---|---|---|---|
| Rank buffer, top 4 ([[H-085]], 14 Dec 2026, Sharpe on total returns) | 0.923 vs 0.870 | 0.843 vs 0.720 | 0.937 vs 0.688 |
| Entry margin, 1 point ([[H-106]], 28 Dec 2026, Sharpe over T-bills) | 0.749 vs 0.746 | 0.674 vs 0.646 | 0.708 vs 0.700 |

The two tests measured Sharpe differently ([[A Sharpe ratio is measured over cash and read with its error bar]]), so compare each buffer only with the CORE figure in its own row.

- **Rank buffer (H-085):** it cut turnover by 27% but held fading assets too long. In 2020 it lost 1.6%, against +10.1% for CORE.
- **Entry margin (H-106):** a new asset had to beat T-bills by 1 point to enter. It changed the picks at only 12 of 355 month-ends (3.4%) and barely cut turnover (2.29 to 2.25 a year). The worst fall deepened from -17.6% to -19.0%. A 0.5-point margin was worse on the full period.
- **Outside evidence points the same way.** Vanguard's 1926-2009 study found rebalancing thresholds from 0% to 10% gave nearly the same return; only the number of trades changed ([Vanguard 2010](https://indexacapital.com/bundles/unaiadvisor/docs/papers/2010-Vanguard-Best-practices-for-portfolio-rebalancing.pdf?v=241)). Newfound found that the rebalance day alone moves a monthly tactical model's return by about 1.5 points a year ([Newfound](https://blog.thinknewfound.com/2018/01/quantifying-timing-luck/)), more than any buffer changes.
- **Use:** when an asset sits a hair from the T-bill hurdle at a month-end, as US stocks did on 24-28 Dec 2026, do not propose a buffer to stop it flipping. Two versions are dead. To deal with timing luck, a test should look at spreading the trade over several days (H-017's tranches were also dead), not at a buffer. That test was run on 1 Jan 2027: four and twenty-one sleeves were dead too, and the rebalance day alone moved the worst fall from -12.8% to -30.9% ([[The rebalance day alone moves the momentum rotation's backtest worst fall from -13% to -31%]]).

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[Weighting the last month heavily makes asset-class momentum worse, not faster]]
- [[A rule picked from many tests will do worse live]]
