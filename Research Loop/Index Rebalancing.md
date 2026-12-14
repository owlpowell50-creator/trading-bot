---
categories:
  - "[[Research]]"
type: research-loop
title: "Index Rebalancing"
tags:
  - research-loop
  - index-rebalancing
generated: tools/indexrebal/note.py (never edit by hand)
updated: 2026-12-14
---

# Index rebalancing: additions, deletions, scheduled rebalances and month-end flows

> [!info] Research only (owner request, 14 Dec 2026). Nothing here trades, changes a bot or a limit, or marks an idea alive. A rule that passes is only a candidate for Claude 3's and the Auditor's review and the owner's grant.

Generated 2026-12-14T00:21:03Z from `state/indexrebal/`. Code: `tools/indexrebal/` (PLAYBOOK section 30).

## Strategy rules through the evidence pipeline

Each rule and its grid were fixed in code before any result existed, registered on the evidence registry and evaluated once: walk-forward choice to 2020, validation 2021-2022 and the holdout 2023 to 28 Nov 2025 never used to choose, costs 1x (and 0x/2x/3x), deflated Sharpe at the family and repository-wide trial counts, regimes, parameter surface. Dec 2025 on is replayed only. Benchmark SPY buy and hold; the account's locked limits apply (at most 80% in one ETF, so a rule that is 'all in SPY' holds 80% SPY and 20% cash).

| rule | verdict | frozen parameters | CAGR | Sharpe (SPY) | worst fall | holdout Sharpe (SPY) | Sharpe at 0x / 2x costs | deflated Sharpe family / global | trades |
|---|---|---|---|---|---|---|---|---|---|
| sp_add_run | not run yet | | | | | | | | |
| sp_del_rebound | not run yet | | | | | | | | |
| Russell reconstitution run-up (IWM before recon day) v1 | **rejected** | `days_before=25` | 9.2% vs 10.6% | 0.55 (0.54) | -45.4% | 0.93 (1.13) | 0.57 / 0.53 | 0.87 / 0.21 |  |
| Month-end pension rebalancing (stocks vs bonds) v1 | **rejected** | `days_left=3,gap=0.0` | 8.2% vs 10.6% | 0.51 (0.54) | -43.0% | 1.00 (1.13) | 0.66 / 0.35 | 0.69 / 0.17 |  |

Why:

- **Russell reconstitution run-up (IWM before recon day) v1** (indexrebal:russell_runup@v1:9fdf67f7b587c3c3): rejected. dsr_family_min: deflated Sharpe at 5 family trial(s) >= threshold (value 0.874, threshold 0.95); dsr_global_min: deflated Sharpe at 667 global trial(s) >= threshold (value 0.212, threshold 0.95); sharpe_gain_vs_benchmark_min: Sharpe minus the benchmark's Sharpe >= threshold (value 0.010, threshold 0.1); sharpe_diff_ci_level: lower end of the 95% block-bootstrap interval of the Sharpe difference > 0 (value -0.048, threshold 0.0).
  - Replay 2025-12-01 to 2026-12-09 (reported only, decides nothing): +13.36% vs SPY +6.69%.
- **Month-end pension rebalancing (stocks vs bonds) v1** (indexrebal:month_end_flows@v1:3cc2bee584ee7322): rejected. dsr_family_min: deflated Sharpe at 12 family trial(s) >= threshold (value 0.693, threshold 0.95); dsr_global_min: deflated Sharpe at 679 global trial(s) >= threshold (value 0.165, threshold 0.95); sharpe_gain_vs_benchmark_min: Sharpe minus the benchmark's Sharpe >= threshold (value -0.029, threshold 0.1); sharpe_diff_ci_level: lower end of the 95% block-bootstrap interval of the Sharpe difference > 0 (value -0.116, threshold 0.0).
  - Replay 2025-12-01 to 2026-12-09 (reported only, decides nothing): +3.87% vs SPY +6.69%.

## S&P 500 additions and deletions: event study

Not run yet (needs the GitHub price job).

## Scheduled rebalances and month-end flows: event studies

### Russell reconstitution (IWM minus SPY, around the reconstitution close)

26 reconstitutions since 2001; day 0 is the reconstitution day.

