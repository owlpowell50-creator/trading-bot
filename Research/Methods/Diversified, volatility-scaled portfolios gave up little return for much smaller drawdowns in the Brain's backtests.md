---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/portfolio
  - method
sources:
  - state/backtest_results.json
  - state/fb40_longterm.json
---

# Diversified, volatility-scaled portfolios gave up little return for much smaller drawdowns in the Brain's backtests
## Idea

A portfolio's risk is not the sum of its holdings' risks: assets that do not fall together offset each other, so a mix
can have lower volatility and shallower drawdowns than its parts. Two portfolio rules exploit this: spreading across
asset classes, and sizing each holding by the inverse of its volatility (so a volatile asset gets a smaller weight)
with the whole portfolio scaled to a volatility target. The price is usually some return in strong equity markets.

The Brain's own bots apply the same idea to risk budgets: the FB46 risk officer limits each order to the smaller of
$500 and 1% of equity at its stop, and limits correlated same-direction positions together to 1.5 times that (`$750`);
the kill switch stops trading at a 2% daily loss or an 8% drawdown (`bot/killswitch.py`).

## Evidence from the Brain's data: the long-term bot's backtests (1997-06-01 to 2026-11-11, 10 bp costs)

| Strategy | CAGR | Volatility | Sharpe | Max drawdown | Rule |
|---|---|---|---|---|---|
| CORE | 10.1% | 10.5% | 0.77 | -17.6% | Top-3 diversified momentum (avg 3/6/12m), must beat T-bills, inverse-vol weights, scaled t |
| GEM | 9.6% | 15.6% | 0.53 | -33.7% | Dual momentum: best of US/ex-US if US beats T-bills over the lookback, else Treasuries |
| TREND | 6.3% | 7.7% | 0.56 | -14.6% | Equal slices of 5 asset classes, each held only above its 10-month average |
| SPY-TREND | 9.6% | 13.7% | 0.58 | -31.5% | S&P 500 while it is above its 10-month average, otherwise Treasuries (Faber 2007 / Zweig) |
| 60/40 | 7.9% | 11.0% | 0.55 | -32.1% | 60% US / 40% BONDS |
| SPY | 9.6% | 19.4% | 0.46 | -55.2% | 100% US |

The diversified, inverse-volatility portfolio (CORE) earned about the S&P 500's annual return with about half its
volatility and less than a third of its worst drawdown. In the separate FB40 walk-forward study (1999-2026, 37
trials), buying and holding the S&P 500 fund returned 8.4% a year with a worst drawdown of -51.0%; 0 of the 37
tested portfolios passed every eligibility test: 37 failed the luck-adjusted test (E2, the result after allowing for the
number of trials) and 27 did not beat the benchmark (E3). Smaller drawdowns were common; a reliable excess return was not.

## Pitfalls

- These are backtests: the rules were chosen knowing history, and 37 trials inflate the best result
  ([[A rule picked from many tests will do worse live]]).
- Correlations rise in crises, so diversification is weakest when it is needed most.
- Volatility targeting reacts after volatility rises; it does not prevent a fast crash.

## Sources

- `state/backtest_results.json` (long-term bot backtest, generated 2026-11-12); `state/fb40_longterm.json`
- Risk limits: `tools/fb46/cro.py`, `bot/killswitch.py`

## Related

[[Momentum across asset classes is the long-term bot's edge]] · [[Macro and crash filters have not beaten the plain momentum rule]] · [[Position size is set by the risk budget and the distance to the stop, not by conviction]]
