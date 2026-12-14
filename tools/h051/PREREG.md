# H-051 tradable check: pre-registration (written 9 Dec 2026, before any 2017+ small-value fund price was looked at)

Hypothesis [[H-051]] (ledger, *testing*): hold small-cap value stocks while the US market is above its 10-month
average, else T-bills. Found after the fact in the strategy search (note `24 - Strategy Search`) on the Ken French
smallest-quintile value portfolio, 1990-2016: 15.2%/yr vs 9.4% for the market, worst fall -28.5%.

Seen before writing this: only a data-source probe showing the first (Jan 2005) and last (Nov 2026) monthly bar of
these ETFs from a broker's read-only price feed, which was then rejected because its dividend adjustment is additive.

Research only. No orders (paper or live), no change to any bot, strategy config, kill switch, risk officer or
off switch. Nothing here may be tuned; this file fixes every choice before the data is seen.

## Questions

1. Does the rule hold on **buyable funds** over **Jan 2017 - Nov 2025**, a period the strategy search never used
   for small value? (robustness look, one look only)
2. How would it meet the bots' **8% drawdown kill switch**, and does a pre-set volatility-scaled version keep
   drawdowns near it?
3. Start a **forward shadow log**: the monthly signal written down before the month it applies to.

## Data

Yahoo daily adjusted closes (total return), downloaded in GitHub Actions (`tools/h051/fetch.py`, workflow
`h051.yml`) because this container cannot reach price sites. Saved to `data/h051/prices.csv`.

| Role | Symbol | Why |
|---|---|---|
| **Primary vehicle** | **IJS** (iShares S&P SmallCap 600 Value) | Longest small-value ETF history (since 2000), liquid |
| Secondary vehicles (reported, never picked) | VBR, IWN, AVUV (from Oct 2019), DFSVX, VISVX | Other ways to buy small value; AVUV/DFSVX tilt deepest, closest to the French portfolio |
| Market signal and benchmark | VTI (total US market) | Closest buyable match to the French market series |
| Cash | BIL (1-3 month T-bills) | What the money earns when out |

## Rule (identical to the search's trial, mapped to funds)

- Month-end adjusted closes. Signal at the end of month t: VTI's month-end total-return price above the average of
  its last 10 month-ends (including month t). True: hold the vehicle in month t+1. False: hold BIL in month t+1.
- Trading cost 10 bp per side on each switch; breaker at 20 bp. Fund fees are already inside the prices.
- No other filter, no stop, no lookback change, no vehicle swap after the fact.

## Windows

| Window | Use |
|---|---|
| Mar 2016 - Dec 2016 | warm-up for the 10-month average only |
| **Jan 2017 - Nov 2025** | **the robustness look** (one look; reported whatever it shows) |
| Dec 2025 - Nov 2026 | replay only, under the owner's 9 Dec 2026 rule: shown, nothing tuned or selected on it |
| Dec 2026 onward | forward shadow log (signals recorded before the month starts) |
| 2000-2016 (IJS history) | shown only to compare the fund with the French portfolio; that window is used up |

## Pass lines for Jan 2017 - Nov 2025, primary vehicle IJS (fixed now)

1. Sharpe ratio (vs BIL) of timed IJS above VTI buy-and-hold.
2. Worst fall (month-end) of timed IJS shallower than VTI buy-and-hold.
3. CAGR of timed IJS above IJS buy-and-hold (the filter adds value on the fund itself).
4. Line 1 still holds at double costs.

Verdict: all 4 = **holds up** (H-051 stays *testing*, forward shadow continues); 2 or 3 = **mixed** (stays
*testing*); 0 or 1 = **fails** (H-051 recorded *dead*). Only the owner marks anything *alive*.

The secondary vehicles are reported in the same table. They cannot rescue a failed primary result.

## Kill-switch section (descriptive, not a pass line)

- Daily drawdown of timed IJS (daily marks, monthly decisions): how often and when an 8% fall from the high would
  trip the bots' kill switch.
- **Volatility-scaled version, fixed now:** weight in the vehicle = min(1, 10% / realised volatility), realised
  volatility = standard deviation of the last 63 daily returns of the vehicle at month end, annualised; the rest in
  BIL; applied only when the trend signal is on. Also shown at targets 5% and 8% to map the trade-off. These three
  targets are a description, not a search: none is picked as "the" version from this data.

## Forward shadow log

`state/h051/shadow.jsonl`, hash-chained, append-only. At each month end the log gets a *signal* record (inputs,
decision for the coming month, plain and volatility-scaled weights) and a *resolution* record for the month just
ended. Records are never edited; corrections are new records. Research only: nothing reads the log to trade.