| era | 25 days before | 5 days before | recon day | 5 days after | 20 days after |
|---|---|---|---|---|---|
| all | +1.60% (t 3.0, p 0.003, n 26) | +0.46% (t 1.9, p 0.089, n 26) | +0.29% (t 2.2, p 0.050, n 26) | -0.76% (t -2.2, p 0.056, n 26) | -0.53% (t -0.7, p 0.412, n 26) |
| before 2007 | +2.41% (t 3.7, p 0.010, n 6) | +1.14% (t 2.3, p 0.089, n 6) | +0.53% (t 1.4, p 0.241, n 6) | -0.74% (t -0.7, p 0.587, n 6) | -1.25% (t -0.8, p 0.554, n 6) |
| 2007-2010 | +1.40% (t 1.1, p 0.436, n 4) | -0.60% (t -1.4, p 0.293, n 4) | +0.68% (t 2.9, p 0.097, n 4) | -1.54% (t -1.9, p 0.197, n 4) | +0.54% (t 0.5, p 0.721, n 4) |
| 2011-2015 | +1.70% (t 2.2, p 0.080, n 5) | +0.65% (t 2.4, p 0.074, n 5) | +0.21% (t 1.2, p 0.362, n 5) | +0.04% (t 0.1, p 0.955, n 5) | -1.72% (t -1.4, p 0.298, n 5) |
| 2016-2020 | +1.35% (t 1.6, p 0.235, n 5) | +0.28% (t 0.8, p 0.450, n 5) | +0.04% (t 0.2, p 0.852, n 5) | -0.66% (t -1.9, p 0.154, n 5) | -0.36% (t -0.6, p 0.504, n 5) |
| 2021-2025 | -0.56% (t -0.4, p 0.667, n 5) | -0.20% (t -0.4, p 0.565, n 5) | -0.14% (t -0.5, p 0.542, n 5) | -0.55% (t -0.6, p 0.747, n 5) | +1.12% (t 0.4, p 0.554, n 5) |
| Dec 2025 on (replay only) | +9.10% (t n/a, p n/a, n 1) | +3.73% (t n/a, p n/a, n 1) | +1.03% (t n/a, p n/a, n 1) | -3.34% (t n/a, p n/a, n 1) | -3.71% (t n/a, p n/a, n 1) |

### S&P quarterly rebalance: Equal weight (RSP) minus SPY, around the third Friday of Mar/Jun/Sep/Dec

| era | 5 days before | third Friday | next day | 5 days after |
|---|---|---|---|---|
| all | -0.04% (t -0.5, p 0.399, n 92) | -0.00% (t -0.1, p 0.457, n 92) | -0.13% (t -2.9, p 0.001, n 92) | -0.07% (t -0.9, p 0.442, n 92) |
| before 2007 | +0.21% (t 2.6, p 0.042, n 13) | +0.13% (t 2.1, p 0.072, n 13) | -0.16% (t -2.3, p 0.033, n 13) | +0.02% (t 0.2, p 0.910, n 13) |
| 2007-2010 | +0.29% (t 1.2, p 0.220, n 16) | +0.01% (t 0.1, p 0.943, n 16) | -0.13% (t -0.7, p 0.547, n 16) | -0.22% (t -0.9, p 0.285, n 16) |
| 2011-2015 | +0.01% (t 0.2, p 0.764, n 20) | +0.05% (t 1.5, p 0.228, n 20) | -0.07% (t -2.4, p 0.034, n 20) | -0.05% (t -0.5, p 0.632, n 20) |
| 2016-2020 | -0.20% (t -1.0, p 0.192, n 20) | +0.03% (t 0.5, p 0.458, n 20) | -0.19% (t -2.0, p 0.106, n 20) | -0.17% (t -1.0, p 0.870, n 20) |
| 2021-2025 | -0.39% (t -1.6, p 0.155, n 19) | -0.09% (t -1.1, p 0.337, n 19) | -0.12% (t -1.3, p 0.163, n 19) | -0.11% (t -0.8, p 0.274, n 19) |
| Dec 2025 on (replay only) | -0.04% (t -0.1, p 0.924, n 4) | -0.44% (t -3.2, p 0.048, n 4) | -0.08% (t -0.2, p 0.866, n 4) | +0.69% (t 0.7, p 0.505, n 4) |

