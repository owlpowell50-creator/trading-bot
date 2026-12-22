---
type: dashboard
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-22
tags:
  - project-reality
  - control-center
---

# 00 - Financial Brain Investment Control Center

**Built** 2026-12-22 03:19 UTC by `python -m bot.reality notes` from the bots' records. Paper only. See [[00 - PROJECT REALITY Command Center]] for how each part was verified.

> [!important] What needs you
> **Pending approvals: 3.** Nothing below changes a strategy, a limit, a service or starts the 30-day experiment without your written approval recorded in `state/reality/approvals.jsonl`.
>
> - `REQ-0002` Starting a new forward paper-trading experiment: {"experiment": "the owner's separate 30-day paper-trading experiment"} - readiness item 12 (PROJECT REALITY 62.0): only the owner starts it; this upgrade must not
> - `REQ-0003` Connecting a new external service: {"host": "api.gdeltproject.org"} - GDELT DOC 2.0 (free, no key, read-only GET): independent news coverage for the Financial Brain 63.1 historical cases before May 2026, when the licensed newswire archive has nothing. Requested by claude-3; needs the owner's written approval.
> - `REQ-0004` Starting a new forward paper-trading experiment: {"experiment": "FB67 research shadow forecasts"} - BOT 2 (claude-2) asked for this request in coordination message M-0079 (6 Dec 2026): FB67 research shadow forecasts (tools/fb67) may start only with the owner's explicit authorization; a request is not a grant and starts nothing

## Paper strategies and holdings

- **day-trader**: mode `paper`, active ['orb-pair@v1'], shadow ['skill-pack@v1'] (since 2026-12-22T00:34)
- **long-term**: mode `paper`, active ['core@v1'], shadow none (since 2026-12-09T03:37)
- **long-term account**: NAV 91,629.63 at the broker, 97,376.50 counting the distribution Alpaca paper never credits; reconciled against the broker as read 2026-12-22T03:19 UTC
  - SGOV: 902.43 shares, average cost 100.45, 93% of NAV
- **day-trader account**: NAV 98,281.36 at the broker; reconciled against the broker as read 2026-12-22T03:19 UTC

## Readiness for a genuine forward test

**NOT READY: 4 of 12 requirements not met.** The experiment has not been started.

- ❌ Verified market data: FB46 data quality: {'OK': 0, 'WARN': 56, 'FAIL': 1}; failing: ['PDBC']
- ❌ Authorized strategy logic: no owner grant names the strategies for the experiment (all three are NOT VALIDATED by FB40; the bots run no-trade/cash)
- ✅ Functioning risk controls: kill-switch limits {'MAX_DAILY_LOSS': 0.02, 'MAX_DRAWDOWN': 0.08, 'MAX_TRADE_RISK': 0.01} as approved; risk officer stop tripped: None
- ✅ Accurate portfolio ledger: reconciled with the broker as read (UTC): day-trader 2026-12-22 03:19, long-term 2026-12-22 03:19
- ❌ Persistent scheduler: 59 GitHub workflows tracked by FB46 health; failed: ['Quant Firm stock research (2026-12-19T09:23 schedule failure)', 'Quant Firm daily (2026-12-19T00:50 schedule failure)', 'Heartbeat (2026-12-19T02:11 schedule failure)', 'Macro data (2026-12-19T01:39 schedule failure)', 'Day trader research (2026-12-14T00:09 schedule failure)', 'Reality checks (accounting, point-in-time, replay) (2026-12-19T01:14 schedule failure)', 'Titan (2026-12-19T01:42 schedule failure)']; not run on main yet: 33
- ✅ Immutable trade records: 17/17 hash-chained logs intact
- ✅ Execution simulation: bot/reality/execution.py: 9 order states, market/limit/stop/stop-limit, partial fills, gaps; level 3 on 5-minute bars; tests in tests/test_reality.py
- ✅ Independent performance verification: the ledger recomputes cash, positions and NAV from transactions and matches the broker; claude-2's FB52 auditor adds a second recomputation
- ✅ Kill-switch functionality: bot/killswitch.py with its tests; limits unchanged
- ✅ Restart recovery: ids from sources make re-runs harmless; a torn last line is moved aside (tests 22 and 23)
- ✅ Reliable market calendar: 3268 NYSE sessions 2015-01-01..2027-12-31 from Alpaca /v2/calendar (NYSE sessions, New York times)
- ❌ Explicit authorization to start the experiment: pending owner decision (request REQ-0002 in state/reality/approvals.jsonl); this upgrade does not start it

