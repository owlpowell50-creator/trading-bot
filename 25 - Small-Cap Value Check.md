---
type: research
categories:
  - "[[Research]]"
  - "[[Decisions]]"
updated: 2026-12-09
sources:
  - tools/h051/PREREG.md
  - state/h051/results.json
  - state/h051/shadow.jsonl
  - data/h051/prices.csv
tags:
  - trading-bot
  - research
  - strategy-search
---

# 25 - Small-Cap Value Check

Follow-up to [[24 - Strategy Search]]. Its best leftover idea was [[H-051]]: hold small-cap value stocks while the US market is above its 10-month average, otherwise T-bills. That result came from an index portfolio (Ken French) in 1990-2016 and was found after looking at the results. This note tests it on funds you could actually buy, over years the search never used. Research only: nothing traded, no bot changed.

> [!warning] Bottom line
> **H-051 failed on buyable funds, so it is now *dead* in the ledger.** From Jan 2017 to Nov 2025 the rule on IJS (S&P 600 small-cap value ETF) made **4.3% a year** against **14.6%** for the total US market (VTI), with a deeper worst fall (-36.8% vs -24.8%). It met **0 of the 4 pass lines** written down before the data was opened. The trend filter also lost money compared with just holding IJS (7.2% a year). No version, including the volatility-scaled ones, fits the 8% kill switch with a useful return.

## How it was run

- Rules fixed first in [[tools/h051/PREREG.md|PREREG.md]], pushed as commit 9b2ec0e before any 2017+ small-value fund price was downloaded.
- Prices: Yahoo daily adjusted closes (dividends included), fetched by the GitHub workflow *H-051 shadow log* on 9 Dec 2026 into `data/h051/prices.csv`. This container cannot reach price sites, so the download ran in GitHub.
- Rule: at each month end, if VTI is above the average of its last 10 month-end prices, hold the fund next month, else BIL (T-bills). 10 bp per side on each switch; the switch sells one fund and buys the other. Daily marks inside each month for the drawdown numbers.
- Primary fund IJS, picked before the data. VBR, IWN, AVUV, DFSVX and VISVX are reported but cannot rescue a failed primary.

## Results, Jan 2017 to Nov 2025 (the one look)

| | Return a year | Sharpe | Worst fall (month end) | Worst fall (daily) | Beta to VTI |
|---|---|---|---|---|---|
| VTI, buy and hold | 14.6% | 0.79 | -24.8% | -35.0% | 1.00 |
| IJS, buy and hold | 7.2% | 0.32 | -40.3% | -47.7% | 1.20 |
| **IJS with the trend filter (H-051)** | **4.3%** | **0.20** | **-36.8%** | -38.5% | 0.61 |
| same, double costs | 4.0% | 0.18 | -37.7% | -39.4% | 0.61 |
| VBR with the filter | 5.2% | 0.26 | -32.0% | -34.0% | 0.57 |
| IWN with the filter | 4.4% | 0.21 | -33.6% | -36.1% | 0.60 |
| DFSVX with the filter | 5.0% | 0.24 | -40.1% | -42.1% | 0.61 |
| VISVX with the filter | 5.1% | 0.26 | -32.1% | -34.0% | 0.58 |
| AVUV with the filter (Feb 2020 - Nov 2025 only) | 12.8% | 0.59 | -20.4% | -24.8% | 0.53 |
| VTI over the same Feb 2020 - Nov 2025 | 14.8% | 0.72 | -24.8% | | 1.00 |

Pass lines (all four failed): Sharpe above VTI's; worst fall shallower than VTI's; return above holding IJS; Sharpe above VTI's at double costs.

**Why it failed:** small-cap value simply lagged the market badly after 2016 (IJS 7.2% a year vs VTI 14.6%). The filter switched 16 times in 107 months. It did step aside for March-May 2020 and March-November 2022, but it was fully in for the late-2018 fall and February 2020, missed the spring 2020 rebound, and whipsawed in 2019, 2023 and 2025. From its high on 5 Nov 2021 it was still under water in Nov 2025, four years later.

**The fund was not the problem.** Inside the search's already-used window (Jan 2008 - Dec 2016, shown for comparison only), the same rule on IJS did what the index version promised: 9.5% a year, Sharpe 0.73, worst fall -23% against VTI's 7.4%, 0.51 and -47%. It stopped working after 2016, which is what a pattern found after the fact often does ([[A rule picked from many tests will do worse live]]).

## The 8% kill switch

The bots halt at an 8% fall from their high and at a 2% loss in one day ([[02 - Risk Limits]]).

| Jan 2017 - Nov 2025, IJS | Average weight in IJS | Return a year | Worst fall (daily) | Times an 8% fall from the high was hit | Days down 2% or more |
|---|---|---|---|---|---|
| Buy and hold | 100% | 7.2% | -47.7% | 7 | 143 |
| Trend filter | 81% | 4.3% | -38.5% | 5 | 94 |
| Filter + 10% volatility target (pre-set) | 44% | 1.3% | -30.4% | 1 (Oct 2018, never back to the high by Nov 2025) | 10 |
| Filter + 8% target (shown only) | 35% | 1.5% | -24.7% | 1 | 6 |
| Filter + 5% target (shown only) | 22% | 1.8% | -15.0% | 1 (Dec 2018, recovered Jul 2024) | 0 |
| VTI, buy and hold | 100% | 14.6% | -35.0% | 7 | 89 |

- The plain rule would have tripped the kill switch on 8 Feb 2018, 13 months in, and four more times after; the worst stretch ran from Aug 2018 to Feb 2021 (-38.5%).
- Volatility scaling cuts the falls but not enough: even at a 5% target the worst fall was -15%, because volatility was low in the calm summer of 2018 just before the late-2018 fall, so the weight was high going in. And every scaled version earned less than T-bills (about 2% a year), so they are not worth holding.
- Keeping drawdowns near 8% would need a volatility target well under 5%, which leaves the money mostly in T-bills. None of this was tuned; picking a target from this table would be fitting the past.

## Dec 2025 to Nov 2026 (replay only)

Under the owner's 9 Dec 2026 rule, this year is replayed and nothing is tuned on it. The filter switched off for April 2026 only and missed the rebound: IJS with the filter 6.4%, IJS held 16.3%, VTI 8.6%.

## Forward shadow log

`state/h051/shadow.jsonl` records the signal for each month before it starts (hash-chained, append-only; `python -m tools.h051 verify`). The workflow *H-051 shadow log* will add a record on the 1st of every month at 07:15 UTC once this work is merged into main. First record: **December 2026, hold IJS** (VTI 361.08 vs its 10-month average 359.83, a thin margin; vol-10% weight 0.57). It is marked *late* because it was written on 9 Dec, after the month started; January 2027 will be the first on-time record.

The log keeps running only as a record. H-051 is dead, so a good forward run cannot revive it on its own; a new idea would need a new ledger entry and the owner.

## What this means

1. Nothing from the 525-strategy search survives. The bots stay on their current cash/no-trade policy; nothing changes.
2. The forward log costs nothing and will show, month by month, whether the 2017-2025 failure was bad luck. Read it after a year at the earliest.
3. Holding the total US market beat every rule tested here, before and after costs.

## How to rerun

```bash
python -m tools.h051 analyse   # writes state/h051/results.json from data/h051/prices.csv
python -m tools.h051 verify    # checks the shadow log's hash chain
```

Related: [[24 - Strategy Search]], [[H-051]], [[A rule picked from many tests will do worse live]], [[A test period can only be used once]].