### S&P quarterly rebalance: Mid caps (MDY) minus SPY, around the third Friday of Mar/Jun/Sep/Dec

| era | 5 days before | third Friday | next day | 5 days after |
|---|---|---|---|---|
| all | -0.22% (t -1.9, p 0.054, n 124) | -0.09% (t -2.2, p 0.033, n 124) | -0.05% (t -0.9, p 0.586, n 124) | +0.11% (t 1.1, p 0.190, n 124) |
| before 2007 | -0.43% (t -2.7, p 0.027, n 45) | -0.12% (t -1.4, p 0.081, n 45) | -0.07% (t -0.6, p 0.545, n 45) | +0.28% (t 1.7, p 0.055, n 45) |
| 2007-2010 | +0.91% (t 2.5, p 0.024, n 16) | -0.23% (t -3.0, p 0.011, n 16) | -0.01% (t -0.1, p 0.959, n 16) | -0.12% (t -0.4, p 0.695, n 16) |
| 2011-2015 | -0.13% (t -0.8, p 0.506, n 20) | +0.04% (t 0.5, p 0.695, n 20) | -0.00% (t -0.0, p 0.900, n 20) | +0.01% (t 0.0, p 0.943, n 20) |
| 2016-2020 | -0.36% (t -1.5, p 0.082, n 20) | +0.05% (t 0.9, p 0.360, n 20) | -0.03% (t -0.3, p 0.826, n 20) | +0.03% (t 0.1, p 0.561, n 20) |
| 2021-2025 | -0.70% (t -1.7, p 0.118, n 19) | -0.17% (t -1.2, p 0.212, n 19) | -0.12% (t -0.8, p 0.453, n 19) | -0.07% (t -0.4, p 0.647, n 19) |
| Dec 2025 on (replay only) | +0.05% (t 0.1, p 0.924, n 4) | -0.28% (t -1.5, p 0.240, n 4) | +0.09% (t 0.2, p 0.855, n 4) | +0.81% (t 0.7, p 0.537, n 4) |

### Month-end flows: SPY around the month's last trading day

Abnormal = SPY's return minus its own average daily return over trading days -280 to -31. Split by the pension-rebalancing signal: SPY's month-to-date return minus IEF's, three trading days before month-end.

| signal | n | last 3 days (-2..0) | last day | first 3 days of next month |
|---|---|---|---|---|
| bonds ahead >2% | 63 | +0.61% (t 1.9, n 63) | +0.21% (t 1.2, n 63) | +0.06% (t 0.2, n 63) |
| stocks ahead >2% | 115 | -0.28% (t -2.5, n 115) | -0.22% (t -3.4, n 115) | +0.26% (t 1.6, n 115) |
| within 2% | 107 | +0.05% (t 0.4, n 107) | -0.11% (t -1.3, n 107) | +0.14% (t 0.8, n 107) |

## Data and its limits

- Events: the English Wikipedia table 'Historical components of the S&P 500' (CC BY-SA 4.0; revision in `data/indexrebal/source/revisions.json`), parsed into `data/indexrebal/sp500_changes.csv`. Announcement date = the date of the S&P Dow Jones Indices release the row cites. The table is essentially complete from 2007; earlier decades rest on the published studies (Shleifer 1986; Patel & Welch 2017; Greenwood & Sammon 2025, who report the addition effect falling from about 7.4% in the 1990s to under 1% in the last decade).
- Prices: Yahoo daily bars fetched in GitHub Actions and kept only in the Actions cache; the repository holds our own statistics, not the prices.
- Survivorship: a stock is in the study only if Yahoo still serves it under a matching company name (tickers are reused; a name check refuses the wrong company). Companies later acquired or delisted drop out, which biases the deletion results most. 
- Russell and S&P quarterly dates come from the published rules (`tools/indexrebal/calendar.py`); FTSE Russell's and S&P's membership files are licensed and not used, so the Russell test is at the ETF level only.
- Not covered: other indexes' single-stock changes (no free structured history was found: Wikipedia has none for the Nasdaq-100, S&P 400 or 600), intraday auction imbalances (paid data).

## Related

- [[00 - Research Loop]]
- [[Strategy Library]]
- [[A rule picked from many tests will do worse live]]

