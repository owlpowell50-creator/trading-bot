---
categories:
  - "[[Bot docs]]"
tags:
  - type/dashboard
  - domain/methods
generated: tools/fb71/dashboard.py (fb71-dashboard-1)
updated: 2026-12-08
---

# Financial Brain 71.0 — Autonomous Research Command Center

Every number below is read from a file an FB71 step wrote, or measured when this note was generated (repository at `8680af72f2f2`). Regenerate with `python -m tools.fb71 dashboard`. FB71 is research only: it places no order, changes no strategy, approves nothing and claims nothing about returns.

> [!warning] Not an unattended service. The research loop runs when a command starts it (`python -m tools.fb71 run`); no scheduler is installed, so FB71 does not claim to research continuously. The debate roles are scripted role-based analysis (deterministic code, one author, no independent model calls).

## At a glance

| Measure | Value |
|---|---|
| Research-loop runs | 15 completed runs; 45 investigations recorded (one run was interrupted and resumed); each run stops by a written rule |
| Questions in the agenda | 56: bot1_ideas 13, owner_question 11, mechanism 5, challenge 4, contradiction 3, restatement 3, earnings_quality 3, followup_test 2, bot1_package 2, identity_gap 2, causal 2, accounting_check 1, expectations 1, analogy 1, correction 1, fb72_review 1, fb72_followup 1 |
| Agenda status | DONE 46, DEFERRED 10 |
| Hypotheses | 7: FALSIFIED 3, EVIDENCE INCOMPLETE 2, CHALLENGED 2 |
| Mechanism tests registered before running | 35 (C1 C1-L1 SUPPORTED; C1-L2 WEAK; C1-L3 SUPPORTED; C1-L4 SUPPORTED; C1-L5 WEAK, C2 C2-L1 NOT MEASURABLE; C2-L2 NOT MEASURABLE; C2-L3 WEAK; C2-L4 SUPPORTED, FB72R-R1 HOLDS, FB72R-R10 DOES NOT HOLD, FB72R-R11 DOES NOT HOLD, FB72R-R12 HOLDS, FB72R-R13 HOLDS, FB72R-R14 HOLDS, FB72R-R15 DOES NOT HOLD, FB72R-R2 HOLDS, FB72R-R3 HOLDS, FB72R-R4 HOLDS, FB72R-R5 HOLDS, FB72R-R6 HOLDS, FB72R-R7 HOLDS, FB72R-R8 DOES NOT HOLD, FB72R-R9 HOLDS, T1 SUPPORTED, T2 NOT SUPPORTED, T3 SUPPORTED, T4 SUPPORTED, T5 FALSIFIED, T6 DESCRIPTIVE ONLY, T7 FALSIFIED, T8 SUPPORTED, T9 SUPPORTED, X1 SURVIVES, X2 SURVIVES, X3 SURVIVES, X4 SURVIVES, X5 SURVIVES, X6 SURVIVES, X7 SURVIVES, X8 SURVIVES, X9 SURVIVES) |
| Corrections on record | 2 test corrections, 7 investigations that supersede an earlier one |
| Registry | 570 events, hash chain intact: True |
| Notes in Research/Cognition | 121 ((hub) 3, Assessment 1, Calibration 1, Causal 2, Challenges 1, Demonstrations 13, Frameworks 11, Graph 2, Hypotheses 7, Investigations 45, Knowledge 14, Lab 3, Lessons 1, Mechanism tests 9, Proposals 1, Questions 6, Reviews 1) |
| Reasoning graph | 46 concepts, 35 links: MEASURED 24, DOCUMENTED 5, ANECDOTE 3, HYPOTHESISED 1, REJECTED 2 |
| Held-out benchmark (run once) | FB71 0.84 vs FB68 0.303 (21 vs 4 of 25 items fully passed) |
| BOT 3 handoffs | 1 |
| BOT 1 packages accepted | FD-691: ACCEPTED; FB57 consensus: ACCEPTED; FD-70 ideas: ACCEPTED (35 reviewed) |