## Evidence behind each paper strategy

| Strategy | A backtest | B out-of-sample | C shadow forecasts | D paper trading | E real money |
|---|---|---|---|---|---|
| orb-pair@v1 | yes | yes (failed the bar) | no | yes | not authorized |
| skill-pack@v1 | yes | no | yes | yes | not authorized |
| core@v1 | yes | yes (failed the bar) | yes | yes | not authorized |

## Research contradictions

- H-006 is marked **alive** (the owner's decision) but its rule failed the FB40 out-of-sample standard on 4 Dec 2026 and the bots run it only as a shadow (Live rule: SPY+QQQ confirmed breakout, 20-day trend, 3x target)
- H-008 is marked **alive** (the owner's decision) but its rule failed the FB40 out-of-sample standard on 4 Dec 2026 and the bots run it only as a shadow (CORE: top 3 of 7 assets by 3/6/12-month momentum, vol cap, 10% band)

## Reality scorecard

- **Forecast accuracy**: Brier 0.534 over 137 prospective forecasts
- **Decision-rule compliance**: 23/23 entries within the $500 planned-risk rule; recurring mistakes: position carried overnight (4); risk-limit violation (2)
- **Execution realism**: measured paper slippage 3.17 bp a round trip vs 2.0 bp assumed; replay of 7 trades: idealized 147, simulated -58, actual 58
- **Portfolio reconciliation**: long-term RECONCILED (broker read 2026-12-22T03:19), day trader RECONCILED (broker read 2026-12-22T03:19)
- **Risk-limit compliance**: kill-switch limits unchanged and never loosened; no CRO stop tripped
- **Prediction calibration**: Brier 0.534 vs climatology 0.530 (NOT better than always forecasting the base rates)
- **Benchmark comparison**: long-term paper account 2026-11-12 to 2026-12-04 (time-weighted, from its own ledger): -7.76% broker view, -2.01% economic (with the uncredited PDBC distribution); SPY -3.84% over the same sessions; worst drawdown -8.02% / -7.35% vs SPY -8.89%. Three weeks: no conclusion about skill
- **Out-of-sample stability**: no strategy met the FB40 out-of-sample bar (best deflated Sharpe 0.26 day trading, 0.87 long-term, bar 0.95)
- **Data freshness**: FB46 data quality {'OK': 0, 'WARN': 56, 'FAIL': 1}, stale: ['AUDUSD=X', 'BIL', 'CL=F', 'DBC', 'DX-Y.NYB', 'EFA', 'EURUSD=X', 'FDFAX', 'FSCPX', 'FSDPX', 'FSELX', 'FSPTX', 'FSRBX', 'FSUTX', 'GBPUSD=X', 'GC=F', 'GLD', 'IEF', 'JPY=X', 'NAESX', 'PDBC', 'QQQ', 'SGOV', 'SPY', 'TLT', 'VBMFX', 'VDIGX', 'VEIEX', 'VEIPX', 'VFINX', 'VFITX', 'VGENX', 'VGHCX', 'VGPMX', 'VGSIX', 'VGTSX', 'VIGRX', 'VIMSX', 'VIPSX', 'VIVAX', 'VNQ', 'VUSTX', 'VWEHX', '^DJI', '^GSPC', '^IRX', '^IXIC', '^TNX', '^VIX']; broker data 2026-12-22T03:19:30Z
- **System uptime**: 17/59 workflows healthy at 2026-12-21T01:15:02+00:00
- **Cost of analysis**: not measured: GitHub does not report minutes per workflow to the repository; the reality checks run 1-3 minutes a weekday, no paid inference

_no claim that the Brain is improving: two to three weeks of paper evidence and no strategy above the out-of-sample bar_

## Risk warnings and upcoming catalysts

- 2026-12-22T18:00 UTC Treasury 19-Year 11-Month Bond auction (reopening) (confirmed; day trader (SPY/QQQ), long-term (core@v1 shadow))
- 2026-12-23T13:30 UTC Personal Income and Outlays, November 2026 (confirmed; day trader, long-term)
- FB46 health 2026-12-21T01:15: {'HEALTHY': 10, 'DEGRADED': 5, 'UNKNOWN': 2}

## System failures and blocked parts

- C21 Security master: **MISSING** - issuer vs security; share classes
- C25 Daily price history (three sources): **DUPLICATED** - no record of which price source and adjustment a decision used
- REALITY market data: PARTIAL - FB46 data quality: {'OK': 0, 'WARN': 56, 'FAIL': 1}; failing: ['PDBC']

## Your decisions on record

Your own words, with where you wrote them (`python -m bot.reality journal`):

- risk preference: "Do not place real-money orders." (PROJECT REALITY prompt (FB 55.0-62.0), owner's chat attachment, 5 Dec 2026 16:31 Rome)
- risk preference: "Do not launch my separate 30-day simulated investment experiment without authorization." (PROJECT REALITY prompt (FB 55.0-62.0), owner's chat attachment, 5 Dec 2026 16:31 Rome)
- risk preference: "Level E is not authorized by this prompt." (PROJECT REALITY prompt (FB 55.0-62.0), owner's chat attachment, 5 Dec 2026 16:31 Rome)
- investment objective: "I WANT TO KNOW THAT THE FINANCIAL BRAIN'S RESEARCH, TRADES, ACCOUNTING, AND PERFORMANCE CLAIMS ARE GROUNDED IN REAL EVIDENCE AND VALID CALCULATIONS." (PROJECT REALITY prompt (FB 55.0-62.0), owner's chat attachment, 5 Dec 2026 16:31 Rome)
- research priority: "THE PRIMARY GOAL IS TO MAKE THE FINANCIAL BRAIN MORE TRUSTWORTHY, CAPABLE, AND USEFUL." (PROJECT REALITY prompt (FB 55.0-62.0), owner's chat attachment, 5 Dec 2026 16:31 Rome)
- risk preference: "work exclusively with the bots' Alpaca paper accounts and the records in the vault and repo. Do NOT use the Robinhood connector or any personal brokerage account" (coordination message M-0016: claude-3's report of the owner's words of 5 Dec 2026 15:04-15:05 Rome (a relay, not a verbatim quote); relayed, not verbatim)
- research priority: "do this  [the owner's reply, with an attached excerpt of claude-1's report: "Not done: Treasury auctions, consensus, order-book execution, share-class/reorganization modelling, and anything confirmed on fresh data (forward testing only starts Monday)."]" (claude.ai chat with claude-1, Sun 6 Dec 2026 13:00 Rome (owner's message with the excerpt attached))

## Commands

Each runs real code: in a terminal `python -m bot.reality <command>`, or on GitHub: Actions -> *Reality checks* -> Run workflow, with the command as the input.

| You want to | Command |
|---|---|
| Analyze a company (as known on a date) | `analyze-company NVDA 2024-03-01` |
| Review the paper portfolios | `review-portfolio` |
| Check market news | `check-news` |
| Scan paper opportunities | `scan-opportunities` |
| Review trading performance | `review-performance` |
| Check agent health | `check-health` |
| Replay a decision | `replay-decision DT-2026-12-04-skill-pack-COST-1515` |
| Audit a strategy | `audit-strategy orb-pair@v1` |
| Verify portfolio accounting | `verify-accounting` |
| View pending research and approvals | `pending-research` |
| Approve a pending request (after you wrote it) | `approvals grant REQ-0001 "your words" "where" claude-1` |

## Related

- [[00 - PROJECT REALITY Command Center]]
- [[00 - Daily Market Intelligence]]
- [[00 - Financial Brain 40.0 Strategy Optimization]]
- [[00 - Financial Brain 46.0 Daily Health]]
