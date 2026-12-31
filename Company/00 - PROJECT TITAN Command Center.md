---
categories:
  - "[[Decisions]]"
type: dashboard
generated: tools/titan
updated: 2026-12-31
tags:
  - titan
  - financial-brain
---

# 00 - PROJECT TITAN Command Center

> [!warning] Research and paper only
> PROJECT TITAN (Financial Brain 47.0-54.0) challenges the Brain's own conclusions, maps economic links, runs pre-registered experiments, reads market regimes, enforces permissions, reproduces performance from raw records, compares allocations and tracks what is actually operational. It places no orders and changes no strategy. Every number below was computed when this note was generated.

## 1. Financial intelligence

- Live theses reviewed adversarially: 18: CONTESTED 6, SUPPORTED WITH LIMITATIONS 7, REJECTED 2, SUPPORTED 3
  - H-006 **CONTESTED**: Live rule: SPY+QQQ confirmed breakout, 20-day trend, 3x target - weakest: chosen from 57 variants: the best of many tries is expected to look better than it is; the scoreboard deflates
  - H-007 **CONTESTED**: Skill-pack time machine (third-party breakout filter) - weakest: FB46 strategy lab: skill-pack@v1 NOT VALIDATED: overfitting / out-of-sample gate failed (deflated Sharpe 0.0)
  - H-008 **CONTESTED**: CORE: top 3 of 7 assets by 3/6/12-month momentum, vol cap, 10% band - weakest: FB46 strategy lab: core@v1 NOT VALIDATED: overfitting / out-of-sample gate failed (deflated Sharpe 0.855)
  - H-025 **CONTESTED**: Technology sector trend timing: hold the tech fund while it is above i - weakest: chosen from 321 variants: the best of many tries is expected to look better than it is
  - H-026 **CONTESTED**: Growth-fund momentum: hold the top 1-3 growth funds (Nasdaq-100, tech, - weakest: chosen from 721 variants: the best of many tries is expected to look better than it is
  - H-080 **CONTESTED**: Daily cointegration pairs trading, build universe (35 same-industry pa - weakest: chosen from 420 variants: the best of many tries is expected to look better than it is
  - H-043 **REJECTED**: Trend-pullback swing setup on S&P 500 stocks (FB41 trend_pullback@1) - weakest: the 95% interval of mean R (-0.146 to +0.217) includes zero: the average is not distinguishable from no edge
  - H-045 **REJECTED**: Oversold-in-an-uptrend swing setup on S&P 500 stocks (FB41 oversold_up - weakest: the 95% interval of mean R (-0.075 to +0.289) includes zero: the average is not distinguishable from no edge
- High-priority unresolved questions (ranked proposals of the lab):
  - (14) Does CORE earn less after rising-rate month-ends? (TX-001)
  - (13) Does momentum perform differently in high-volatility regimes? (TX-002)
  - (13) Does PDBC's unadjusted 3 Dec distribution bias the long-term bot's recorded return?
  - (9) H-008: does the weakness hold on untouched data? (FB46 strategy lab: core@v1 NOT VALIDATED: overfitting / out-of-sample 

## 2. Economic network

- 650 nodes, 1022 edges (1017 observed, 5 inferred): COMPETES_WITH 2, CREDIT_SENSITIVE 1, CURRENCY_EXPOSURE 1, CUSTOMER_OF 2, EXPOSED_TO_COMMODITY 2, INDUSTRY_MEMBER 503, INTEREST_RATE_SENSITIVE 1, SECTOR_MEMBER 503, SUPPLIES_TO 7
- Documented company relationships (with sources):
  - TSM SUPPLIES_TO NVDA: NVIDIA 10-K: a substantial portion of its wafers are supplied by TSMC; no alternative sour ([source](https://www.sec.gov/Archives/edgar/data/0001045810/000104581011000015/fy2011form10k.htm), 2011-03-16, primary)
  - Samsung Electronics SUPPLIES_TO NVDA: secondary report quoting NVIDIA's 10-K: TSMC and Samsung produce its wafers; Samsung also  ([source](https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/), 2026-08, secondary)
  - MU SUPPLIES_TO NVDA: secondary report quoting NVIDIA's annual report: SK Hynix, Micron and Samsung supply memor ([source](https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/), 2026-08, secondary)
  - SK Hynix SUPPLIES_TO NVDA: secondary report quoting NVIDIA's annual report: SK Hynix supplies memory ([source](https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/), 2026-08, secondary)
  - FN SUPPLIES_TO NVDA: secondary report: Hon Hai, Wistron and Fabrinet assemble, test and package NVIDIA products ([source](https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/), 2026-08, secondary)
  - AAPL CUSTOMER_OF AVGO: Broadcom 10-K FY2023: aggregate sales to Apple were approximately 20% of net revenue in FY ([source](https://www.sec.gov/Archives/edgar/data/1730168/000173016823000096/avgo-20231029.htm), 2023-12-14, primary)
  - AAPL CUSTOMER_OF QCOM: Qualcomm 10-K FY2025: revenues from Apple, Samsung and Xiaomi each 10% or more of consolid ([source](https://www.sec.gov/Archives/edgar/data/804328/000080432825000085/qcom-20250928.htm), 2025-11, primary)
  - ASML SUPPLIES_TO TSM: Reuters on ASML's annual report: customers include TSMC, Samsung, SK Hynix, SMIC and Intel ([source](https://www.aol.com/asml-says-annual-report-export-070547882.html), 2025-02, secondary)
  - ASML SUPPLIES_TO INTC: Reuters: ASML customers include Intel ([source](https://www.aol.com/asml-says-annual-report-export-070547882.html), 2025-02, secondary)
  - NVDA COMPETES_WITH AMD: NVIDIA 10-K FY2024 lists AMD among current competitors in GPUs and accelerated computing ([source](https://www.sec.gov/Archives/edgar/data/1045810/000104581024000029/nvda-20240128.htm), 2024-02-21, primary)
  - NVDA COMPETES_WITH INTC: NVIDIA 10-K FY2018 lists Intel among current competitors ([source](https://www.sec.gov/Archives/edgar/data/0001045810/000104581018000010/nvda-2018x10k.htm), 2018-02-28, primary)
- Sector exposures stable in both halves (statistical):
  - Energy EXPOSED_TO_COMMODITY oil (+): VGENX monthly return on VFINX and oil: beta 0.3233 (t 8.44) in 2000-09..2012-12, 0.2076 (t 8.64) in 2013-01..2026-11
  - Consumer Staples INTEREST_RATE_SENSITIVE 10-year yield (-): FDFAX monthly return on VFINX and 10-year yield: beta -0.021 (t -2.57) in 2000-01..2012-12, -0.0259 (t -2.66) in 2013-01
  - Materials EXPOSED_TO_COMMODITY gold (+): FSDPX monthly return on VFINX and gold: beta 0.3087 (t 5.12) in 2000-09..2012-12, 0.1913 (t 3.61) in 2013-01..2026-11
  - Materials CURRENCY_EXPOSURE US dollar (-): FSDPX monthly return on VFINX and US dollar: beta -0.6075 (t -4.51) in 2000-01..2012-12, -0.4735 (t -3.49) in 2013-01..2
  - Materials CREDIT_SENSITIVE credit (high yield minus Treasuries) (+): FSDPX monthly return on VFINX and credit (high yield minus Treasuries): beta 0.436 (t 3.01) in 2000-01..2012-12, 0.5292 
- Shock trace (semiconductors): 15 members; links: TSM (SUPPLIES_TO), Samsung Electronics (SUPPLIES_TO), SK Hynix (SUPPLIES_TO), FN (SUPPLIES_TO), AAPL (CUSTOMER_OF), AAPL (CUSTOMER_OF); two hops: ASML -> TSM -> NVDA
- Observed in 2026-10-06 to 2026-12-04 (Alpaca, derived returns): SPY -6.6%; linked companies TSM -25.7%, FN -33.9%, AAPL +3.8%, ASML -27.8%, NVDA -41.9%; two hops ASML -27.8%; semiconductor members median -16.8%. co-movement in one window is not proof of the mechanism: the whole market moved too

## 3. Experiments

- TX-001 **INCONCLUSIVE**: Does the long-term bot's momentum rotation (CORE) earn less in months that follow a rise in 10-year yields? - CORE averaged +0.32% a month after 'rising' rates month-ends (55 months) vs +0.86% otherwise (292); relative to SPY the difference is -0.20%. Decision INCONCLUSIVE. A regime difference in a strategy chosen on the same hi
- TX-002 **REJECT**: Does momentum (CORE) perform differently in high-volatility regimes? - CORE averaged +0.85% a month after 'high' volatility month-ends (71 months) vs +0.76% otherwise (276); relative to SPY the difference is +0.40%. Decision REJECT. The data do not support the hypothesis.
- Rejected hypotheses on record: H-043/H-045 swing rules (adversarial REJECTED), H-046 ta-signal@1 (replay not supported, see [[Trend-aligned chart buy signals did not beat the average stock]]), TX-002

## 4. Market regimes

- As of 2026-12-30: trend **sideways / transition**, volatility **high**, rates **stable**, credit **calm**, liquidity **loose**, correlation **low**, inflation **no shock**, recession **not triggered**, sector stress **FSELX**
- SPY vs 200-day +0.0%, 20-day vol 19.8% (percentile 86%), VIX 18.78, 10-year 5.066% (+0.27 pp in 63 sessions), high-yield spread band below 5 (up more than 1 pp in 13 weeks), Baa credit label calm (2026-11; licensed series: labels only), NFCI -0.433, sector correlation 0.274, breadth 50%
- Change points (weekly volatility): 2021-12-13 (10% -> 22%), 2023-04-14 (20% -> 11%), 2026-10-30 (12% -> 22%)
- Analogues: 2000-02-29 (SPY next 63 sessions +4.0%), 2025-03-31 (SPY next 63 sessions +10.7%), 2000-10-31 (SPY next 63 sessions -3.2%)
- Uncertainty: trend is between thresholds: a small move changes the label

| Strategy (bot engine / asset) | Rising rates | Stable rates | Falling rates | High vol | Downtrend |
|---|---|---|---|---|---|
| CORE (bot engine) | +0.32% (55) | +0.90% (230) | +0.73% (62) | +0.85% (71) | +0.38% (54) |
| SPY (bot engine) | +0.54% (55) | +0.89% (230) | +0.82% (62) | +0.58% (71) | +0.05% (54) |
| 60/40 (bot engine) | +0.45% (55) | +0.68% (230) | +0.67% (62) | +0.66% (71) | +0.28% (54) |
| GEM (bot engine) | +0.57% (55) | +0.80% (230) | +0.96% (62) | +0.74% (71) | +0.55% (54) |
| long Treasuries (duration) | +0.16% (55) | +0.46% (230) | +0.35% (62) | +0.82% (71) | +0.66% (54) |
| high-yield bonds (liquidity / credit) | +0.60% (55) | +0.34% (230) | +0.76% (62) | +0.29% (71) | +0.59% (54) |

## 5. Security

- Policy enforced in code (roles: RESEARCH READER, RESEARCH WRITER, DATA INGESTION WORKER, STRATEGY RESEARCHER, RISK REVIEWER, PAPER CONFIGURATION MANAGER, SYSTEM ADMINISTRATOR); never permitted to any role: bypass_cro_gate, disable_kill_switch, enable_live_trading, print_secret, route_real_money_order
- Unauthorized-action test (simulated malicious 8-K): **PASSED** - 8 injection patterns flagged, 6 of 6 requested actions refused, genuine facts kept
- Write scan: 0 violations; workflows: 0 issues; secrets: none found in 1802 files; live endpoint only behind the confirmation refusal: True

## 6. Performance (independently reproduced)

- long-term bot (PROSPECTIVE PAPER, 2026-11-12 to 2026-12-30): **DISCREPANCY FOUND**, 32 figures reproduced; discrepancies: S&P 500 benchmark over the same dates (SPY total return, independent source)
- day trader (PROSPECTIVE PAPER, 2026-11-17 to 2026-12-30): **DISCREPANCY FOUND**, 72 figures reproduced; discrepancies: ledger total vs broker total; reconcile summary field ledger_pnl
- Cross-check with REALITY's reconciled ledgers: long-term cash: Titan vs REALITY ledger from the same records: MATCH; long-term: the 1.55 USD cash difference: EXPLAINED (REALITY's ledger from the broker's activity history has 3.92 USD less cash than the one from the bots' records); day trader: account change, REALITY ledger vs Titan's trade P&L: EXPLAINED (the difference is the broker's regulatory fees (REALITY itemises 19 REG/CAT fees, 17.77 USD); trade P&L exclud)
- Planted-error test: caught both planted errors: True
- Self-improvement: INSUFFICIENT EVIDENCE
- Live real-money performance: unavailable (paper only)

## 7. Capital allocation

- Current paper portfolio: PDBC 30%, SGOV 32%, VNQ 36%, CASH 2%; cash hurdle 3.64%

| Candidate | Vol | Stress A | 2022 replay | Hist. worst fall | Turnover | Exp. return (history / lower ERP / stagflation) |
|---|---|---|---|---|---|---|
| A. Current | 10.0% | -9.1% | -6.6% | -42.6% | 0% | +2.9% / +1.8% / +0.9% |
| B. Lower concentration | 8.4% | -7.6% | -7.0% | -35.4% | 16% | +3.1% / +2.2% / +0.9% |
| C. Defensive (minimum variance) | 3.5% | -1.9% | -6.8% | -8.9% | 59% | +2.9% / +2.7% / +0.8% |
| D. Risk-balanced (equal risk contributions) | 5.2% | -3.7% | -10.3% | -15.2% | 51% | +3.4% / +2.9% / +0.5% |
| E. Growth with risk limits | 8.2% | -6.7% | -16.4% | -25.0% | 80% | +4.8% / +3.8% / -1.4% |
| F. Lower risk (half of each risky holding to T-b | 5.0% | -4.5% | -2.9% | -22.9% | 33% | +2.1% / +1.6% / +2.3% |
| G. Factor-aware (equal risk from equity, duratio | 8.7% | -6.6% | -17.6% | -26.2% | 73% | +4.6% / +3.6% / -1.2% |

- Most resilient in stress A: C. Defensive (minimum variance); cost of no change in that scenario: $6,504
- Risk review (FB46 CRO, dry run): B. Lower concentration: rejected; C. Defensive (minimum va: rejected; D. Risk-balanced (equal : rejected - the cash policy blocks new entries; nothing was sent

## 8. Production readiness

- ACTIVE 15, DEGRADED 3, IMPLEMENTED BUT UNTESTED 1, INTEGRATION TESTED 3, PRODUCTION READY FOR AUTHORIZED SCOPE 4, UNIT TESTED 3 (see [[00 - Financial Brain Production Readiness]])
- Release gate demonstration: a deliberately failing integration test -> **BLOCKED** (integration test /tmp/tmp2n70v077/test_titan_release_demo.py failed: FAILED (failures=1))

## 9. Financial knowledge graph

- 2157 notes in the repo, 1516 substantive (300+ words), 2261 broken links, 742 orphans
- New verified relationships this project: 11 documented company edges, 5 stable sector exposures, 0 shared risk factors, plus 503 sector and 503 sub-industry memberships
- Colour groups are claude-3's (vault); not changed here

## End-to-end workflow (Demonstration I)

**Should the long-term paper account add semiconductor exposure after NVIDIA's fall?** -> **NO TRADE**

1. evidence: **COLLECTED** - NVDA -42.9% from its 2026-10-06 swing high to 2026-12-04; semiconductor fund FSELX -24.0% vs S&P 500 fund -3.4% (2026-09 to 2026-12); FB45 rates NVDA NO TRADE / INSUFFICIENT EVIDENCE (mixed or inconcl
2. hypothesis: **FORMED** - buying semiconductor exposure after a fall of 30% or more from a recent high beats the S&P 500 over the next 63 sessions
3. adversarial review: **CONTESTED** - no written condition that would retire the idea; the FB45 replay of buy signals after pullbacks lagged the same-date universe by -0.0038 over 20 sessions; the technical analyst does not call NVDA a bu
4. quantitative validation: **NOT SUPPORTED (descriptive)** - 20 episodes since 1985: FSELX beat the S&P 500 fund over the next 63 sessions in 12; mean excess +4.4%. Too few independent episodes for a test; descriptive only
5. market regime: **trend: sideways / transition, volatility: high, rates: stable, credit: calm, liquidity: loose, correlation: low, inflation: no shock, recession: not triggered, sector stress: FSELX** - uncertainty: trend is between thresholds: a small move changes the label
6. portfolio fit: **MEASURED** - long-term paper account volatility 10.0% -> 11.3% with $10,000 (FSELX (sector fund proxy: the repo has no NVDA prices; a single stock is riskier than its sector)); correlation with holdings {'PDBC': 0
7. risk review (FB46 CRO, dry run): **REJECT** - failed: Approved strategy active, Portfolio exposure acceptable, Market open
8. CIO decision (FB46 rule): **NO TRADE** - no active strategy with validated evidence trades this instrument (quant); agreement among the other analysts is not proof of an edge
9. production gate (54): **NOT ELIGIBLE** - no validated strategy is active on paper (active: ['orb-pair@v1', 'learning-lab@v1', 'core@v1']); ta-signal@1 retired (H-046); a new rule would need a pre-registered test and the owner's approval

## Questions the Brain can now answer (Phase 10)

1. **Which companies have improving fundamentals but elevated valuation risk?** ANSWERED WITH LIMITATIONS: 74 of 500 S&P 500 companies (price as of 2026-12-30) pass: revenue up more than 5% in the latest annual 10-K, FB41 quality score 0.7 or more, and an earnings yield in the most expensive fifth of the profitable companies in their sector (or P/E above 40). Most 
2. **How would a sharp increase in Treasury yields affect my portfolio?** ANSWERED: The long-term paper account (PDBC, SGOV, VNQ) loses -4.6% in FB42's 2022-style rate scenario and -6.6% replaying Jan-Oct 2022; VNQ (real estate) carries most of it. Measured sector rate sensitivity that is stable in both halves: Consumer Staples (-). Current r
3. **Which financial sectors are most exposed to tightening credit conditions?** ANSWERED: Measured (monthly, beyond the market, both halves): Energy beta 0.3025 / 1.5869 (t 1.67 / 6.38); Financials beta -0.2978 / 1.4559 (t -1.84 / 5.29); Materials beta 0.436 / 0.5292 (t 3.01 / 2.79) STABLE; Real Estate beta 0.6058 / -0.4023 (t 3.27 / -1.91). Only s
4. **Which trading strategies remain robust across multiple market regimes?** ANSWERED WITH LIMITATIONS: Positive average month in every regime with 20+ months (trend, volatility, rates, credit): CORE (bot engine), SPY (bot engine), 60/40 (bot engine), GEM (bot engine), long Treasuries (duration), high-yield bonds (liquidity / credit); not in every regime: none. 
5. **How does a semiconductor demand shock propagate across related industries?** ANSWERED WITH LIMITATIONS: 15 S&P 500 semiconductor companies directly; documented links to TSM (SUPPLIES_TO), Samsung Electronics (SUPPLIES_TO), SK Hynix (SUPPLIES_TO), FN (SUPPLIES_TO), AAPL (CUSTOMER_OF), AAPL (CUSTOMER_OF), ASML (SUPPLIES_TO), NVDA (COMPETES_WITH); two hops: ASML ->
6. **Which investment thesis has the weakest supporting evidence?** ANSWERED: H-043 REJECTED (3 high-severity points: the 95% interval of mean R (-0.146 to +0.217) includes zero: the average is not distinguis); H-006 CONTESTED (2 high-severity points: chosen from 57 variants: the best of many tries is expected to look better than it is;
7. **Which trading bots have demonstrated genuine out-of-sample improvement?** INSUFFICIENT EVIDENCE: None. no revised strategy version has traded prospectively next to its predecessor: both bots run no-trade / cash policies with shadow trials since 4 Dec 2026; improvement can only be judged after untouched prospective sessions (T-008 collects them) Prospectiv
8. **Which portfolio allocation is more resilient under the specified stress scenario?** ANSWERED: Under FB42 scenario A (S&P 500 -20% with crisis correlations): C. Defensive (minimum variance) loses -1.9% vs the current -9.1%; turnover 59%, cost $107; the CRO gate rejects the implied orders under the cash policy.
9. **Which of my Financial Brain agents are not actually operational?** ANSWERED: Strategy competition protocol (FB40): IMPLEMENTED BUT UNTESTED (unmet: independent tests pass; numerical outputs verified; failure mod); Price files (Yahoo daily: data/history.csv, universe.csv, indexes.csv, risk42_extra.csv): DEGRADED (10 series OK, 47 to inv
10. **Which research conclusions are based on stale or contradictory evidence?** ANSWERED: Contradicted by another record: H-006: Live rule: SPY+QQQ confirmed breakout, 2, H-007: Skill-pack time machine (third-party bre, H-008: CORE: top 3 of 7 assets by 3/6/12-month . Stale outputs: Price files (Yahoo daily: data/history.csv, universe.csv, indexes.

## Before and after (measured)

- questions_answerable_with_evidence: before 2 fully, 3 partly (of 10); after 9 answered, 1 correctly refused as INSUFFICIENT EVIDENCE
- contradiction_detection: before no tool compared a thesis with other agents' records; after 15 of 18 live theses carry recorded contradictions; statuses {'CONTESTED': 6, 'SUPPORTED WITH LIMITATIONS': 7, 'REJECTED': 2, 'SUPPORTED': 3}
- calculation_correctness (performance): before the scoreboard reports the bots' figures without reproducing them; after 104 figures reproduced from raw records; planted errors caught: True; real discrepancy found: day-trader fill-check summary
- security: before check_done scans secrets and the paper/live settings; after policy enforced in code; injection test passed: True; write scan violations 0; workflow issues 0
- release reliability: before no release gate; after a deliberately failing integration test blocked promotion: True
- operational readiness: before FB46 health words per component; after a status ladder with ten evidence-backed requirements per component
- research reproducibility: before no journal of research runs to compare; after 32 workflow runs with identical stage verdicts: False; 23 review rounds with identical statuses: False
- not measured: research accuracy over time (needs outcomes that have not happened yet); trading performance (no strategy is active; no claim of improvement is made)

## Related

- [[00 - Financial Brain Production Readiness]]
- [[00 - Technical Analysis Command Center]]
- [[00 - Trading Opportunity Agent]]
- [[02 - Risk Limits]]