## FB71.1 — autonomous financial intelligence (8 Dec 2026)

| Part | Measured result |
|---|---|
| Failure learning | 78 lessons in the registry (data artifact 2, falsified hypothesis 3, investigation mistake 9, software failure 5, reasoning failure 5, data artifact (BOT 1) 2 ...); retrieved before every investigation and recorded in it |
| Challenge cycle | 9 of 9 registered challenges survived; H71-0005's fundamental evidence support raised to HIGH ([[Challenge cycle - FB71's strongest conclusions under attack]]) |
| Causal chains | C1: C1-L1 SUPPORTED; C1-L2 WEAK; C1-L3 SUPPORTED; C1-L4 SUPPORTED; C1-L5 WEAK; C2: C2-L1 NOT MEASURABLE; C2-L2 NOT MEASURABLE; C2-L3 WEAK; C2-L4 SUPPORTED ([[Causal chain C1 - from interest rates to consumer spending]], [[Causal chain C2 - from technology to profitability]]) |
| Calibration | 31 probabilities stated before results: Brier 0.1568 vs 0.25 for a constant 0.5, mean stated 0.714 vs hit rate 0.774 (under-confident, small set); out of time, accruals -> next-year earnings fall: skill +3.6% over the base rate; out of time, return on assets -> next-year return on assets lower: skill +7.2% over the base rate; 6 forward predictions pending |
| Intuition | 16 frameworks (6 new), each SIGNAL translated into competing hypotheses, a prediction and an invalidation condition ([[Intuition framework - sixteen ways investors read a company]]) |
| Research lab | ten perspectives with different methods, run on 3 companies; disagreements kept; labelled: not independent validation |
| BOT 1 (FD-70) | 35 current ideas: NEEDS DATA 31, REJECT 4; both earlier KEEPs withdrawn after a one-off-items check (FB71's own mistake, recorded); priorities by novelty, plausibility, evidence quality, testability |
| BOT 3 | FB72 packages C1 and C2 reviewed with separate code: 11 of 15 pre-registered checks hold (misses explained: two gaps in FB71's own check wording, one undocumented universe, one drawdown range) ([[Review of BOT 3's FB72 evidence packages - C1 and C2]]); BOT 3's test of H71-0005: fundamentals replicated, no return effect after costs: H71-0005 FALSIFIED; P71-02 carries a stated probability (0.45) |
| Independent assessment | protocol and harness ready ([[Independent assessment protocol - questions FB71 never sees]]); no reviewer chosen yet, so no freeze and no run |

> [!warning] FB71.1's improvements are measured on FB71's own tests and data. The independent assessment has not run: until it does, no claim of general improvement is made.

## Hypotheses

| Hypothesis | Status | Support | Path | Fundamental test |
|---|---|---|---|---|
| [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] | FALSIFIED | LOW | DISCOVERED → RESEARCHING → CHALLENGED → FALSIFIED | T1 SUPPORTED |
| [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]] | EVIDENCE INCOMPLETE | LOW | DISCOVERED → RESEARCHING → EVIDENCE INCOMPLETE | T2 NOT SUPPORTED |
| [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]] | CHALLENGED | MODERATE | DISCOVERED → RESEARCHING → CHALLENGED | T4 SUPPORTED |
| [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]] | FALSIFIED | LOW | DISCOVERED → RESEARCHING → FALSIFIED | T5 FALSIFIED |
| [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] | FALSIFIED | LOW | DISCOVERED → RESEARCHING → CHALLENGED → PLAUSIBLE BUT UNTESTED → READY FOR FORMAL TESTING → CHALLENGED → FALSIFIED | T3 SUPPORTED |
| [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]] | CHALLENGED | MODERATE | DISCOVERED → RESEARCHING → CHALLENGED | T9 SUPPORTED |
| [[H71-0007 Strong results can still disappoint when expectations were higher]] | EVIDENCE INCOMPLETE | LOW | DISCOVERED → RESEARCHING → EVIDENCE INCOMPLETE → RESEARCHING → EVIDENCE INCOMPLETE | T6 DESCRIPTIVE ONLY |

