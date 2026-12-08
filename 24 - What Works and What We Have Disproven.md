---
type: research
categories:
  - "[[Research]]"
  - "[[Decisions]]"
updated: 2026-12-08
generated: tools/what_works.py
sources:
  - state/hypotheses.json
  - state/learn/challengers.jsonl
  - state/fb46/lab_registry.jsonl
  - state/titan/experiments.jsonl
  - state/fb70/registry.jsonl
  - state/fb71/registry.jsonl
  - state/fb64/registry.jsonl
  - state/fb691/registry.jsonl
  - state/evolution_robustness.json
  - state/daytrade_ecosystem.json
  - state/orb_research.json
  - state/backtest_results.json
tags:
  - trading-bot
  - research
---

# 24 - What Works and What We Have Disproven

What 213 recorded research entries in 12 registries say, as of 8 Dec 2026. Every figure and every reason below is copied from a registry record by `tools/what_works.py`; nothing on this page is a new result or a new verdict.

> [!failure] Nothing has passed the evidence bar
> No registry records a strategy as passing. 5 competitions were run and 5 of them list no eligible track.
> The bar, quoted from the registry record `fb40 FB40-PROTOCOL`: "deflated Sharpe ratio (probability the true Sharpe beats the best of N pure-luck tracks) >= 0.95 against cash, N = every candidate track compared for that bot in this competition and in the 3 Dec family ranking (the repo's existing skill bar, PLAYBOOK section 11)"
> Both bots are in cash because no candidate met the bar: day-trader `no-trade` and long-term `cash` since 4 Dec 2026 (`state/strategy_config.json`).

## What has passed the evidence bar

Nothing. No competition lists an eligible track, no lab experiment was promoted and no challenger was recommended.

The paper policy in force, in the policy record's own words:

- day-trader `no-trade` since 4 Dec 2026: Financial Brain 40.0: no day-trading candidate met the pre-registered standard (FB40-PROTOCOL). Best out-of-sample deflated Sharpe 0.26 against the 0.95 bar; the live ORB pair rule failed the independent risk review (3 of 11 checks) and its walk-forward family track loses at double costs; the skill pack core loses on history. The ORB pair and the skill pack continue every session as experimental shadow trials (decisions journaled, no orders). (evidence: `FB40-DT@2026-12-02`)
- long-term `cash` since 4 Dec 2026: Financial Brain 40.0: no long-term candidate met the pre-registered standard. Best out-of-sample deflated Sharpe 0.870 (technology family) and 0.855 for the live rule's family against the 0.95 bar; the S&P 500 fund fell 51% (outside the 25% limit). The bot holds its T-bill cash fund; the momentum rotation continues as an experimental shadow portfolio (simulated from closing prices, no orders). (evidence: `FB40-LT@2026-12-01`)

Marked *alive* in the ledger. That is the owner's mark of an adopted rule, not a test result, and this page does not turn it into one:

- [[H-006]] Live rule: SPY+QQQ confirmed breakout, 20-day trend, 3x target. Recorded reason: survived the breaker tests. Recorded evidence: last 30%: +0.138R; at 2x costs +0.082R.
- [[H-008]] CORE: top 3 of 7 assets by 3/6/12-month momentum, vol cap, 10% band. Recorded reason: paper trading since 12 Nov. Recorded evidence: 1987-2026 about 9.6%/yr, worst fall -17.6% (month-end).

25 mechanism tests and audits are recorded as supported (listed under *Open or without a verdict*). A supported mechanism is a finding about companies or about the research records; it is not a trading rule that met the bar.

## Closest candidates

Every track a competition scored, nearest to the bar first. Each number is the competition record's own; the bar is the deflated Sharpe test quoted at the top of this page.

