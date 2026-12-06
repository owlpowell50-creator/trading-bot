---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/risk
  - method
sources:
  - data/fb64/cases/*/decision/decision.json
---

# Position size is set by the risk budget and the distance to the stop, not by conviction
## Idea

Fixed-fractional sizing starts from how much the account may lose if the trade is wrong, not from how good the idea
looks. With a risk budget R per trade and a stop at distance (entry - stop), the position is R / (entry - stop) shares.
A wider stop means fewer shares for the same risk. The FB63-FB64 CIO uses R = $500 (the smaller of $500 and 1% of
equity) and a 15% stop, which gives a notional of about $3,333 ("min($10,000, $500 / 15%) = $3,333.33, whole shares").

Two practical details matter. Share counts are whole numbers, and the stop is rounded to the cent after the share count is
fixed, so the realised risk can land a few cents either side of R. And a stop is not a guaranteed exit: a gap through it
makes the actual loss larger than R ([[A stop-loss order fills at the next available price, not at the stop]]).

## Evidence from the Brain's data: the 78 FB64 candidate orders

Planned risk per order (shares x (entry - stop)): lowest $432.88, median $496.22, highest $500.85.
5 orders came out above the $500 limit after rounding, and the FB46 risk officer rejected them:

| Case | Shares | Entry | Stop | Planned risk |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLP | 54 | $61.71 | $52.45 | $500.04 |
| FB64-B-2020-12-31-XLI | 211 | $15.77 | $13.40 | $500.07 |
| FB64-B-2019-12-31-XLE | 296 | $11.24 | $9.55 | $500.24 |
| FB64-B-2018-12-31-XLP | 130 | $25.64 | $21.79 | $500.50 |
| FB64-B-2019-06-28-XLE | 477 | $6.98 | $5.93 | $500.85 |

That is the stop-rounding defect: correct risk control (the limit held), wrong sizing arithmetic upstream. BOT 3's
cio-631.1 (`tools/fb631/v2.py`, merged into main on 6 Dec 2026) sizes from the rounded stop; FB64's records stay on the
frozen cio-631, and in none of these cases was the veto the decisive reason for no buy ([[Research verdicts for the FB64 decisions]]).

## Pitfalls

- Sizing from conviction ("this one is a strong buy, double it") concentrates risk in the trades the model likes most,
  which are not reliably the ones that work ([[A small sample cannot tell skill from luck]]).
- Round the stop first, then size; or size with a margin under the limit.
- Risk per trade is not portfolio risk: correlated positions share one budget ([[Diversified, volatility-scaled portfolios gave up little return for much smaller drawdowns in the Brain's backtests]]).

## Sources

- FB64 candidate orders: `data/fb64/cases/*/decision/decision.json` (`order`, `risk_review`)
- Limits: `tools/fb46/cro.py`, `bot/killswitch.py` (1% risk per order)

## Related

[[A kill switch belongs in code, not in a prompt]] · [[Why FB64 approved no investments]]
