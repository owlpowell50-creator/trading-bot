---
categories:
  - "[[Research]]"
type: dashboard
generated: bot/opportunity
updated: 2026-12-10
tags:
  - opportunity-agent
---

# 00 - Trading Opportunity Agent

> [!info] Financial Brain 41.0. A research agent that scans a universe, calculates rule-based setups (entry, stop, targets, reward-to-risk), rejects weak ones through an independent risk gate and records every setup to grade it later. It places no orders. Every value below comes from its records (`state/learn/opportunities.jsonl`).

## Status

| Item | Value |
|---|---|
| Agent | operational · records 1075 · hash chain intact |
| Market-data provider | Alpaca Market Data v2 (daily SIP, intraday IEX) through the GitHub workflow *Opportunity scan*; keys exist only as GitHub secrets |
| Fundamentals | SEC warehouse (sec-data branch), latest 10-K values, not point in time |
| Last completed scan | 2026-12-10T15:24:32Z · `watchlist:day-kernels` · day · 1 candidate setup(s) with UNCERTAIN outcome probability; 0 qualified for paper orders |
| Data freshness | 34 of 34 securities had session 2026-12-09 |
| Scheduler | GitHub Actions workflow present; schedules run only from the main branch |
| Language model | none configured: deterministic rules only; interpretation PENDING |

## Latest scan

Universe `watchlist:day-kernels` (34 securities) · setups found 2 · rejected 1 · research candidates 1 · qualified for paper 0

| Setup | Dir | Entry | Stop | T1 | T2 | R:R after costs | Status | Risk notes |
|---|---|---|---|---|---|---|---|---|
| QQQ orb_pair | short | 646.06 | 657.22 | 614.20 | - | 2.811 | CANDIDATE | rule not validated; possible earnings (estimate); Fed/CPI/jobs dates in window; routing closed |

Rejected, by first reason: portfolio 1

## Pending setups

- `OPP-20261205-1357-STLD-quality_trend-1a0247` STLD entry 234.00: PENDING
- `OPP-20261205-1357-STT-quality_trend-494f85` STT entry 169.00: PENDING · amended: REJECTED (correction) (State Street is a bank (SEC SIC 6022): the industrial quality checks (free cash ...)
- `OPP-20261205-1400-STLD-quality_trend-1a0247` STLD entry 234.00: PENDING

## Completed setup outcomes (simulated from bars, not broker fills)

| Setup | Outcome | Net R | Failure mode |
|---|---|---|---|
| QQQ orb_pair | FLAT 15:55 | 1.123 | - |

## Setup evaluation history and learning

- `orb-pair@v1`: 1 resolved, 1 with a result, average +1.12R

### Historical base rates (protocol `OPP-HISTORY-PROTOCOL-1`, written before the replay; 502 symbols, generated 2026-12-05)

| Rule | Triggered | Mean net R (95% interval) | 2016-22 / 2023-26 | Double costs | Target 1 before stop | Historically supported |
|---|---|---|---|---|---|---|
| `trend_pullback@1` | 983 | +0.03 (-0.15 to +0.22) | +0.09 / -0.02 | -0.03 | 26% | no |
| `compression_breakout@1` | 84 | -0.20 (-0.60 to +0.28) | -0.12 / -0.46 | -0.25 | 7% | no |
| `oversold_uptrend@1` | 598 | +0.10 (-0.07 to +0.29) | +0.00 / +0.20 | +0.04 | 25% | no |

> [!warning] historically supported is NOT validated: survivorship bias, one look at every window, no owner adoption. The replay uses today's S&P 500 members (survivorship bias) and no earnings dates.

- Calibration: no rule carries a forecast probability, so there is nothing to calibrate yet (Brier scoring starts at 30 resolved forecasts).
- Lessons: groups under 20 resolved setups get no verdict. A proposed rule change goes through the ledger and a pre-registered test; only the owner adopts it.

## Commands

```bash
python -m bot.opportunity scan --universe index:sp500 --horizon swing      # SCAN MARKET
python -m bot.opportunity scan --universe sector:technology --horizon swing # SCAN SECTOR
python -m bot.opportunity scan --universe ticker:NVDA --horizon long       # SCAN TICKER
python -m bot.opportunity scan --universe watchlist:skill-pack --horizon day # SCAN WATCHLIST
python -m bot.opportunity review OPP-...                                   # REVIEW SETUP
python -m bot.opportunity evaluate                                         # EVALUATE PREVIOUS SETUPS
```

On GitHub: Actions → *Opportunity scan* → Run workflow (the market-data keys live there).

Related: [[02 - Risk Limits]] · [[12 - Live Day Trading]] · [[00 - Financial Brain 40.0 Strategy Optimization]]
