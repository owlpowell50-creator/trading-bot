---
categories:
  - "[[Research]]"
  - "[[Bot docs]]"
type: research
updated: 2026-12-14
tags:
  - backtest
  - event-study
  - trading-bot
---

# 00 - Event Lab

> [!note] Research only
> An event-driven backtester and an event-study tool (owner request, 14 Dec 2026). No broker, no order route, no account: every fill is simulated. Nothing here changes a strategy, a limit, the kill switch or the off switch. Code `tools/eventlab`, tests `tests/test_eventlab.py`, PLAYBOOK section 30.

## The backtester

One loop pops events strictly in time order. Events at the same moment run in a fixed order:

```mermaid
flowchart LR
  M["MARKET<br/>09:30 open print<br/>16:00 high, low, close, volume"] --> F["FILL<br/>orders waiting for that price"]
  F --> D["DECISION<br/>strategy.on_open / on_close<br/>sees a guarded View"]
  D --> S["SIGNAL"]
  D --> O["ORDER<br/>risk check, then waits<br/>for a LATER price"]
  O -.-> M
```

- **No future data in a decision.** The strategy never gets the data, only a View. Asking for anything not yet known (tomorrow's bar, today's close at 09:30, an announcement before its `known_at` time) raises `LookAheadError`.
- **No fill at a price the order could not get.** An order fills only at a price printed after it was sent; the engine raises `EngineError` otherwise. The event queue raises `TimeTravel` if anything is stamped before its clock.
- **A strategy that already holds the future** (pre-computed from the whole file, a whole-sample average, an events table read around the View) is caught by `audit.lookahead()`: it is rebuilt on data cut after sample days and must make exactly the same decisions.

| Order | Fills at |
|---|---|
| MOO | the next opening auction print |
| MOC | the closing auction, if sent by the 15:50 cut-off; sent after the close, the next day's close |
| MKT | the next auction daily bars have (sent at the open: that close; sent at the close: the next open) |
| LMT | from the next session: the open if better, else the limit if the day trades **through** it (a touch is not a fill) |
| STP | from the next session: a gap through the stop fills at the open, else at the stop |

**Costs** (`costs.py`; every run lists them under `assumptions`):