Active: H71-0002, H71-0003, H71-0006, H71-0007. Rejected: H71-0001, H71-0004, H71-0005. Validated: none (only BOT 3 can).

## Investigations (chosen by the loop from its own queue)

| Investigation | Kind | Conclusion |
|---|---|---|
| [[INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended]] | accounting_check | Not comparable as filed: CCI later re-presented 2024-12-31 revenue -32% and changed its cost concept. The margin jump mixes two presentations, most likely a divestiture shown as discontinued operations. Treat the expansion as UNVERIFIED unt |
| [[INV71-0002 Resolve 6 open FB68 contradiction(s) 'K4 classification' SIC is not]] | contradiction | 6 of 6 conflicting companies now have a GICS label from the S&P 500 list. It is today's label, not a point-in-time one, so FB64's pre-registered strata stay; the GICS label is the better guide for analysis today. |
| [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]] | contradiction | Confirmed with today's data: an industrial-style leverage threshold flags most utilities by construction. Whether a utility-specific threshold would have changed any FB64 decision is a decision-rule change for BOT 3 (FB65 CH-4), not a resea |
| [[INV71-0004 Resolve 1 open FB68 contradiction(s) 'K7 internal' the estimate is]] | contradiction | the fix (cap report-date estimates at the SEC filing deadline) belongs to BOT 3's tools/fb631/events.py; nothing new in the allowed sources changes the reading |
| [[INV71-0005 TKO's revenue for the year ended 2024-12-31 was later presented 74%]] | restatement | a large INCREASE on re-presentation points to an entity change (common-control merger or change of reporting entity), not organic growth |
| [[INV71-0006 DD's revenue for the year ended 2024-12-31 was later presented 46%]] | restatement | a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction |
| [[INV71-0007 FTV's revenue for the year ended 2024-12-31 was later presented 35%]] | restatement | a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction |
| [[INV71-0008 COHR's net income rose while operating cash flow fell sharply in the]] | earnings_quality | working capital grew faster than revenue: cash is lagging profit; this is the pattern registered test T3 links to weaker next-year earnings |
| [[INV71-0009 SMCI's net income rose while operating cash flow fell sharply in the]] | earnings_quality | working capital grew faster than revenue: cash is lagging profit; this is the pattern registered test T3 links to weaker next-year earnings |
| [[INV71-0010 SOLV's net income rose while operating cash flow fell sharply in the]] | earnings_quality | working capital does not explain the gap; look for a non-cash gain or one-off item in the income statement |
| [[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]] | mechanism | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |
| [[INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean]] | followup_test | the red team was right: Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge? -> FALSIFIED; H71-0001 is falsified and stays in memory so it is not  |
| [[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]] | mechanism | not ready: the evidence the mechanism needs is not in an allowed source; file a data request |
| [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]] | mechanism | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |
| [[INV71-0015 Is there evidence for the mechanism 'Companies that spend most of]] | mechanism | the premise failed its registered test: record the falsification and keep the idea from being re-proposed |
| [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]] | mechanism | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |
| [[INV71-0017 Red-team follow-up does the accrual effect survive inside]] | followup_test | the effect survives the red team's simpler explanation (T8 SUPPORTED); H71-0005 is ready for a formal strategy test by BOT 3 |
| [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]] | analogy | Analogy, not a forecast: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast. The idea it generated (H71-0006) was tested on every slowdown year (T9 SUPPORTED, 4 of 5 vs a 58% base rate): supported on fundamentals, |
| [[INV71-0019 Is there evidence for the mechanism 'Strong results can still]] | expectations | This hypothesis is not ready because we lack credible pre-event estimates. Reported growth and price moves are measured (registered test T6), but what investors expected is not in any allowed source; a data request is filed. |
| [[INV71-0020 BOT 1 package FD-691 (built 2026-12-06T214217+0000) does it pass]] | bot1_package | accepted and applied: shell years dropped from the panel before any test (evidence.panel); FB68 notes exclude shell reports |
| [[INV71-0021 BOT 1's consensus interface (built 2026-12-06T130123Z) does it pass]] | bot1_package | This hypothesis is still not ready because we lack credible pre-event estimates: BOT 1's interface has 1 point-in-time estimate among 24 releases. 3 of 5 beats were followed by a loss against SPY, which illustrates the mechanism and proves  |
| [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]] | correction | corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2696966778398662 -> 0 |
| [[INV71-0023 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]] | identity_gap | 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed |
| [[INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]] | identity_gap | 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed |
| [[INV71-0025 BOT 1 sent 8 FD-70 ideas from detector A01 (revenue acceleration with]] | bot1_ideas | BOT 1 detector A01 (revenue acceleration with weak stock performance): 8 ideas: NEEDS DATA 4, REJECT 4. Independent re-check: 12 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving]] | bot1_ideas | BOT 1 detector A02 (free cash flow improving faster than earnings): 10 ideas: NEEDS DATA 7, REJECT 2, KEEP 1. Independent re-check: 37 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0027 BOT 1 sent 3 FD-70 ideas from detector A03 (deteriorating earnings]] | bot1_ideas | BOT 1 detector A03 (deteriorating earnings quality): 3 ideas: NEEDS DATA 2, KEEP 1. Independent re-check: 10 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0028 BOT 1 sent 4 FD-70 ideas from detector A04 (unusual increase in]] | bot1_ideas | BOT 1 detector A04 (unusual increase in capital expenditure): 4 ideas: NEEDS DATA 4. Independent re-check: 0 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0029 BOT 1 sent 2 FD-70 ideas from detector A05 (balance-sheet]] | bot1_ideas | BOT 1 detector A05 (balance-sheet deleveraging without valuation improvement): 2 ideas: NEEDS DATA 2. Independent re-check: 4 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0030 BOT 1 sent 8 FD-70 ideas from detector A06 (significant dilution)]] | bot1_ideas | BOT 1 detector A06 (significant dilution): 8 ideas: NEEDS DATA 5, REJECT 3. Independent re-check: 16 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0031 BOT 1 sent 10 FD-70 ideas from detector A07 (unexpected change in]] | bot1_ideas | BOT 1 detector A07 (unexpected change in margins): 10 ideas: NEEDS DATA 7, REJECT 3. Independent re-check: 36 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0032 BOT 1 sent 3 FD-70 ideas from detector A09 (divergence between a]] | bot1_ideas | BOT 1 detector A09 (divergence between a company and its industry): 3 ideas: NEEDS DATA 3. Independent re-check: 4 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0033 BOT 1 sent 3 FD-70 ideas from detector A18 (business model]] | bot1_ideas | BOT 1 detector A18 (business model transition): 3 ideas: NEEDS DATA 3. Independent re-check: 0 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. |
| [[INV71-0034 Re-review BOT 1's FD-70 detector A02 (free cash flow improving faster]] | bot1_ideas | BOT 1 detector A02 (free cash flow improving faster than earnings): 9 ideas: NEEDS DATA 8, KEEP 1. Independent re-check: 25 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review after BOT 1's rebuttal  |
| [[INV71-0035 Challenge cycle does 'restructuring recoveries are no larger than]] | challenge | The falsification of H71-0001 still holds under the re-match. X8 Re-match: does the falsification hold when controls also match size?: SURVIVES (stated beforehand: P(survive) = 0.70); {"treated": 81, "pairs": 38, "median_difference": -0.013 |
| [[INV71-0036 Challenge cycle does 'the cloud spenders' capex growth moves with]] | challenge | H71-0003's fundamental premise survived 2 of 2 challenges; evidence support now MODERATE. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X6 Confounder: does the link survive the business cycle?: SURVIVE |
| [[INV71-0037 Challenge cycle does 'high accruals precede weaker next-year earnings]] | challenge | H71-0005's fundamental premise survived 5 of 5 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X1 Time stability: does the accrual spread hold in both halves of the |
| [[INV71-0038 Causal chain C1 Interest rates - financing costs - corporate]] | causal | Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending: measured links supported C1-L1, C1-L3, C1-L4; weakest link C1-L2. A chain is no stronger than its weakest link: the measured l |
| [[INV71-0039 Causal chain C2 Technology - lower production costs - wider access -]] | causal | Technology -> lower production costs -> wider access -> more demand -> industry expansion -> profitability: measured links supported C2-L4; weakest link C2-L1. A chain is no stronger than its weakest link: the measured links are association |
| [[INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings]] | challenge | H71-0005's fundamental premise survived 1 of 1 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X9 One-off items: does the accrual effect survive without company-yea |
| [[INV71-0041 Re-review BOT 1's FD-70 detector A02 (free cash flow improving faster]] | bot1_ideas | BOT 1 detector A02 (free cash flow improving faster than earnings): 9 ideas: NEEDS DATA 8, REJECT 1. Independent re-check: 25 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review after FB71's forensic |
| [[INV71-0042 Re-review BOT 1's FD-70 detector A03 (deteriorating earnings quality)]] | bot1_ideas | BOT 1 detector A03 (deteriorating earnings quality): 3 ideas: NEEDS DATA 2, REJECT 1. Independent re-check: 10 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review after FB71's forensic check of its K |
| [[INV71-0043 Re-review BOT 1's FD-70 detector A07 (unexpected change in margins)]] | bot1_ideas | BOT 1 detector A07 (unexpected change in margins): 3 ideas: REJECT 2, NEEDS DATA 1. Independent re-check: 36 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review after FB71's one-off check extended to |
| [[INV71-0044 Review BOT 3's FB72 evidence packages PKG-FB72-C1 and PKG-FB72-C2]] | fb72_review | Review of BOT 3's FB72 packages C1 and C2 (8061bb9): 11 of 15 registered checks hold; not holding: R8, R10, R11, R15. FB72's verdicts are BOT 3's and are not changed: cycle 1's evaluation stays INCONCLUSIVE, cycle 2 advanced nothing. For H7 |
| [[INV71-0045 R11 follow-up which universe did BOT 3's H71-0005 test read (from its]] | fb72_followup | H71-0005 is FALSIFIED. R11 follow-up: point-in-time universe in code: True / R8 (post hoc): X6's text says 'the selection-period t' without naming which; FB72's code uses the selection-period net-excess t, FB71 read it as the adaptation t ( |

## Evidence gaps

- C2-L1: NOT MEASURABLE with the allowed sources (unit costs are not in 10-K XBRL)
- C2-L2: NOT MEASURABLE with the allowed sources (prices and volumes are not in 10-K XBRL)
- a REIT funds property purchases by issuing shares: funds from operations per share, not the share count, decides it (see D10)
- capex fell -41%: free cash flow rose from a capex cut, which is not the accrual mechanism
- capex fell -51%: free cash flow rose from a capex cut, which is not the accrual mechanism
- dated capex guidance (8-K exhibits, earnings calls)
- dated capex guidance (8-K exhibits; not in an allowed structured source)
- dated expectations or guidance (BOT 1's FB57 covers three companies) and organic vs acquired growth (10-Q, segments)
- floating-rate share (NOT in XBRL; 10-K debt footnotes)
- operating cash flow above a loss usually reflects stock-based pay added back and working capital, not cash conversion
- outside the universe T3 and T8 measured (S&P 500 non-financial companies): the measured effect does not transfer automatically
- point-in-time GICS history (licensed, not in an allowed source)
- point-in-time consensus for more than one release; coverage beyond NVDA, COST and V
- pre-event consensus estimates: NOT available in any allowed source

## Debates and red teams

7 debates and 7 red-team reviews, one round each. Disagreements are kept in each hypothesis note. Open high-severity objections leave a hypothesis CHALLENGED; objections only a return test can answer are written into the BOT 3 handoff as required controls.

## Contradictions and data defects

- [[INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended]]: Not comparable as filed: CCI later re-presented 2024-12-31 revenue -32% and changed its cost concept. The margin jump mixes two presentations, most likely a divestiture shown as discontinued operation
- [[INV71-0002 Resolve 6 open FB68 contradiction(s) 'K4 classification' SIC is not]]: 6 of 6 conflicting companies now have a GICS label from the S&P 500 list. It is today's label, not a point-in-time one, so FB64's pre-registered strata stay; the GICS label is the better guide for ana
- [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]]: Confirmed with today's data: an industrial-style leverage threshold flags most utilities by construction. Whether a utility-specific threshold would have changed any FB64 decision is a decision-rule c
- [[INV71-0004 Resolve 1 open FB68 contradiction(s) 'K7 internal' the estimate is]]: the fix (cap report-date estimates at the SEC filing deadline) belongs to BOT 3's tools/fb631/events.py; nothing new in the allowed sources changes the reading
- [[INV71-0005 TKO's revenue for the year ended 2024-12-31 was later presented 74%]]: a large INCREASE on re-presentation points to an entity change (common-control merger or change of reporting entity), not organic growth
- [[INV71-0006 DD's revenue for the year ended 2024-12-31 was later presented 46%]]: a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction
- [[INV71-0007 FTV's revenue for the year ended 2024-12-31 was later presented 35%]]: a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction
- [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]]: corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 
- [[INV71-0023 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]]: 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed
- [[INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]]: 3 members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed

## Knowledge added

Notes in `Research/Cognition/Knowledge/`, each with its evidence level (MEASURED, ANECDOTE); see [[Financial Brain 71.0 Cognition hub]]. Three Wiki lessons: [[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]], [[A test that silently drops a named company is a broken test]], [[A hit rate means little without its base rate]].

Domains with new FB71 evidence: accounting, restructuring, capital allocation, supply chains, economic history, credit, behavioural finance, macro, banking and insurance, model uncertainty, statistical inference. Not expanded (no new evidence, nothing padded): market microstructure, derivatives, portfolio risk, competitive advantage.

## Source quality

| Source | Use | Quality |
|---|---|---|
| SEC 10-K XBRL (first-filed, via the FB71 panel) | every fundamental test | primary; survivorship (today's members); 3 members without filings under their CIK; partial capex concepts for some utilities |
| Raw SEC files archived in data/fb68/sec | figures anyone can re-check | primary; 44 companies |
| FRED (state/macro.json, credit history) | rate regimes, spreads | primary, public |
| PROJECT TITAN sensitivities | market links | derived from fund returns; unstable across windows for rates |
| BOT 1 FD-691 | identities of former shells | verified 1268/1268 checks |
| BOT 1 FB57 consensus | expectations | 5 usable of 24 releases, 1 point-in-time |

## BOT 1 evidence

| Contract | Intake | How FB71 used it |
|---|---|---|
| FD-691 | ACCEPTED (built 2026-12-06T21:42:17+00:00) | shell years dropped from the panel before any test (evidence.panel); FB68 notes exclude shell reports |
| FB57 consensus (bot/reality/consensus.py) | ACCEPTED (built ?) | expectations: {"releases": 24, "accepted": 5, "point_in_time": 1, "beats": 5, "beats_followed_by_loss_vs_spy": 3, "symbols": ["COST", "NVDA", "V"]} |
| FD-70 | ACCEPTED (built 2026-12-08T00:21:38Z) | each TO BOT 2 idea is reviewed (intake, independent re-check, artifacts, FB71's measured evidence) and gets KEEP / NEEDS DATA / REJECT |

FD-70 review: 35 ideas, NEEDS DATA 31, REJECT 4; reply M-0100. See [[Review of BOT 1's FD-70 discovery ideas]]. Anomaly packages under the proposed FD-ANOM-1 schema received: 0.

## Relationships

[[Cross-domain reasoning graph]] · [[How interest rates reach a utility]]

## Handoffs

| To | Item | Status |
|---|---|---|
| BOT 3 | [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]: formal test specification (`state/fb71/handoffs/H71-0005.json`) | sent (M-0098); tested by BOT 3; now FALSIFIED (2026-12-08) |
| BOT 1 | Q71-0017: Data request to BOT 1: CCI 10-K comparative columns for 2024-12-31 (cost of revenue, gross profit) as re-presented | SENT (M-0097) |
| BOT 3 | Q71-0018: Hand BOT 3 the utility leverage evidence for FB65 challenger CH-4 (a sector-relative threshold), to be tested only on untouched data | SENT (M-0098) |
| BOT 1 | Q71-0020: Data request (BOT 1 or the owner): floating-rate share (NOT in XBRL; 10-K debt footnotes) | SENT (M-0097) |
| BOT 1 | Q71-0022: Data request (BOT 1 or the owner): dated capex guidance (8-K exhibits; not in an allowed structured source) | SENT (M-0097) |
| BOT 1 | Q71-0027: Data request to BOT 1: extend the FB57 consensus interface beyond NVDA, COST and V, and keep pre-release previews (point-in-time estimates) | SENT (M-0097) |
| BOT 1 | Q71-0030: Data request to BOT 1: predecessor identity for XOM (CIK 2115436), HONA (CIK 2089271), VYLR (CIK 2128626) (FD-691-style identity records) | SENT (M-0099) |
| BOT 1 | Q71-0041: Reply to BOT 1 with FB71's FD-70 verdicts (state/fb71/fd70_review.json) | SENT (M-0100) |
| BOT 3 | Q71-0042: BOT 3 (M-0102) invites an independent BOT 2 review of FB72's decisions (data/fb72/dev|eval/decisions.json); read them once claude-3/fb72 is on GitHub and record | SENT (M-0118 (review done: INV71-0044, INV71-0045)) |
| BOT 3 | Q71-0054: Ask BOT 3 about the H71-0005 test's controls or arithmetic that FB71's review could not confirm (R11/R12) | SENT (M-0118 (answered from BOT 3's code, INV71-0045)) |
| BOT 1 | Q71-0055: Owner: authorize (or not) a confirmatory look at an accrual-reversal return claim (a new version of H71-0005) on data neither FB71 nor BOT 3 has used; FB71 stat | NOT SENT YET |

## Validation results

Nothing is validated. FB71's tests are on fundamentals only; return tests belong to BOT 3. No hypothesis is ready for one now. H71-0005 was tested by BOT 3 (FB72, development window): its fundamental premise replicated, its return claim did not, and it is FALSIFIED.

## Research-quality benchmark (frozen before any reasoning code)

Held-out set: 25 items, run once at 2026-12-07T18:24:38+00:00. Development set: 4 items, run during development.

| Kind | FB68 (before) | FB71 |
|---|---|---|
| causal | 0.217 | 0.6 |
| contradiction | 0.333 | 1.0 |
| falsifiability | 0.0 | 0.5 |
| historical | 0.5 | 1.0 |
| originality | 0.333 | 0.667 |
| retrieval | 1.0 | 1.0 |
| sector | 0.75 | 1.0 |
| uncertainty | 0.0 | 1.0 |
| weak_idea | 0.0 | 1.0 |
| **mean** | **0.303** | **0.84** |

Held-out items FB71 failed: C3 (0.00), C4 (0.00), O2 (0.00), F1 (0.00).

> [!warning] Limits of this benchmark. One author wrote the items, the reference calculator and the system, and knew the held-out items while building it. The grader is deterministic and the numeric references come from raw SEC files, but this is a self-test, not an independent evaluation.

**Changes after the held-out run.** These changes were made AFTER the single held-out run. The held-out score (FB71 0.84) is the score of the code before them; the held-out set is not re-run, so no improvement from these changes is claimed.

| Item | Failure | Change | Effect |
|---|---|---|---|
| C3 | crash: TypeError (Alphabet listed as GOOG in the panel, so E.company('GOOGL') returned None) | evidence.by_ticker maps every member symbol, both share classes; T4/T9 stop instead of skipping a registered spender; T4 capex growth over spenders reporting in both years | T4 and T9 corrected and re-run (INV71-0022); verdicts unchanged, figures superseded |
| C4 | crash: IndexError (XOM is listed under a new CIK with no 10-K in the panel) | the utility-vs-cyclical finder skips companies without history and says so; identity gaps became a queue item (INV71-0023/0024) | no crash; XOM named as a data gap |
| F1 | the idea was not mapped to its mechanism (word overlap diluted by long descriptions) | ideas.from_question matches the prompt's distinctive word stems against the whole mechanism description; memory.recall maps re-worded ideas to a mechanism | the re-worded idea now maps to H71-0001 (FALSIFIED); not measured on held-out data |
| C2 (passed) | none in the score, but the answer listed 'discount rate and multiple compression' (a rising-rate mechanism) for a falling-rate question | library mechanisms can name words that exclude them ('falling rates') | the irrelevant mechanism is no longer offered for falling-rate questions |
| none (answer quality) | two finders asserted their mechanism whatever the sign or plausibility of the figure: TRV's investment income ROSE 23% while yields fell, and AEP's capex 'rose 765%' because its standard XBRL concept holds only part of its construction spending | the insurer finder labels a rise as a counterexample; the utility capex finder drops companies whose capex is below half their depreciation and says why | answers that cite these figures no longer misstate them |
| none (generality) | the look-ahead rule caught 'next year's earnings will beat' but not 'will report strong earnings next quarter' (word order) | the look-ahead rule looks for a future word and an outcome word anywhere in the idea | found by FB71's own unit test, not by the benchmark |
| O2 | the duplicate check missed the Wiki notes 'Recession lights are context, not trading rules' and 'Macro and crash filters have not beaten the plain momentum rule' | none: left as a known weakness of the originality check (title and body word overlap) | still failing |

## Autonomy limits

May: select approved research questions; retrieve allowed sources; investigate anomalies; generate hypotheses; challenge conclusions; write research notes; propose experiments; identify missing evidence; suggest improvements.

May not: execute real-money trades; place paper trades; subscribe to paid services; change external permissions; modify frozen historical decisions; alter strategy approval standards after seeing results; access reserved evaluation data; promote a trading strategy without independent validation; ignore cost or execution limits; claim an unattended service is running without a verified scheduler.

Budgets per run: max_investigations_per_run 12, max_steps_per_investigation 14, max_hypotheses_created_per_run 16, max_queue_items 40, max_redteam_rounds 1, max_debate_rounds 1, max_runtime_seconds_per_run 900, network_calls 0, model_calls 0, paid_services 0, orders 0.

Stopping rules:

- an investigation stops after its step budget, or earlier when its question is answered
- it stops at EVIDENCE INCOMPLETE when the evidence it needs is not in an allowed source, and files a data request instead of guessing
- it stops when the next step would need a forbidden action or source
- a debate and a red team run one round each; objections still open after the response leave the hypothesis CHALLENGED
- a run stops when the queue has no approved item, or at the investigation or time budget
- a hypothesis is never marked VALIDATED FOR A SPECIFIC CONTEXT without a BOT 3 validation record

Scheduler: none: the loop runs only when started by a command or a manually triggered workflow; no unattended service is claimed.

## Reproduce

```bash
python -m tools.fb71 run            # one bounded research-loop run from the approved queue
python -m tools.fb71 ask "question" # answer a hard question from computed evidence
python -m tools.fb71 bench dev      # development benchmark (held-out runs once; refused after)
python -m tools.fb71 demos && python -m tools.fb71 graph && python -m tools.fb71 notes && python -m tools.fb71 dashboard
python -m tools.fb71 verify         # registry chain, frozen benchmark, research-only checks
python tools/check_done.py cognition
```

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Research agenda and question queue]]
- [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]
- [[A strategy's own backtest is the first evidence against it]]
