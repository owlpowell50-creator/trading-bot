---
categories:
  - "[[Evergreen]]"
created: 2026-12-30
source: "state/hypotheses.json H-108 (research desk 2026-12-30, data/history.csv via bot.data.build_series, 1997-05-30 to 2026-12-30, live config from 02 - Risk Limits)"
tags:
  - evergreen
---

# Correlation-aware weights do not beat inverse-volatility weights in the momentum rotation

## Idea

CORE weights its top 3 picks by inverse volatility and ignores how they move together. Equal risk contribution (ERC) weights use the full covariance instead, so each pick adds the same share of portfolio risk. In theory that should spread risk better. On the long-term bot's 7 asset classes it did not: over 1997-2026 the ERC version did worse than plain inverse-volatility weights in both halves, in the last 30% and at double costs. It also traded more and had a slightly deeper worst fall.

## Why it matters

On 30 Dec 2026 the Bot Brain said commodities gave 63% of the portfolio's swings, which makes "use correlations in the weights" sound like an obvious fix. The desk tested it ([[H-108]]) with the live settings: top 3, vol cap 22.3%, at most 80% per asset, 10% band, 10 bp costs.

| Sharpe over T-bills | CORE (inverse vol) | ERC, 63-day covariance | ERC, 126-day |
|---|---|---|---|
| Full period | 0.746 | 0.719 | 0.746 |
| First half (to 13 Mar 2012) | 0.826 | 0.792 | 0.775 |
| Second half | 0.656 | 0.644 | 0.708 |
| Last 30% (from 12 Feb 2018) | 0.678 | 0.638 | 0.715 |
| Full period at 20 bp | 0.702 | 0.670 | 0.700 |

- **Not a duplicate:** the weights differed by more than 10 points at 34% of month-ends (9.9 points on average).
- **Costs:** turnover rose from 2.29 to 2.54 a year. A 63-day covariance between three assets is a noisy estimate, and that noise turns into trades.
- **Risk:** the worst fall was -17.9% against -17.6%. ERC was weaker in all three bad years (2008 +15.7% against +17.7%; 2020 +8.0% against +9.7%; 2022 -8.0% against -6.9%).
- **The 126-day version** did better only in the later half. A pass on one half is what luck looks like across 2 variants ([[A rule picked from many tests will do worse live]]).
- **Use:** with only three holdings, the vol cap already controls total risk. Check this result before proposing risk parity, minimum variance or other covariance-based weights for CORE.

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[Weighting the last month heavily makes asset-class momentum worse, not faster]]
- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[A rule picked from many tests will do worse live]]