| Item | Value | Source |
|---|---|---|
| Auction fill | 0.5 bp a side, no spread | assumption: no free auction data to check it (the weakest number here) |
| Continuous fill | 1 bp half-spread + 1 bp slippage | paper fills paid 2.39 bp per entry on 7 trades (state/costs.json, 11 Dec 2026) |
| Impact | 0.1 × daily volatility × √(shares / day's volume) | square-root rule, needs volume |
| Participation cap | 10% of volume; auctions 10% of their share of volume (open 2%, close 8%) | assumption |
| Commission | 0 | the paper accounts' broker |
| SEC section 31 fee (sales) | $27.80 per $1m to 13 May 2025, $0.00 to 3 Apr 2026, $20.60 from 4 Apr 2026 | SEC fee rate advisories |
| FINRA TAF (sales) | $0.000166 a share, cap $8.30; 2026-2028 $0.000195, cap $9.79 | FINRA fee schedule SR-FINRA-2024-019 |
| Short borrow | 50 bp a year (general collateral) | assumption; hard-to-borrow names cost far more |

The model is deterministic: no random noise (the FB72 cost model's ~34 bp of random spread noise is what broke it). `CostModel.scaled(k)` gives the 0x / 2x / 3x runs.

**Limits.** `limits="accounts"` (default) applies `bot.risk_lock`: long only, at most 80% in one asset, no leverage; a breaking order is rejected, never resized. `limits="research"` allows shorts and up to 2x gross for hedged research (merger arbitrage) and marks the result `account_compliant: False`. The kill switch's 2% daily loss and 8% drawdown are measured on every run; `halt_on_limits=True` stops and sells at the next open.

## The event study

`study.run(events, prices, market="SPY", estimation=(-250, -11), window=(-10, 10), cars=[(-1, 1), (0, 5)], model="market")`. Market model (or constant mean, or market-adjusted), AR and CAR per event, AAR and CAAR, and five tests per CAR window: cross-sectional t, Patell, BMP (robust to the event raising volatility), Corrado rank and the generalised sign test, plus Kolari-Pynnonen when events share a date (index changes do). After-the-close news moves day 0 to the next session. The estimation window must end before the event window, and a test rewrites every later price to prove earlier ARs do not move.

Checked on simulated data: rejection rates of true nulls at 5% were 4.5-6.5% for all five tests (400 studies of 25 events); a 1% day-0 return in 25 events was found 34-51% of the time, a 3% return in 40 events every time.

The index-rebalancing and merger-arbitrage research code against this interface (agreed 14 Dec 2026; keep it stable).

## Real data, 14 Dec 2026

**Earnings.** All 24 earnings releases PROJECT REALITY records for NVDA, COST and V (Jan 2025 - Dec 2026, EDGAR acceptance times, all after 16:00, so day 0 is the next session); 23 kept (COST 10 Dec 2026 has no 10 days after it yet). Against SPY:

| Window | Events | Mean CAR | BMP p | Corrado p |
|---|---|---|---|---|
| day 0 | 23 | -0.18% | 0.83 | 0.40 |
| days 0 to +1 | 23 | -0.97% | 0.39 | 0.02 |
| days +2 to +10 | 23 | +0.18% | 0.69 | 0.34 |
| days -5 to -1 | 23 | -0.18% | 0.64 | 0.46 |

The average absolute two-day move was 3.1%: earnings move these stocks a lot, in no consistent direction. The one p below 0.05 (Corrado, days 0 to +1) is one of 20 tests: not evidence. NVDA's 8 releases averaged -2.9% over days 0 to +1 (BMP p 0.07). Releases from Dec 2025 on are in the owner's replay-and-learn year (9 Dec 2026): described, never used to choose a rule.

**Execution check of loop strategies** (2007-07-02 to 2025-11-28, the loop's targets traded through the engine):

| Strategy | Loop (same close, 10 bp) | Engine next open, 10 bp | Engine next open, calibrated | Engine next close, calibrated |
|---|---|---|---|---|
| volmanaged | 8.87% / Sharpe 0.74 | 8.73% / 0.73 | 8.79% / 0.73 | 8.68% / 0.72 |
| tsmom | 5.23% / 0.66 | 5.36% / 0.66 | 5.59% / 0.69 | 5.90% / 0.72 |
| industry_lead | 7.38% / 0.71 | 7.12% / 0.69 | 7.41% / 0.71 | 7.39% / 0.71 |

Realistic timing changes these monthly ETF rules by a few tenths of a point a year, in both directions; none of them changes verdict. The loop's flat 10 bp per unit of turnover costs 6-29 bp a year here, against 0.4-1.9 bp in the calibrated model: the loop's cost is the conservative one. The first run found a bug in the engine's own rebalancing (a rotation's buys checked before its sells, 103 orders rejected for tsmom), fixed and tested; and that the loop's no-trade band lets targets add to up to 124% (tsmom, 46 of 127 rebalances), held for a day without paying for leverage.

**Costs against real data.** Paper fills: 2.39 bp per entry vs the model's 2.0 bp. Daily-bar spread estimators gave SPY 45 bp against a real spread under 0.3 bp and are not used ([[Daily price ranges cannot measure a liquid fund's spread]]).

## Data

- `data/loop/prices.csv`: adjusted daily OHLC of the hunt's ETFs (no volume, so no participation cap or impact on those fills; every result says so).
- `data/eventlab/prices.csv`: SPY, NVDA, COST and V with volume, Jan 2023 onward (Actions -> *Event lab data*, Yahoo).
- Not free here: minute bars, auction imbalance and auction volume, borrow rates by stock, historical quotes. The auction cost and the borrow cost are therefore assumptions.

## Commands

```bash
python -m tools.eventlab selftest      # synthetic run of engine, audit and study
python -m tools.eventlab calibrate     # the cost model against the paper fills and spread estimators
python -m tools.eventlab demo          # the real-data runs above -> state/eventlab/demo.json
python -m tools.eventlab compare tsmom # one loop strategy through the engine
python -m tools.eventlab study EVENTS.csv PRICES.csv --market SPY --out state/eventlab/my_study
```

See also: [[00 - Research Loop]] · [[A stop fills at the open when the price gaps through it]] · [[A rule must survive the try-to-kill-it tests before it trades]]