| Track | What it is | Scored in | Sharpe | Deflated Sharpe | Bar | Short by | Worst fall |
|---|---|---|---|---|---|---|---|
| tech (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.626 | 0.87 | 0.95 | 0.08 | -21.5% |
| livecore (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.613 | 0.855 | 0.95 | 0.095 | -16.9% |
| momentum (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.608 | 0.849 | 0.95 | 0.101 | -24.4% |
| growth (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.598 | 0.836 | 0.95 | 0.114 | -29.4% |
| B2 live ORB pair rule (exact replay, in-sample) | the bot's current rule, replayed (a reference) | `FB40-DT@2026-12-02` | 0.93 | 0.83 | 0.95 | 0.12 | -8.9% |
| P3 equal-weight 7 asset classes (the live rule's universe) | passive benchmark | `FB40-LT@2026-12-01` | 0.577 | 0.809 | 0.95 | 0.141 | -31.6% |
| P2 60/40 (S&P 500 fund / 5-10y Treasuries) | passive benchmark | `FB40-LT@2026-12-01` | 0.556 | 0.778 | 0.95 | 0.172 | -30.4% |
| semis (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.553 | 0.772 | 0.95 | 0.178 | -19.2% |
| macro (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.515 | 0.71 | 0.95 | 0.24 | -22.4% |
| multifactor (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.512 | 0.704 | 0.95 | 0.246 | -36.0% |
| quant (family walk-forward) | walk-forward family | `FB40-LT@2026-12-01` | 0.491 | 0.665 | 0.95 | 0.285 | -24.9% |
| P1 S&P 500 fund (buy and hold) | passive benchmark | `FB40-LT@2026-12-01` | 0.483 | 0.649 | 0.95 | 0.301 | -51.0% |

> [!info]- The whole standard a track has to meet, in the words of `fb40 FB40-PROTOCOL`
> - E1 out of sample: a walk-forward out-of-sample track of at least 10 years, chosen each period from earlier data only by a rule fixed before its results
> - E2 luck adjusted: deflated Sharpe ratio (probability the true Sharpe beats the best of N pure-luck tracks) >= 0.95 against cash, N = every candidate track compared for that bot in this competition and in the 3 Dec family ranking (the repo's existing skill bar, PLAYBOOK section 11)
> - E3 baseline: day trader: beats no-trade (cash) after costs (= E2); long-term: out-of-sample Sharpe at least the passive S&P 500 fund's over the same months
> - E4 risk limits: worst out-of-sample fall inside the bot's existing limit (long-term 25% halt; day trader 8% kill-switch drawdown at live size)
> - E5 costs and bad years: positive after doubling costs, and no single calendar year worse than -25% (PLAYBOOK rule 5)
> - E6 risk review: passes every check of the independent risk review (bot/learn/evaluate.py risk_review)
> - E7 prospective: live or shadow paper trades, if any, not inconsistent with its expectation (z >= -1.96)

Still marked as under test in their registry, with their own recorded numbers:

- [[H-007]] Skill-pack time machine (third-party breakout filter). **testing:** too few decisions to judge. **Evidence:** 22 breakouts checked 24 Nov, 0 taken. *(state/hypotheses.json H-007; Hypotheses/H-007.md)*
- [[H-024]] Turn of the month: hold SPY from the last trading day of the month to the third trading day of the next. **testing:** Passed all four pre-registered kill tests (written before the test): per day held it beats buy-and-hold in both halves, the last 30% and at double costs; beats buy-and-hold in 2008, 2020 and 2022; both neighbouring windows hold up. But the edge is weak and shrinking: the excess over buy-and-hold has t=1.89 over 1993-2026 and only t=0.58 in the last 30%, and the effect has been public since 1987.… **Evidence:** SPY adjclose 1993-02..2026-11, 406 windows (close of last day -> close of 3rd day), 4 bp round trip (double the 2.04 bp measured). In-window vs buy-and-hold, bp per day held: full 10.8 vs 4.7; first half 11.2 vs 3.7; second half 10.4 vs 5.7; last 30% (from 2016-09-29) 9.4 vs 6.0. Excess t: 1.89 ful… *(state/hypotheses.json H-024; Hypotheses/H-024.md)*
- [[H-025]] Technology sector trend timing: hold the tech fund while it is above its 250-day average, else intermediate Treasuries. **testing:** Survival-ecosystem pick (3 Dec 2026): best walk-forward family in both seeds, before and after tax; not yet a proven edge (deflated Sharpe 88%, below the 95% bar). **Evidence:** 1999-2026 out of sample: Sharpe 0.63 (seed 11: 0.60), +9.2% a year, worst fall -21.5%; after tax 0.37, +6.1%; 2017-2026 +15.3% a year vs S&P 500 fund +13.9%; see 21 - Best Strategies. *(state/hypotheses.json H-025; Hypotheses/H-025.md)*
- [[H-026]] Growth-fund momentum: hold the top 1-3 growth funds (Nasdaq-100, tech, semis, growth index) by ~9-month return while it is positive. **testing:** Survival-ecosystem pick (3 Dec 2026): third on the two-seed average (near-tie with momentum); not yet a proven edge (deflated Sharpe 84%). **Evidence:** 1999-2026 out of sample: Sharpe 0.60 (seed 11: 0.58), +9.2% a year, worst fall -29.4%; after tax 0.33, +5.7%; see 21 - Best Strategies. *(state/hypotheses.json H-026; Hypotheses/H-026.md)*
- [[H-043]] Trend-pullback swing setup on S&P 500 stocks (FB41 trend_pullback@1). **testing:** not supported: average +0.03R with a 95% range from -0.15R to +0.22R; negative in 2023-2026 and at double costs. **Evidence:** 983 trades: mean +0.032R (95% -0.146..+0.217), 2016-2022 +0.093R, 2023-2026 -0.023R, double costs -0.029R. FB41 opportunity agent (claude-2), pre-registered replay OPP-HISTORY-PROTOCOL-1, state/opportunity/base_rates.json, 5 Dec 2026; S&P 500 stocks 2016-2026, current members only (survivorship-bia… *(state/hypotheses.json H-043; Hypotheses/H-043.md)*
- [[H-045]] Oversold-in-an-uptrend swing setup on S&P 500 stocks (FB41 oversold_uptrend@1). **testing:** not supported: average +0.10R with a 95% range from -0.08R to +0.29R, all of it from 2023-2026 (+0.00R in 2016-2022); +0.04R at double costs. **Evidence:** 598 trades: mean +0.103R (95% -0.075..+0.289), 2016-2022 +0.002R, 2023-2026 +0.200R, double costs +0.044R. FB41 opportunity agent (claude-2), pre-registered replay OPP-HISTORY-PROTOCOL-1, state/opportunity/base_rates.json, 5 Dec 2026; S&P 500 stocks 2016-2026, current members only (survivorship-bia… *(state/hypotheses.json H-045; Hypotheses/H-045.md)*
- [[H-047]] Relative momentum only: CORE without the must-beat-T-bills hurdle (always hold the top 3 risky assets, same inverse-vol weights, vol cap and band). **testing:** Survived all five pre-registered kill tests (K1 duplicate, K2 both halves, K3 last 30%, K4 double costs, K5 worst years), but only by small margins: Sharpe +0.01 to +0.05, bootstrap p(beat CORE)=0.88 with a 5th-percentile CAGR gap of -0.19 pt/yr. Costs: worse 2022 (-10.8% vs -6.9%) and a slightly deeper worst fall (-18.1% vs -17.6%). Not an adoption case; owner decides. Research desk 2026-12-08. **Evidence:** data/history.csv 1987-01-30..2026-12-08, live settings (vol cap 22.3%, max 60%, band 10%, 10 bp). Sharpe CORE vs REL: full 0.69 vs 0.71 (CAGR 9.46 vs 9.90, DD -17.6 vs -18.1); first half to 2006-12-22 0.81 vs 0.82; second half 0.64 vs 0.66; last 30% from 2014-12-16 0.56 vs 0.61; 2x costs 0.65 vs 0.… *(state/hypotheses.json H-047; Hypotheses/H-047.md)*
- `H71-0002` Short-term and maturing debt decides who pays for a rate rise first. **EVIDENCE INCOMPLETE:** not ready: the evidence the mechanism needs is not in an allowed source; file a data request. *(state/fb71/registry.jsonl record 93)*
- `H71-0003` The big cloud companies' capital spending is the chip makers' revenue in the same year. **CHALLENGED:** supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test. *(state/fb71/registry.jsonl record 106)*
- `H71-0006` When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year. **CHALLENGED:** supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test. *(state/fb71/registry.jsonl record 153)*
- `H71-0007` Strong results can still disappoint when expectations were higher. **EVIDENCE INCOMPLETE:** still too few point-in-time estimates (1) to test the mechanism. *(state/fb71/registry.jsonl record 184)*

## What is disproven (85 entries)

Rejected by the registry that holds the entry: the idea failed the test its registry set. Some were shown to lose or to be a data error; others only did not clear a bar, which is weaker than being shown false. Neither is traded, and neither is retested without a new reason. The reason and the evidence are that record's own words, shortened where long; the place in brackets is where the full record is.

### Long-term (29)

> [!failure]- hypothesis ledger: 24 rejected
> - [[H-009]] Ensemble of 12 CORE variants; 2-asset or no-bond versions. **Why:** less return, not safer. **Evidence:** backtest. *(state/hypotheses.json H-009; Hypotheses/H-009.md)*
> - [[H-010]] Crash brake below the 100/150/200-day average. **Why:** whipsaw. **Evidence:** -1.5 to -4 pts/yr. *(state/hypotheses.json H-010; Hypotheses/H-010.md)*
> - [[H-011]] Faster re-entry after a crash. **Why:** lower growth, deeper falls. **Evidence:** backtest. *(state/hypotheses.json H-011; Hypotheses/H-011.md)*
> - [[H-012]] Skip a pick correlated above 0.8 with a better one. **Why:** fails crises and recent years. **Evidence:** COVID -9.5% vs +0.7%; bootstrap 49.5%. *(state/hypotheses.json H-012; Hypotheses/H-012.md)*
> - [[H-013]] Rank by momentum per unit of risk. **Why:** failed the both-halves rule. **Evidence:** statistical review. *(state/hypotheses.json H-013; Hypotheses/H-013.md)*
> - [[H-014]] Park cash in Treasuries. **Why:** failed the both-halves rule. **Evidence:** statistical review. *(state/hypotheses.json H-014; Hypotheses/H-014.md)*
> - [[H-015]] Skip-month momentum. **Why:** failed the both-halves rule. **Evidence:** statistical review. *(state/hypotheses.json H-015; Hypotheses/H-015.md)*
> - [[H-016]] Drawdown cut. **Why:** failed the both-halves rule. **Evidence:** statistical review. *(state/hypotheses.json H-016; Hypotheses/H-016.md)*
> - [[H-017]] Two tranches (month-end + mid-month). **Why:** bootstrap 28%. **Evidence:** risk review. *(state/hypotheses.json H-017; Hypotheses/H-017.md)*
> - [[H-018]] Three crash guards (deep, fast falls only). **Why:** costs 0.6-1.4 pts/yr, bootstrap 0%. **Evidence:** risk review. *(state/hypotheses.json H-018; Hypotheses/H-018.md)*
> - [[H-019]] Bar real estate and long bonds from entering while T-bill yields are rising (hiking-cycle filter). **Why:** passed the three breaker tests but failed the both-halves rule: it cost 0.5 pt/yr in 1997-2018 (REITs boomed in the 2004-06 hiking cycle; -8.1 pts in 2006); the gain is concentrated in 2018-2022 and shrinks at other thresholds - looks fitted to the recent regime. **Evidence:** CORE vs filter (IRX +0.25pt over 6m bars REIT/LONGBONDS), 1997-2026: full CAGR 9.93% vs 9.70%; first 70% 10.11% vs 9.61%; last 30% (from 2018-01-23) 9.53% vs 9.94%, maxDD -14.4% vs -12.1%; last 30% at 2x costs 8.94% vs 9.38%; 2008 +20.0% both; 2020 +9.3% both; 2022 -7.2% vs -6.4% (2x costs); thresholds 0.5pt/12m: last-30% gain only +0.05-0.06 pt. *(state/hypotheses.json H-019; Hypotheses/H-019.md)*
> - [[H-023]] Evolution ecosystem watchlist: 20 best-scoring simulated bots chosen before 2017. **Why:** Sealed test 2017-2026: median +6.5%/yr vs S&P 500 fund +14.4%/yr; 1 of 20 beat it; none passed the deflated Sharpe bar (best 75% vs 95%). Same result with a second seed (+6.7%/yr, 1 of 20) and 100,000 bots (+5.3%/yr, 0 of 20). **Evidence:** pre-2017 median +12.2%/yr; diversified 10 Sharpe 1.32 -> 0.52; see Evolution/05 - Research Findings.md and Evolution/10 - Robustness.md. *(state/hypotheses.json H-023; Hypotheses/H-023.md)*
> - [[H-027]] MACD on daily closes across asset classes (long-term). **Why:** Steady but clearly below the live CORE rule's family in both seeds; no reason to switch. **Evidence:** Walk-forward rank 11 of 34: Sharpe 0.46 (seed 11: 0.43), +6.4% a year, worst fall -17.5%; live CORE family 0.61/0.60. *(state/hypotheses.json H-027; Hypotheses/H-027.md)*
> - [[H-028]] Stochastic oscillator on daily closes (long-term). **Why:** Far below the benchmark and the live rule in both seeds. **Evidence:** Walk-forward rank 24 of 34: Sharpe 0.27 (seed 11: 0.36), +3.9% a year, worst fall -26.0%; S&P 500 fund 0.41, +7.2%. *(state/hypotheses.json H-028; Hypotheses/H-028.md)*
> - [[H-029]] RSI on daily closes, reversion (Connors RSI-2 style) or momentum (long-term). **Why:** Below cash after tax and far below the benchmark. **Evidence:** Walk-forward rank 27 of 34: Sharpe 0.20 (seed 11: 0.17), +3.1% a year, worst fall -26.3%; after tax +0.9% a year vs cash +2.0%. *(state/hypotheses.json H-029; Hypotheses/H-029.md)*
> - [[H-030]] Rip Van Winkle: buy a fixed mix once and hold it, rebalancing every 1-10 years or never. **Why:** A fixed mix slept on did worse than holding the S&P 500 fund alone. **Evidence:** Walk-forward rank 28 of 34: Sharpe 0.16 (seed 11: 0.19), +3.2% a year, worst fall -42.4% vs S&P 500 fund 0.41, +7.2%. *(state/hypotheses.json H-030; Hypotheses/H-030.md)*
> - [[H-031]] Wash-sale-aware tax-loss harvesting of a fixed mix (sell losers, buy a substitute fund, never rebuy within 30 days). **Why:** Fails the worst-fall rule (-55.7%, limit -50%); it is the most tax-efficient species, so the idea is worth keeping for a taxable account, not as a strategy on its own. **Evidence:** Walk-forward Sharpe 0.34 (both seeds), +6.0% a year; after tax rank 7 (0.30); median bot 6.2% before tax and 5.6% after, no wash-sale losses. *(state/hypotheses.json H-031; Hypotheses/H-031.md)*
> - [[H-037]] Pre-holiday drift: hold SPY on the trading day before US market holidays. **Why:** Failed a pre-registered kill test (written before the test): at double costs the close-to-close version did not beat buy-and-hold per day held in the first half of 1993-2026 (3.66 vs 3.67 bp), and the open-to-close version lost to buy-and-hold in every period. Over the full history the excess is not significant (t=0.83, 303 cases). Agrees with Ko & Yang (Critical Finance Review 2024): out of sample the pre-holiday premium survives only in small firms, not large caps like SPY. Even if real, it w… **Evidence:** SPY adjclose 1993-02..2026-11, 303 scheduled pre-holiday days (weekday NYSE closures; 9/11 2001 and Sandy 2012 excluded as unknowable in advance), 4 bp round trip (double the 2.05 bp measured). Net bp per day held vs buy-and-hold: A close-to-close full 5.2 vs 4.7; first half (to 2010-01) 3.7 vs 3.7 (FAIL); second half 6.7 vs 5.7; last 30% (from 20… *(state/hypotheses.json H-037; Hypotheses/H-037.md)*
> - [[H-038]] Treasury momentum overlay: hold TLT only when its 6-month return beats T-bills (long-term bot add-on). **Why:** Failed 4 of 6 pre-registered kill tests (written before the test). It mostly duplicates CORE: the overlay changed CORE's long-bond weight in only 36 of 480 month-ends (8%, kill line 15%), because CORE already holds 20y+ Treasuries only when their 3/6/12-month score beats T-bills. Added to CORE it lowered the Sharpe ratio over the full history (0.66 vs 0.69), in the first half (0.74 vs 0.81) and at double costs (0.62 vs 0.65); it tied in the second half (0.64) and was a hair better in the last 3… **Evidence:** data/history.csv, 1987-01 to 2026-12-04, live CORE settings (vol cap 22.3%, max weight 60%, 10% no-trade band, 10 bp cost; 20 bp for double costs), signal at month-end close, trade next close (no look-ahead). Sharpe over T-bills, CORE vs CORE+overlay: full 0.69/0.66 (CAGR 9.48%/9.18%, max DD -17.6%/-17.3%); H1 1987-2006-12 0.81/0.74; H2 0.64/0.64;… *(state/hypotheses.json H-038; Hypotheses/H-038.md)*
> - [[H-040]] Stock picking on quality, value and free cash flow (ROE, gross profit / assets, low accruals, earnings / price, book / price, free cash flow / price): top 20% of the 1,000 most traded US stocks, mont… **Why:** Financial Brain 40.0 addendum (rules written before the data, FB40-PROTOCOL-A1), Jan 2017 - Nov 2026, delisted stocks included where matched to an SEC filer, SEC values only after their first filing, 20 bp per unit of turnover. Beat the equal-weight universe but not the S&P 500 fund, with a deeper worst fall than the 25% limit allows. **Evidence:** Sharpe 0.54 vs 0.79 for the S&P 500 fund over the same months; 12.0% a year vs 14.4%; worst fall -32.8%; deflated Sharpe 0.31 (bar 0.95); equal-weight universe 10.8% a year. Limits: 10 years only; survivorship reduced, not removed (349 delisted stocks matched, 696 not); luck adjustment N=40; 2 looks at the window (a first run had a tag-merge bug,… *(state/hypotheses.json H-040; Hypotheses/H-040.md)*
> - [[H-041]] Stock picking on growth, profitability and resilience (revenue growth, gross profit / assets, ROE, low liabilities / assets): top 20% of the 1,000 most traded US stocks, monthly. **Why:** Financial Brain 40.0 addendum (rules written before the data, FB40-PROTOCOL-A1), Jan 2017 - Nov 2026, delisted stocks included where matched to an SEC filer, SEC values only after their first filing, 20 bp per unit of turnover. Matched the S&P 500 fund's return with more risk: lower Sharpe, a worst fall past the 25% limit and a -26% year. **Evidence:** Sharpe 0.63 vs 0.79; 13.6% a year vs 14.4% (difference 0.0 points a year, p 0.49); worst fall -33.0%; worst year -26.1%; deflated Sharpe 0.41. Limits: 10 years only; survivorship reduced, not removed (349 delisted stocks matched, 696 not); luck adjustment N=40; 2 looks at the window (a first run had a tag-merge bug, fixed and disclosed). Independe… *(state/hypotheses.json H-041; Hypotheses/H-041.md)*
> - [[H-042]] Low-volatility stock picking: the 20% of the 1,000 most traded US stocks with the lowest 12-month volatility, monthly. **Why:** Financial Brain 40.0 addendum (rules written before the data, FB40-PROTOCOL-A1), Jan 2017 - Nov 2026, delisted stocks included where matched to an SEC filer, SEC values only after their first filing, 20 bp per unit of turnover. Smaller falls but far less return than the S&P 500 fund: below the benchmark's Sharpe. **Evidence:** Sharpe 0.52 vs 0.79; 9.1% a year vs 14.4%; worst fall -22.2%; worst year -7.9%; deflated Sharpe 0.28. Limits: 10 years only; survivorship reduced, not removed (349 delisted stocks matched, 696 not); luck adjustment N=40; 2 looks at the window (a first run had a tag-merge bug, fixed and disclosed). Independently re-scored by claude-2 (T-005, coordi… *(state/hypotheses.json H-042; Hypotheses/H-042.md)*
> - [[H-044]] Compression-breakout swing setup on S&P 500 stocks (FB41 compression_breakout@1). **Why:** loses money even on a survivorship-biased universe: -0.20R a trade, -0.46R in 2023-2026, -0.25R at double costs. **Evidence:** 84 trades: mean -0.199R (95% -0.597..+0.281), 2016-2022 -0.117R, 2023-2026 -0.462R, double costs -0.246R. FB41 opportunity agent (claude-2), pre-registered replay OPP-HISTORY-PROTOCOL-1, state/opportunity/base_rates.json, 5 Dec 2026; S&P 500 stocks 2016-2026, current members only (survivorship-biased in the rule's favour). *(state/hypotheses.json H-044; Hypotheses/H-044.md)*
> - [[H-046]] Trend-aligned chart buy signal on S&P 500 stocks, daily + weekly (FB45 ta-signal@1). **Why:** no edge: about zero per trade before costs and negative at double costs; BUY stocks did worse than the average stock afterwards. **Evidence:** 1547 trades 2016-2026: mean -0.004R (95% -0.146..+0.129), double costs -0.070R, win share 35%; 20 sessions after a BUY the stock trailed the average S&P 500 stock by 0.38% (n=2319). FB45 Technical Market Analyst (claude-2), pre-registered replay TA-HISTORY-PROTOCOL-1, state/technical/backtest.json, 5 Dec 2026; current S&P 500 members (survivorship… *(state/hypotheses.json H-046; Hypotheses/H-046.md)*

- `FB40-LT@2026-12-01` long-term: strategy competition. **Why:** eligible: [] of 37 scored tracks. **Evidence:** best: tech (family walk-forward): Sharpe 0.63, deflated Sharpe 0.87, worst fall -21.5%. *(state/learn/challengers.jsonl record 17)*
- `FB40-FACTORS@2026-11` long-term: single-stock factors (F1-F3). **Why:** eligible: [] of 3 scored tracks. **Evidence:** best: F2 growth + profitability + resilience: Sharpe 0.63, deflated Sharpe 0.41, worst fall -33.0%. *(state/learn/challengers.jsonl record 22)*
- `FB40-FACTORS-FB691@2026-11` long-term: single-stock factors (F1-F3), repaired data. **Why:** eligible: [] of 3 scored tracks. **Evidence:** best: F2 growth + profitability + resilience: Sharpe 0.62, deflated Sharpe 0.40, worst fall -33.1%. *(state/learn/challengers.jsonl record 26)*

- `LAB-46-001` S&P 500 with a moving-average trend filter (challenger) vs buy-and-hold (champion). **Verdict:** KEEP THE CHAMPION: the challenger did not meet the pre-registered promotion rule. **Evidence:** out-of-sample Sharpe 0.69 vs 0.87 (needs +0.10); 95% interval of the difference -0.38 to +0.07 (must exclude 0); deflated Sharpe 0.99 (needs 0.95); worst fall -22.1% vs -23.9%. *(state/fb46/lab_registry.jsonl record 8)*

- `FB691-evaluation-look-3` FB40 stock factors scored again on repaired SEC data: v2 (primary: identity repair + point-in-time operating status); v2-spac (identity repair only); v2.1 (v2 + stale concepts + share counts); v1f (f… **Why:** eligible_primary: []. **Evidence:** F1 quality + value + free cash flow: deflated Sharpe 0.293; F2 growth + profitability + resilience: deflated Sharpe 0.395; F3 low volatility: deflated Sharpe 0.283. *(state/fb691/registry.jsonl record 14; state/fb691/evaluation.json)*

### Day-trading (22)

> [!failure]- hypothesis ledger: 14 rejected
> - [[H-001]] Opening-range breakout on SPY/QQQ, 1.5x target. **Why:** no edge after costs. **Evidence:** 5,352 trades 2016-2026: -0.021R/trade, PF 0.96. *(state/hypotheses.json H-001; Hypotheses/H-001.md)*
> - [[H-002]] SPY and QQQ must break the same way (first version). **Why:** look-ahead: used information not known at entry. **Evidence:** +0.065R with hindsight; honest -0.055R / +0.039R. *(state/hypotheses.json H-002; Hypotheses/H-002.md)*
> - [[H-003]] Stop at the middle of the opening range. **Why:** worse in every test. **Evidence:** statistical review. *(state/hypotheses.json H-003; Hypotheses/H-003.md)*
> - [[H-004]] Narrow/wide range, gap, time-of-day, volatility-regime and mean-reversion filters. **Why:** none improved both halves. **Evidence:** statistical review. *(state/hypotheses.json H-004; Hypotheses/H-004.md)*
> - [[H-005]] Live rule on DIA and IWM. **Why:** loses on both. **Evidence:** -0.028R / -0.004R. *(state/hypotheses.json H-005; Hypotheses/H-005.md)*
> - [[H-020]] Intraday momentum: the move to 10:00 sets the direction of the last half hour (SPY/QQQ). **Why:** failed: not positive in both halves; loses in the last 30% of history; loses there at double costs; 2022 at double costs worse than -20R. **Evidence:** 5476 trades 2016-now, -0.022R (1R = 1% of price), 2016-20 -0.011R, 2021-now -0.031R; last 30% -0.024R, at 2x costs -0.044R; correlation with the live rule -0.01528904137308697. *(state/hypotheses.json H-020; Hypotheses/H-020.md)*
> - [[H-021]] Overnight drift: hold SPY/QQQ from the close to the next open. **Why:** failed: 2022 at double costs worse than -20R. **Evidence:** 5482 trades 2016-now, +0.022R (1R = 1% of price), 2016-20 +0.027R, 2021-now +0.018R; last 30% +0.052R, at 2x costs +0.032R; correlation with the live rule -0.025344230027073276. *(state/hypotheses.json H-021; Hypotheses/H-021.md)*
> - [[H-022]] Gap fade: trade against opening gaps over 0.5% from 09:35 to 11:00 (SPY/QQQ). **Why:** failed: not positive in both halves; loses in the last 30% of history; loses there at double costs; 2022 at double costs worse than -20R. **Evidence:** 1884 trades 2016-now, -0.033R (1R = 1% of price), 2016-20 -0.015R, 2021-now -0.045R; last 30% -0.013R, at 2x costs -0.033R; correlation with the live rule -0.15773806975011534. *(state/hypotheses.json H-022; Hypotheses/H-022.md)*
> - [[H-032]] Intraday RSI, stochastic and MACD signals on SPY, QQQ, IWM, DIA and 30 large stocks. **Why:** All lose money after costs out of sample in both seeds; MACD is no better than random entries. **Evidence:** Walk-forward 2017-2026 Sharpe: RSI -0.17/-1.10, stochastic -1.35/-0.54, MACD -1.74/-1.86, random entries -1.76/-1.51 (seeds 7/11). *(state/hypotheses.json H-032; Hypotheses/H-032.md)*
> - [[H-033]] Skill-pack mechanical core without its filters: 15-minute breakout, long only, 30 stocks, stop at mid-range, 2R target, 3 trades a day. **Why:** Loses money on 2016-2026 bars after 4 bp costs; the live news filter and time machine cannot be replayed, so the live skill pack's value rests on them alone. **Evidence:** Exact replay: 8,110 trades, -0.054R a trade; at live size Sharpe -0.92, -15.4% a year, worst fall -84.5% (2017-2026). *(state/hypotheses.json H-033; Hypotheses/H-033.md)*
> - [[H-034]] Other intraday families on 34 symbols: single-symbol ORB, VWAP reversion and trend, opening gap fade or go, first-half-hour momentum. **Why:** None beat cash in both seeds; the ones that did in one seed lost in the other. **Evidence:** Walk-forward 2017-2026 Sharpe (seeds 7/11): ORB 0.17/-0.55, VWAP reversion -0.32/0.06, VWAP trend -0.40/-0.16, gap -0.05/-0.54, momentum -1.88/-2.31. *(state/hypotheses.json H-034; Hypotheses/H-034.md)*
> - [[H-035]] ORB pair with other targets (1.5x or none), trend filter off, or fixed-notional sizing. **Why:** Weaker than the live setting (H-006) in both seeds and below cash after tax. **Evidence:** Walk-forward family 2017-2026: Sharpe 0.22 (seed 11: 0.07), +4.3% a year, worst fall -35.8%; live rule replayed over the same months 0.67, +7.8%, worst fall -7.5%. *(state/hypotheses.json H-035; Hypotheses/H-035.md)*
> - [[H-036]] Wash-sale habits for day trading: skip a symbol for 30 days after a December loss, or after every loss. **Why:** Not an edge: the December habit only keeps losses in the right tax year; the every-loss habit helped losing strategies only because they traded less. **Evidence:** Median bot without a habit had ~$15,900 of losses moved into a later tax year; median after-tax return none -5.6%, December -4.0%, always -0.8% (all losing). *(state/hypotheses.json H-036; Hypotheses/H-036.md)*
> - [[H-039]] Intraday pairs trading (statistical arbitrage): fade a stretched SPY/QQQ/IWM/DIA or same-industry stock spread, flat by 15:55. **Why:** Financial Brain 40.0 addendum (rules written first, FB40-PROTOCOL-A1): 16 pairs x 12 variants on 5-minute SIP bars 2016-2026, re-picked yearly on earlier data. Every track loses money after normal costs; none comes close to the bar. Independently reproduced by claude-2 (T-005, coordination finding F-005). **Evidence:** walk-forward 2017-2026, regular session only (5 Dec fixes: early-close trades closed at 13:00, after-hours prints on the 22 early-close days removed, missing exit bars wait for the next bar): ETF pairs Sharpe -0.70, stock pairs -0.41, all pairs -0.44 (deflated 0.00, N=32; first run -0.68 / -0.53 / -0.54); -2.9 bp a trade over 136,058 trades; 14% o… *(state/hypotheses.json H-039; Hypotheses/H-039.md)*

> [!failure]- FB39 challengers and FB40 competitions: 8 rejected
> - `EV-orb-pair@v2a@daytrade_kernels@2026-12-02` challenger orb-pair@v2a (day-trader ORB). **Why:** validation Sharpe gain -0.15 below +0.10; the holdout was not touched. **Evidence:** validation Sharpe gain -0.152. *(state/learn/challengers.jsonl record 2)*
> - `EV-orb-pair@v2b@daytrade_kernels@2026-12-02` challenger orb-pair@v2b (day-trader ORB). **Why:** validation Sharpe gain -0.48 below +0.10; the holdout was not touched. **Evidence:** validation Sharpe gain -0.483. *(state/learn/challengers.jsonl record 4)*
> - `EV-orb-pair@v2c@daytrade_kernels@2026-12-02` challenger orb-pair@v2c (day-trader ORB). **Why:** validation Sharpe gain +0.09 below +0.10; the holdout was not touched. **Evidence:** validation Sharpe gain 0.085. *(state/learn/challengers.jsonl record 6)*
> - `EV-search-gap-aapl@c4@daytrade_kernels@2026-12-02` challenger search-gap-aapl@c4 (day-trader (any kernel)). **Why:** validation Sharpe gain -1.03 below +0.10; the holdout was not touched. **Evidence:** validation Sharpe gain -1.034. *(state/learn/challengers.jsonl record 8)*
> - `ST-search-gap-aapl@c4@daytrade_kernels@2026-12-02` stability of search-gap-aapl@c4 after it was chosen. **Why:** after it was chosen (on data to 2020-12-31) it kept 13% of its Sharpe (1.70 -> 0.22). **Recorded data:** `{"through": "2020-12-31", "sharpe_while_chosen": 1.701, "sharpe_after": 0.219}` *(state/learn/challengers.jsonl record 10)*
> - `RR-orb-pair@v1@daytrade_kernels@2026-12-02` independent risk review of orb-pair@v1. **Why:** model risk / overfitting: deflated Sharpe on the holdout 0.61 with 57 trials; development vs later years: Sharpe -0.24 in development (2016-2020), 1.25 after: the record rests on the later years only; data leakage: chosen with data up to 2026-11-26; development ends 2020-12-31 (chosen in the 27 Nov 2026 research on 2016-2026 data). **Recorded data:** `{"dev": {"n": 1259, "sharpe": -0.2443, "cagr": -0.017, "total": -0.082, "maxdd": -0.1727, "mean": -6e-05}, "validation": {"n": 498, "sharpe": 1.3323, "cagr": 0.119, "total": 0.2489, "maxdd": -0.0913, "mean": 0.000461},…` *(state/learn/challengers.jsonl record 12)*
> - `FB40-DT@2026-12-02` day-trader: strategy competition. **Why:** eligible: [] of 18 scored tracks. **Evidence:** best: RSI (walk-forward): Sharpe 0.44, deflated Sharpe 0.26, worst fall -13.2%. *(state/learn/challengers.jsonl record 15)*
> - `FB40-SA@2026-12-02` day-trader: statistical arbitrage (intraday pairs). **Why:** eligible: [] of 3 scored tracks. **Evidence:** best: S2 stock pairs (walk-forward): Sharpe -0.53, deflated Sharpe 0.00, worst fall -12.2%. *(state/learn/challengers.jsonl record 21)*

### Company research (23)

> [!failure]- FB70 discovery registry: 23 rejected
> - `D70-0003` revenue acceleration with weak stock performance: SOLAREDGE TECHNOLOGIES, INC. (SEDG, CIK 1419612). **Why:** base effect: SolarEdge's growth is a recovery from a collapse (-70% -> +31%), not an acceleration (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 98)*
> - `D70-0005` revenue acceleration with weak stock performance: EQT Corp (EQT, CIK 33213). **Why:** acquired growth: EQT's assets grew 25%+ with new shares in the same year (2024 acquisition) (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 100)*
> - `D70-0006` unusual increase in capital expenditure: AMERICAN ELECTRIC POWER CO INC (AEP, CIK 4904). **Why:** data artifact: AEP capex read from PaymentsToAcquireProductiveAssets (155, 399, 3,453 million), not its plant spending; the capex jump is a concept artifact (amendment 1). *(state/fb70/registry.jsonl record 47)*
> - `D70-0007` significant dilution: BRUKER CORP (BRKR, CIK 1109354). **Why:** data artifact: diluted weighted shares 149.5 (FY2024, in millions) vs 151,800,000 (FY2025, in shares): a unit mismatch, not dilution (amendment 1). *(state/fb70/registry.jsonl record 48)*
> - `D70-0008` significant dilution: BERKLEY W R CORP (WRB, CIK 11544). **Why:** data artifact: diluted weighted shares 403,224 (FY2024, in thousands) vs 399,861,000 (FY2025): a unit mismatch, not dilution (amendment 1). *(state/fb70/registry.jsonl record 49)*
> - `D70-0013` unexpected change in margins: Edwards Lifesciences Corp (EW, CIK 1099800). **Why:** one-off base: Edwards' fiscal-2024 net income holds $2.78bn below continuing pre-tax income; the margin swing is its absence (INV71-0043) (BOT 2 (claude-2) FB71.1 verdict, coordination M-0112 (state/fb71/fd70_review.json on claude-2/fb71)). *(state/fb70/registry.jsonl record 130)*
> - `D70-0014` unexpected change in margins: INSMED Inc (INSM, CIK 1104506). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (gross margin 76.4% -> 79.7%; net margin -251.2% -> -210.5%). *(state/fb70/registry.jsonl record 85)*
> - `D70-0015` unexpected change in margins: ILLUMINA, INC. (ILMN, CIK 1110803). **Why:** one-off item: Illumina's fiscal-2024 operating income holds a $1.43bn item outside the usual lines; the 2025 margin change is its absence (INV71-0043) (BOT 2 (claude-2) FB71.1 verdict, coordination M-0112 (state/fb71/fd70_review.json on claude-2/fb71)). *(state/fb70/registry.jsonl record 131)*
> - `D70-0016` unexpected change in margins: MADRIGAL PHARMACEUTICALS, INC. (MDGL, CIK 1157601). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (net margin -258.6% -> -30.1%). *(state/fb70/registry.jsonl record 86)*
> - `D70-0022` free cash flow improving faster than earnings: UNITED RENTALS, INC. (URI, CIK 1067701). **Why:** amendment 1 applied to an idea registered before it: URI capex read from PaymentsToAcquireProductiveAssets (A02 compares a fallback concept); BOT 2 rejected it for the same reason (M-0100). *(state/fb70/registry.jsonl record 97)*
> - `D70-0025` free cash flow improving faster than earnings: Edwards Lifesciences Corp (EW, CIK 1099800). **Why:** one-off base: Edwards' fiscal-2024 net income holds $2.78bn below continuing pre-tax income (Critical Care sale); the 2025 comparison is against that base (INV71-0041) (BOT 2 (claude-2) FB71.1 verdict, coordination M-0112 (state/fb71/fd70_review.json on claude-2/fb71)). *(state/fb70/registry.jsonl record 129)*
> - `D70-0028` deteriorating earnings quality: Solventum Corp (SOLV, CIK 1964738). **Why:** one-off item: Solventum's fiscal-2025 operating income holds $1.55bn outside gross profit minus SG&A and R&D (0 in 2023-2024); the earnings-above-cash gap is that item, not accruals (INV71-0042) (BOT 2 (claude-2) FB71.1 verdict, coordination M-0112 (state/fb71/fd70_review.json on claude-2/fb71)). *(state/fb70/registry.jsonl record 128)*
> - `D70-0031` unexpected change in margins: GRAIL, Inc. (GRAL, CIK 1699031). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (net margin -1613.9% -> -277.5%). *(state/fb70/registry.jsonl record 87)*
> - `D70-0032` unexpected change in margins: Protagonist Therapeutics, Inc (PTGX, CIK 1377121). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (net margin 63.3% -> -282.8%). *(state/fb70/registry.jsonl record 88)*
> - `D70-0033` revenue acceleration with weak stock performance: EXPAND ENERGY Corp (EXE, CIK 895126). **Why:** base effect: Expand Energy's growth (-51% -> +186%) is a recovery and a merger (Chesapeake + Southwestern), not an acceleration (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 99)*
> - `D70-0034` unexpected change in margins: URANIUM ENERGY CORP (UEC, CIK 1334933). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (gross margin 36.6% -> 45.4%; net margin -131.1% -> -368.6%). *(state/fb70/registry.jsonl record 89)*
> - `D70-0035` unexpected change in margins: ARROWHEAD PHARMACEUTICALS, INC. (ARWR, CIK 879407). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (net margin -0.2% -> -160.6%). *(state/fb70/registry.jsonl record 90)*
> - `D70-0036` unexpected change in margins: Navitas Semiconductor Corp (NVTS, CIK 1821769). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (gross margin 34.0% -> 31.0%; net margin -101.6% -> -254.7%). *(state/fb70/registry.jsonl record 91)*
> - `D70-0037` significant dilution: ServiceTitan, Inc. (TTAN, CIK 1638826). **Why:** weighted shares jumped with ServiceTitan's listing (preferred converted at the IPO), not a dilution decision (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 102)*
> - `D70-0038` significant dilution: Primo Brands Corp (PRMB, CIK 2042694). **Why:** weighted shares jumped with Primo Brands' formation as a new entity (Primo Water + BlueTriton), not a dilution decision (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 103)*
> - `D70-0042` significant dilution: Reddit, Inc. (RDDT, CIK 1713445). **Why:** weighted shares jumped with Reddit's listing (preferred converted at the IPO), not a dilution decision (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 104)*
> - `D70-0043` revenue acceleration with weak stock performance: CAPITAL ONE FINANCIAL CORP (COF, CIK 927628). **Why:** acquired growth: Capital One's 2025 revenue includes Discover (acquired with new shares) (BOT 2 (claude-2) FB71 verdict, coordination M-0100 (state/fb71/fd70_review.json, claude-2/fb71 660bd10)). *(state/fb70/registry.jsonl record 101)*
> - `D70-0046` business model transition: IOVANCE BIOTHERAPEUTICS, INC. (IOVA, CIK 1425205). **Why:** blocked by amendment 2: revenue too small against costs: margins beyond +/-100% are not comparable from year to year (gross margin moved from -804.5% to 34.3% over two years while revenue grew +61% in the latest year). *(state/fb70/registry.jsonl record 92)*

### Mechanism (7)

- `TX-002` Does momentum (CORE) perform differently in high-volatility regimes? **Why:** |t| < 1 in the full sample. **Evidence:** CORE averaged +0.85% a month after 'high' volatility month-ends (71 months) vs +0.76% otherwise (276); relative to SPY the difference is +0.40%. Decision REJECT. The data do not support the hypothesis. *(state/titan/experiments.jsonl record 4)*

> [!failure]- FB71 hypotheses and mechanism tests: 6 rejected
> - `H71-0001` Margins recover after a restructuring year by more than the charge itself. **Why:** follow-up test T7: FALSIFIED; the simpler explanation accounts for the effect. *(state/fb71/registry.jsonl record 83)*
> - `T7` Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge? **Verdict:** FALSIFIED. **Recorded data:** `{"pairs": 78, "treated": 81, "median_difference": -0.01050504578651723, "share_treated_better": 0.47435897435897434, "median_treated_gap": -0.08936267977716494, "median_control_gap": -0.07356236959810224}` *(state/fb71/registry.jsonl record 82)*
> - `T2` Financing structure: did companies with more short-term debt see faster interest-expense growth when rates rose (fiscal 2021 to 2023)? **Verdict:** NOT SUPPORTED. **Recorded data:** `{"n": 300, "spearman": 0.042378667874314546, "bottom_tercile_median_growth": 0.1635699773529219, "top_tercile_median_growth": 0.31340708501673287, "bottom_tercile_max_share": 0.014974119705474957, "top_tercile_min_share…` *(state/fb71/registry.jsonl record 90)*
> - `T5` Capital allocation: do companies that spend more than half their operating cash flow on acquisitions see lower returns on assets two years later than their sector? **Verdict:** FALSIFIED. **Recorded data:** `{"n_acquirers": 542, "n_rest": 3848, "acquirers_median_excess_roa_change": 0.0009516536633538677, "rest_median_excess_roa_change": 0.0, "acquirers_share_below_sector": 0.46494464944649444}` *(state/fb71/registry.jsonl record 118)*
> - `H71-0004` Companies that spend most of their cash flow on acquisitions earn lower returns afterwards. **Why:** the premise failed its registered test: record the falsification and keep the idea from being re-proposed. *(state/fb71/registry.jsonl record 121)*
> - `H71-0005` Earnings far above operating cash flow tend to fade the next year. **Why:** the one control R11 could not confirm from the protocol text is in BOT 3's code (FB40's point-in-time universe, eco.py -> lab.py); with R12 holding, the pre-stated rule applies: BOT 3's development test found no return difference after costs, which meets the falsification rules of FB71's handoff and of P71-01. The fundamental premise replicated and stays on record. **Evidence:** state/fb71/fb72_review_followup.json; refs/remotes/origin/claude-3/fb72 at 8061bb9. *(state/fb71/registry.jsonl record 561; state/fb71/fb72_review_followup.json; refs/remotes/origin/claude-3/fb72 at 8061bb9)*

### System: audit claims about the research machinery (4)

> [!failure]- FB71 hypotheses and mechanism tests: 4 rejected
> - `FB72R-R8` The elimination flags follow the written rules X1-X6 and X8. **Verdict:** DOES NOT HOLD. **Recorded data:** `{"agents": {"COMBO": {"recorded": ["X4_execution", "X5_statistical_weakness"], "fb71": ["X4_execution", "X5_statistical_weakness", "X6_overfitting"], "same": false}, "E01": {"recorded": ["X4_execution", "X8_mechanism"],…` *(state/fb71/registry.jsonl record 532)*
> - `FB72R-R10` Random agents went through the same adaptation as economic agents. **Verdict:** DOES NOT HOLD. **Recorded data:** `{"economic_ranking_variant_counts": [3], "agents": {"E01": {"chosen": "r84", "rule_pick": "r84", "variants": 3, "follows_rule": true}, "E02": {"chosen": "base", "rule_pick": "base", "variants": 3, "follows_rule": true},…` *(state/fb71/registry.jsonl record 536)*
> - `FB72R-R11` BOT 3's H71-0005 test carries every control in FB71's handoff. **Verdict:** DOES NOT HOLD. **Recorded data:** `{"controls": {"point-in-time universe": false, "non-financial": true, "assets of at least $1bn": true, "accruals from the latest 10-K available at formation": true, "returns after costs": true, "sector-relative returns"…` *(state/fb71/registry.jsonl record 538)*
> - `FB72R-R15` BOT 3's escalation figure holds: every tested long-only agent's drawdown lies outside the 8% paper kill switch, in the 27-37% range. **Verdict:** DOES NOT HOLD. **Recorded data:** `{"drawdowns": {"COMBO": -0.356, "E01": -0.3066, "E02": -0.303, "E03": -0.4161, "E04": -0.3158, "E05": -0.3158, "E06": -0.4003, "E07": -0.2851, "E08": -0.1762, "E09": -0.3445, "E10": -0.2368, "E11": -0.3158}, "outside_ra…` *(state/fb71/registry.jsonl record 546)*

## Ideas never tested (65)

Written down, with no test result in any registry.

- `PC-orb-pair@v1@from-2026-12-07` forward test of orb-pair@v1 from 2026-12-07 (registered before data)
- `PC-skill-pack@v1@from-2026-12-07` forward test of skill-pack@v1 from 2026-12-07 (registered before data)
- `PC-core@v1@from-2026-12-07` forward test of core@v1 from 2026-12-07 (registered before data)

> [!todo]- FB70 discovery registry: 62 waiting
> - revenue acceleration with weak stock performance (6): `D70-0001` INSMED Inc (INSM, CIK 1104506); `D70-0002` ALNYLAM PHARMACEUTICALS, INC. (ALNY, CIK 1178670); `D70-0004` Upstart Holdings, Inc. (UPST, CIK 1647639); `D70-0040` IONIS PHARMACEUTICALS INC (IONS, CIK 874015); `D70-0044` QXO, Inc. (QXO, CIK 1236275); `D70-0045` Applied Digital Corp. (APLD, CIK 1144879)
> - significant dilution (5): `D70-0009` Diamondback Energy, Inc. (FANG, CIK 1539838); `D70-0010` CareTrust REIT, Inc. (CTRE, CIK 1590717); `D70-0011` American Healthcare REIT, Inc. (AHR, CIK 1632970); `D70-0039` EXPAND ENERGY Corp (EXE, CIK 895126); `D70-0041` CAPITAL ONE FINANCIAL CORP (COF, CIK 927628)
> - unexpected change in margins (1): `D70-0012` WESTERN DIGITAL CORP (WDC, CIK 106040)
> - unusual increase in capital expenditure (4): `D70-0017` Roivant Sciences Ltd. (ROIV, CIK 1635088); `D70-0018` CRISPR Therapeutics AG (CRSP, CIK 1674416); `D70-0029` Supernus, Inc. (SUPN, CIK 1625297); `D70-0030` Ouster, Inc. (OUST, CIK 1816581)
> - balance-sheet deleveraging without valuation improvement (6): `D70-0019` Nutanix, Inc. (NTNX, CIK 1618732); `D70-0020` Caris Life Sciences, Inc. (CAI, CIK 2019410); `D70-0053` D-Wave Quantum Inc. (QBTS, CIK 1907982); `D70-0056` Rigetti Computing, Inc. (RGTI, CIK 1838359); `D70-0059` YUM BRANDS INC (YUM, CIK 1041061); `D70-0060` Compass, Inc. (COMP, CIK 1563190)
> - free cash flow improving faster than earnings (8): `D70-0021` ARGAN INC (AGX, CIK 100591); `D70-0023` TREX CO INC (TREX, CIK 1069878); `D70-0024` ON SEMICONDUCTOR CORP (ON, CIK 1097864); `D70-0048` Hinge Health, Inc. (HNGE, CIK 1673743); `D70-0049` Protagonist Therapeutics, Inc (PTGX, CIK 1377121); `D70-0050` Ralliant Corp (RAL, CIK 2041385); `D70-0051` Figma, Inc. (FIG, CIK 1579878); `D70-0052` PINTEREST, INC. (PINS, CIK 1506293)
> - deteriorating earnings quality (2): `D70-0026` FTAI Aviation Ltd. (FTAI, CIK 1590364); `D70-0027` Supernus, Inc. (SUPN, CIK 1625297)
> - `F70-0001` 328 point-in-time occurrences of 'revenue acceleration with weak stock performance' in the 8 history months (READY FOR BOT 3)
> - `F70-0002` 899 point-in-time occurrences of 'free cash flow improving faster than earnings' in the 8 history months (READY FOR BOT 3)
> - `F70-0003` 135 point-in-time occurrences of 'deteriorating earnings quality' in the 8 history months (READY FOR BOT 3)
> - `F70-0004` 182 point-in-time occurrences of 'unusual increase in capital expenditure' in the 8 history months (READY FOR BOT 3)
> - `F70-0005` 263 point-in-time occurrences of 'balance-sheet deleveraging without valuation improvement' in the 8 history months (READY FOR BOT 3)
> - `F70-0006` 729 point-in-time occurrences of 'significant dilution' in the 8 history months (READY FOR BOT 3)
> - `F70-0007` 2009 point-in-time occurrences of 'unexpected change in margins' in the 8 history months (READY FOR BOT 3)
> - `F70-0008` 436 point-in-time occurrences of 'divergence between a company and its industry' in the 8 history months (READY FOR BOT 3)
> - `F70-0009` 19 point-in-time occurrences of 'industry-wide valuation compression' in the 8 history months (GATHER EVIDENCE)
> - `F70-0010` 257 point-in-time occurrences of 'business model transition' in the 8 history months (READY FOR BOT 3)
> - divergence between a company and its industry (3): `D70-0047` Moderna, Inc. (MRNA, CIK 1682852); `D70-0054` AXT INC (AXTI, CIK 1051627); `D70-0058` IONIS PHARMACEUTICALS INC (IONS, CIK 874015)
> - business model transition (2): `D70-0055` Rivian Automotive, Inc. / DE (RIVN, CIK 1874178); `D70-0057` HECLA MINING CO/DE/ (HL, CIK 719413)
> - debt maturity wall (2): `D70-0061` BENTLEY SYSTEMS INC (BSY, CIK 1031308); `D70-0062` CoreWeave, Inc. (CRWV, CIK 1769628)
> - buybacks that do not reduce the share count (4): `D70-0063` CHEVRON CORP (CVX, CIK 93410); `D70-0067` CONOCOPHILLIPS (COP, CIK 1163165); `D70-0072` TKO Group Holdings, Inc. (TKO, CIK 1973266); `D70-0074` Coinbase Global, Inc. (COIN, CIK 1679788)
> - working capital absorbing cash (5): `D70-0064` INTEL CORP (INTC, CIK 50863); `D70-0065` Philip Morris International Inc. (PM, CIK 1413329); `D70-0066` QUALCOMM INC/DE (QCOM, CIK 804328); `D70-0068` VERTEX PHARMACEUTICALS INC / MA (VRTX, CIK 875320); `D70-0070` Keurig Dr Pepper Inc. (KDP, CIK 1418135)
> - free cash flow that stock compensation more than explains (4): `D70-0069` Snowflake Inc. (SNOW, CIK 1640147); `D70-0071` Natera, Inc. (NTRA, CIK 1604821); `D70-0073` Atlassian Corp (TEAM, CIK 1650372); `D70-0075` MongoDB, Inc. (MDB, CIK 1441816)

## Open or without a verdict (50)

Ran and gave a result that is neither a pass nor a rejection: descriptive runs, inconclusive tests, and mechanism or audit verdicts.

- `SR-daytrade_kernels@2026-12-02` kernel search: 5242 day-trading kernels ranked by development Sharpe: searched 5242
- `WF-day-trader ORB@daytrade_kernels@2026-12-02` walk-forward selection, day-trader ORB: result

- `TX-001` Does the long-term bot's momentum rotation (CORE) earn less in months that follow a rise in 10-year yields?: INCONCLUSIVE

> [!info]- FB70 discovery registry: 8
> - `X1` Do rising real yields hurt long-duration equities?: NOT DETECTED 4
> - `X2` Do rising corporate financing costs hurt capital-intensive sectors?: NOT DETECTED 4
> - `X3` Do oil price rises hurt industrial and airline profitability as markets price it?: NOT DETECTED 5; OBSERVED ASSOCIATION, STABLE 1
> - `X4` Does weak demand at 10- and 30-year Treasury auctions move rate-sensitive sectors that day?: NOT DETECTED 3
> - `X5` Does a stronger dollar hurt large multinationals relative to domestic small caps?: NOT DETECTED 2
> - `X6` Does semiconductor capital spending lead revenue at equipment and industrial suppliers?: NOT DETECTED 2
> - `X7` Do widening credit spreads hurt highly levered companies more?: NOT DETECTED 2
> - `X8` Does hyperscaler capital spending lead revenue at power and electrical equipment makers?: NOT DETECTED 2

> [!info]- FB71 hypotheses and mechanism tests: 28
> - `T6` Expectations: how many companies with strong reported growth saw their shares fall over the last year?: DESCRIPTIVE ONLY
> - `C1` Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending: C1-L1 SUPPORTED; C1-L2 WEAK; C1-L3 SUPPORTED; C1-L4 SUPPORTED; C1-L5 WEAK
> - `C2` Technology -> lower production costs -> wider access -> more demand -> industry expansion -> profitability: C2-L1 NOT MEASURABLE; C2-L2 NOT MEASURABLE; C2-L3 WEAK; C2-L4 SUPPORTED
> - `T1` Temporary expenses: do margins recover after a restructuring year, and is the recovery more than the charge going away?: SUPPORTED
> - `T4` Industry capital expenditure: does the big cloud spenders' capex growth line up with semiconductor revenue growth?: SUPPORTED
> - `T3` Cash conversion: do earnings built on accruals (net income well above operating cash flow) grow less the next year?: SUPPORTED
> - `T8` Follow-up to T3 (red team: mean reversion of profit levels): does the accrual effect survive inside profitability bands?: SUPPORTED
> - `T9` Follow-up to the capex-cycle analogy: when the cloud spenders' capex growth slows sharply, does semiconductor revenue fall in that year or the next?: SUPPORTED
> - `X8` Re-match: does the falsification hold when controls also match size?: SURVIVES
> - `X6` Confounder: does the link survive the business cycle?: SURVIVES
> - `X7` Leave one spender out: does any single spender carry the link?: SURVIVES
> - `X1` Time stability: does the accrual spread hold in both halves of the sample?: SURVIVES
> - `X2` Placebo: is the spread larger than shuffled accruals produce?: SURVIVES
> - `X3` Confounder: is the accrual effect the asset-growth (investment) effect in disguise?: SURVIVES
> - `X4` Sector neutrality: does the spread hold when accruals are ranked within each sector?: SURVIVES
> - `X5` Alternative definition: accruals and the outcome scaled by average assets: SURVIVES
> - `X9` One-off items: does the accrual effect survive without company-years carrying a large one-off item?: SURVIVES
> - `FB72R-R1` FB72's registry is an intact hash chain (FB71's own re-implementation of the chain rule in tools/fb72/registry.py's docstring): HOLDS
> - `FB72R-R2` Each protocol was recorded before the results it governs: HOLDS
> - `FB72R-R3` No month outside its window entered a stage: HOLDS
> - `FB72R-R4` H72-14's evaluation t-statistic recomputed by FB71's Newey-West code (Bartlett, 3 lags) from the recorded series: HOLDS
> - `FB72R-R5` H72-14's net maximum drawdown recomputed from its recorded monthly net returns: HOLDS
> - `FB72R-R6` Every development decision follows the written development gate: HOLDS
> - `FB72R-R7` The trial-count reconciliation (17 counted, 16 Sharpe ratios) cannot change the cycle-1 evaluation verdict: HOLDS
> - `FB72R-R9` Support follows the written rule and nothing was advanced: HOLDS
> - `FB72R-R12` H71-0005's reported return statistics are internally consistent: HOLDS
> - `FB72R-R13` FB71's own panel reproduces the direction of BOT 3's fundamental result on the same formation years: HOLDS
> - `FB72R-R14` FB71's panel gives a fundamental spread close to BOT 3's: HOLDS

- `FB63-CASE-1` FB63-CASE-1: defect investigation only (spec phase 2) (1 cases): COMPLETE, IMMUTABLE
- `FB631-PROTOCOL-1` FB631-PROTOCOL-1: historical decision replay (32 cases): COMPLETE
- `FB64-PROTOCOL-1` FB64-PROTOCOL-1: historical decision replay: REGISTERED; cohort A completed (record 10); cohort B completed (record 14)
- `H-FB64-1` H-FB64-1: two-sided permutation test of the difference in means, 10000 permutations, numpy default_rng(6400); bootstrap 95% percentile intervals per group, 100…: INCONCLUSIVE

- `EVO-seed-7` long-term evolution ecosystem, Main run (seed 7): 16313 simulated bots: 0 of 16313 bots above the 95% deflated Sharpe bar; candidates 0; best 0.68
- `EVO-seed-11` long-term evolution ecosystem, Second seed (seed 11): 16298 simulated bots: 0 of 16298 bots above the 95% deflated Sharpe bar; candidates 0; best 0.72
- `EVO-seed-100` long-term evolution ecosystem, 100,000 bots (seed 100): 112134 simulated bots: 0 of 112134 bots above the 95% deflated Sharpe bar; candidates 0; best 0.66

- `DTE-seed-7` day-trade ecosystem (seed 7): 46673 simulated bots in 11 families: 11 families ranked
- `DTE-seed-11` day-trade ecosystem (seed 11): 46769 simulated bots in 11 families: 11 families ranked

- `ORB-GRID` ORB research: 54 variants of the opening-range breakout day-trading rule on SPY and QQQ: 54 rows

- `CORE-GRID` CORE parameter grid: 36 configurations of the long-term momentum rotation (top_k x lookbacks x vol_cap): 36 rows

## Contradictions to resolve (9)

Places where the registries disagree with themselves or with each other. They are listed as found and not resolved here: each needs a decision by whoever owns the record.

- **status against its own text**: [[H-043]]. H-043 is marked 'testing' but its own record says: not supported: average +0.03R with a 95% range from -0.15R to +0.22R; negative in 2023-2026 and at double costs
- **status against its own text**: [[H-045]]. H-045 is marked 'testing' but its own record says: not supported: average +0.10R with a 95% range from -0.08R to +0.29R, all of it from 2023-2026 (+0.00R in 2016-2022); +0.04R at double costs
- **adopted, but a later competition found nothing eligible**: [[H-006]], `FB40-DT@2026-12-02`, `FB40-SA@2026-12-02`. H-006 is 'alive' (the owner's mark, 2026-12-01); later day-trading competitions with no eligible track: FB40-DT@2026-12-02 (2026-12-04, best: RSI (walk-forward): Sharpe 0.44, deflated Sharpe 0.26, worst fall -13.2%); FB40-SA@2026-12-02 (2026-12-05, best: S2 stock pairs (walk-forward): Sharpe -0.53, deflated Sharpe 0.00, worst fall -12.2%)
- **adopted, but a later competition found nothing eligible**: [[H-008]], `FB40-LT@2026-12-01`, `FB40-FACTORS@2026-11`, `FB40-FACTORS-FB691@2026-11`. H-008 is 'alive' (the owner's mark, 2026-12-01); later long-term competitions with no eligible track: FB40-LT@2026-12-01 (2026-12-04, best: tech (family walk-forward): Sharpe 0.63, deflated Sharpe 0.87, worst fall -21.5%); FB40-FACTORS@2026-11 (2026-12-05, best: F2 growth + profitability + resilience: Sharpe 0.63, deflated Sharpe 0.41, worst fall -33.0%); FB40-FACTORS-FB691@2026-11 (2026-12-06, best: F2 growth + profitability + resilience: Sharpe 0.62, deflated Sharpe 0.40, worst fall -33.1%)
- **favourable in one registry, rejected in another**: [[H-006]], `RR-orb-pair@v1@daytrade_kernels@2026-12-02`. H-006 is 'alive' in ledger; RR-orb-pair@v1@daytrade_kernels@2026-12-02 is 'pass: false' in fb40: model risk / overfitting: deflated Sharpe on the holdout 0.61 with 57 trials; development vs later years: Sharpe -0.24 in development (2016-2020), 1.25 after: the record rests on the later years only… Same subject because: orb-pair@v1 is 'the live champion' the review examined (state/learn/holdout.jsonl record 6); the live day-trading rule is H-006 (holdout record 1: 'H-006: 57 ORB variants compared')
- **hypothesis rejected, its own registered test supported**: `H71-0001`, `T1`. H71-0001 is 'FALSIFIED' (follow-up test T7: FALSIFIED; the simpler explanation accounts for the effect) while T1 is 'SUPPORTED'
- **hypothesis rejected, its own registered test supported**: `H71-0005`, `T3`. H71-0005 is 'FALSIFIED' (the one control R11 could not confirm from the protocol text is in BOT 3's code (FB40's point-in-time universe, eco.py -> lab.py); with R12 holding, the pre-st…) while T3 is 'SUPPORTED'
- **the same count stated differently**: [[H-023]], `EVO-seed-7`. H-023 states 16,391 for the population that EVO-seed-7 states as 16,313
- **the same count stated differently**: `EV-orb-pair@v2a@daytrade_kernels@2026-12-02`, `EV-orb-pair@v2b@daytrade_kernels@2026-12-02`, `EV-orb-pair@v2c@daytrade_kernels@2026-12-02`, `ORB-GRID`. EV-orb-pair@v2a@daytrade_kernels@2026-12-02, EV-orb-pair@v2b@daytrade_kernels@2026-12-02, EV-orb-pair@v2c@daytrade_kernels@2026-12-02 deflate with n_trials 57; ORB-GRID holds 54 variants

## How much has been tried

The registries hold at least 243,884 trials, of which 238,187 simulated bots in the evolution runs and 5,697 other configurations, tracks and statistical tests. A trial held by two registries is counted once. A deflated Sharpe ratio can use the family's count or the global one.

| Family | Entries | Trials |
|---|---|---|
| Long-term | 41 | 144,868 |
| Day-trading | 31 | 98,963 |
| Company research | 89 | 0 |
| Mechanism | 37 | 53 |
| System | 15 | 0 |

| Registry | File | Entries | Trials | How a trial is counted |
|---|---|---|---|---|
| hypothesis ledger | `state/hypotheses.json` | 47 | 232 | the entry's `variants` field; without it the versions its own text names (LEDGER_TEXT_VARIANTS) or 1; 0 when no test gave a result (LEDGER_NOT_RUN) and 0 when another source holds the same trials (LEDGER_COUNTED_IN) |
| FB39 challengers and FB40 competitions | `state/learn/challengers.jsonl` | 16 | 5,306 | competition_result: each distinct scored track once (not current, baseline or reference rows; a name already scored for that bot adds 0), never the running n_trials; search_regression: `searched`; evaluation: 1, or 0 for the search's own pick; walk_forward, stability, risk_review and prospective_criteria: 0 |
| FB46 strategy lab | `state/fb46/lab_registry.jsonl` | 1 | 4 | the pre-registration's own `trials`, once per experiment that has a result, however often the result was appended |
| Titan experiment lab | `state/titan/experiments.jsonl` | 2 | 4 | one per primary test that has a result (the keys of `results`); a protocol without a result adds 0 |
| FB70 discovery registry | `state/fb70/registry.jsonl` | 93 | 25 | one per (test, target, lag) row of the latest cross-market result; ideas and REJECTED statuses (data triage) add 0 |
| FB71 hypotheses and mechanism tests | `state/fb71/registry.jsonl` | 42 | 24 | one per registered test with a measured verdict: 0 for DESCRIPTIVE ONLY, for a NOT MEASURABLE link and for FB72R audits; a causal chain counts its measurable links; a re-run after a correction counts once; hypotheses add 0 |
| FB64 decision experiments | `state/fb64/registry.jsonl` | 4 | 0 | 0 for a decision replay (no strategy return); H-FB64-1 from state/fb64/report.json counts 1 only when it has a p_value |
| FB69.1 repaired-data evaluation | `state/fb691/registry.jsonl` | 1 | 12 | data variants x factor tracks of state/fb691/evaluation.json (rows whose `eligible` is true or false) |
| long-term evolution ecosystem | `state/evolution_robustness.json` | 3 | 144,745 | the simulated bots of each run (`trials`), every seed and the 100,000-bot run |
| day-trade ecosystem | `state/daytrade_ecosystem.json` | 2 | 93,442 | the simulated bots of each seed (`bots_ever`) |
| ORB research grid | `state/orb_research.json` | 1 | 54 | the rows of the ORB research table, one per variant |
| CORE parameter grid | `state/backtest_results.json` | 1 | 36 | the rows of the CORE parameter `grid`, one per configuration |

Not counted:

- FB72: 15 fb71 records (FB72R-...) audit another registry's strategy tests, but state/fb72/registry.jsonl is not in this checkout, so its trials are not counted

## Integrity

Each hash-chained registry is checked with its own verify function. *not chained* means a plain file in which an edit leaves no trace; *unknown* means the check could not run and is never treated as ok.

| Registry | File | Chain | Records | Checked by |
|---|---|---|---|---|
| hypothesis ledger | `state/hypotheses.json` | not chained | - | no hash chain in this file |
| FB39 challengers and FB40 competitions | `state/learn/challengers.jsonl` | ok | 27 | bot/learn/core.py Log.verify |
| FB46 strategy lab | `state/fb46/lab_registry.jsonl` | ok | 8 | tools/fb46/common.py chain_verify |
| Titan experiment lab | `state/titan/experiments.jsonl` | ok | 4 | tools/fb46/common.py chain_verify |
| FB70 discovery registry | `state/fb70/registry.jsonl` | ok | 132 | tools/fb46/common.py chain_verify |
| FB71 hypotheses and mechanism tests | `state/fb71/registry.jsonl` | ok | 570 | tools/fb71/registry.py Registry.verify |
| FB64 decision experiments | `state/fb64/registry.jsonl` | ok | 17 | tools/fb46/common.py chain_verify |
| FB69.1 repaired-data evaluation | `state/fb691/registry.jsonl` | ok | 14 | tools/fb46/common.py chain_verify |
| long-term evolution ecosystem | `state/evolution_robustness.json` | not chained | - | no hash chain in this file |
| day-trade ecosystem | `state/daytrade_ecosystem.json` | not chained | - | no hash chain in this file |
| ORB research grid | `state/orb_research.json` | not chained | - | no hash chain in this file |
| CORE parameter grid | `state/backtest_results.json` | not chained | - | no hash chain in this file |

## Before testing a new idea

```bash
python -m tools.research_index check "your idea in a sentence"     # every registry
python -c "from bot import ledger; print(ledger.check('your idea'))"   # the ledger's own rule: a dead idea is not retested
```

The first command exits 1 and prints the earlier twins, with the reason each was rejected, when a close one exists; it exits 0 when none does. It compares words, so read what it prints: a twin is a reason to read the earlier record, not a verdict.

Measured on the 27 repeats the registries themselves document, it caught 18 of 27 and missed 9: `ledger H-030` against `fb40 FB40-LT@2026-12-01`; `ledger H-031` against `fb40 FB40-LT@2026-12-01`; `ledger H-022` against `fb40 FB40-DT@2026-12-02`; `ledger H-020` against `fb40 FB40-DT@2026-12-02`; `ledger H-006` against `fb40 RR-orb-pair@v1@daytrade_kernels@2026-12-02`; `ledger H-008` against `fb40 PC-core@v1@from-2026-12-07`; `fb70 D70-0025` against `fb71 H71-0005`; `fb70 D70-0028` against `fb71 H71-0005`; `fb46 LAB-46-001` against `ledger H-010`. It misses a twin that shares fewer than two key words with the idea, or under a quarter of a long description's words, and one pushed out of the five printed by nearer look-alikes. An idea is logged in the ledger before it is tested, and only the owner marks one alive.

## Related

- [[19 - Scoreboard]]
- [[21 - Best Strategies]]
- [[17 - Day Trader Research]]
- [[18 - Long-Term Research]]
- [[Every trading idea is logged before it is tested]]

*Written by tools/what_works.py from the research index (tools/research_index.py). Change the registries, not this note.*
