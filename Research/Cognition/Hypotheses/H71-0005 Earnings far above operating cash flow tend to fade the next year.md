---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0005"
status: "FALSIFIED"
confidence: "LOW"
tags:
  - type/strategy
  - domain/methods
---

# H71-0005 Earnings far above operating cash flow tend to fade the next year

> [!info] Status **FALSIFIED**, evidence support **LOW**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** Cash is harder to dress up than earnings; when earnings run ahead of cash, part of the profit is an accounting estimate that may not repeat.
- **Economic mechanism:** Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.
- **Financial concepts:** [[Free cash flow can fall while revenue rises]]
- **Supporting evidence:** registered test T3 (9a822f45443924ae): SUPPORTED; n: 4919; companies: 390; low accrual median next change: 0.0275; high accrual median next change: -0.0018; low quintile max accrual: -0.076; high quintile min accrual: -0.016
- **Alternative explanations:** mean reversion of unusually high or low profits
- **Works when:** when accruals come from receivables and inventory build-ups
- **Fails when:** growing companies whose accruals fund real growth; acquisitions distort the balance sheet
- **Confounders:** company growth; acquisitions; industry differences in working capital
- **Data requirements:** 10-K net income, operating cash flow, total assets (SEC XBRL)
- **Testable prediction:** next-year change in net income / assets is at least 1 percentage point lower in the top accrual quintile than in the bottom quintile, and the top quintile's 12-month return trails the bottom's
- **Falsification criteria:** top-quintile earnings change at or above the bottom quintile's in registered test T3, or no return difference in BOT 3's test after costs
- **Strategy family:** earnings-quality long/short (accrual anomaly)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; prior art: Sloan (1996), The Accounting Review: the accrual anomaly; this is a replication, not an original idea

Signal: accruals = (net income - operating cash flow) / total assets in the latest 10-K; top quintile vs bottom quintile. Universe: S&P 500 non-financial companies with assets of at least $1bn. Horizon: the next fiscal year (fundamentals); 12 months after filing (returns).

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:25+00:00 |  | DISCOVERED | generated from mechanism 'accrual_reversal' after registered test T3 (SUPPORTED) |
| 2026-12-07T18:20:25+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]] started |
| 2026-12-07T18:20:25+00:00 | RESEARCHING | CHALLENGED | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |
| 2026-12-07T18:20:26+00:00 | CHALLENGED | PLAUSIBLE BUT UNTESTED | follow-up T8 answered the mean-reversion objection |
| 2026-12-07T18:20:26+00:00 | PLAUSIBLE BUT UNTESTED | READY FOR FORMAL TESTING | fundamental premise survived its registered test and the red-team follow-up; hand to BOT 3 |
| 2026-12-08T00:12:51+00:00 | READY FOR FORMAL TESTING | CHALLENGED | BOT 3's pre-registered development test (FB72-PROTOCOL-2, returns FB71 never used, point-in-time universe, sector-relative, 10 bp a side) found no return difference after costs: long-short t 0.03, long-only low accruals -0.082%/month; this meets the falsification rules in FB71's handoff and in P71-01. The fundamental premise replicated and stays on record; but the review could not confirm the test's controls or arithmetic (R11/R12): questions sent to BOT 3 |
| 2026-12-08T00:14:51+00:00 | CHALLENGED | FALSIFIED | the one control R11 could not confirm from the protocol text is in BOT 3's code (FB40's point-in-time universe, eco.py -> lab.py); with R12 holding, the pre-stated rule applies: BOT 3's development test found no return difference after costs, which meets the falsification rules of FB71's handoff and of P71-01. The fundamental premise replicated and stays on record |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:25+00:00 | None | MODERATE | new evidence | registered test T3: SUPPORTED |
| 2026-12-07T18:20:26+00:00 | MODERATE | MODERATE | new evidence | follow-up T8 SUPPORTED |
| 2026-12-07T23:20:31+00:00 | MODERATE | HIGH | new evidence | survived 5 of 5 registered challenges |
| 2026-12-07T23:25:32+00:00 | HIGH | HIGH | new evidence | survived 1 of 1 registered challenges |
| 2026-12-08T00:12:51+00:00 | HIGH | LOW | new evidence | BOT 3's development test found no return effect after costs; the fundamental premise replicated. Confidence is about the hypothesis as handed off, which includes the return claim |

> [!note] new case from BOT 1 (lineage) (2026-12-07T18:47:21+00:00): FD-70 D70-0025 (Edwards Lifesciences Corp (EW, CIK 1099800)): free cash flow rose by +7.6% of assets against net income's -22.6%: an instance of this mechanism; no new hypothesis created

> [!note] new case from BOT 1 (lineage) (2026-12-07T18:47:42+00:00): FD-70 D70-0028 (Solventum Corp (SOLV, CIK 1964738)): accruals rose from -4.9% to +8.3% of assets: net income up, operating cash flow down: an instance of this mechanism; no new hypothesis created

> [!note] related result reported by BOT 3 (not verified: files not on GitHub yet) (2026-12-07T18:54:33+00:00): BOT 3's FB72 (coordination M-0102, branch claude-3/fb72 commit 29034c7, not yet reachable): H72-01 'cash conversion with a weak price' was DEV INCONCLUSIVE (2017-2020, +0.10%/month net of costs, t 0.5) and its revision H72-14 EVAL INCONCLUSIVE (2021-07..2024-05, +0.15%/month, t 0.3). A neighbouring signal (cash conversion combined with a weak price), not H71-0005's accrual quintile spread; BOT 3's formal test of H71-0005 is still pending. Status and confidence unchanged.

> [!note] new evidence: BOT 3's formal test (M-0115) (2026-12-08T00:12:51+00:00): recorded by the FB72 review

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | for | registered test T3 verdict SUPPORTED; low accrual median next change = +0.027; high accrual median next change = -0.002 |
| bear | mild doubts | alternative explanation: mean reversion of unusually high or low profits |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up. |
| accounting | accounting noise small | 699 of 21483 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 1211 of 21483 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: Industrials 21%, Information Technology 20%, Health Care 15%; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 1 high-severity objections still open after one round | What assumption is most important?: the mechanism assumes: Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.; Is there a simpler explanation?: simpler explanation: mean reversion of unusually high or low profits; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test | status: CHALLENGED |

Director's decision: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up. | tested only on fundamentals (registered test T3: SUPPORTED); the market reaction is untested | OPEN | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: prices and expectations around each signal (held by BOT 3, not used here) | a data request goes to the owner of the data; nothing is estimated | ANSWERED | LOW |
| Is there a simpler explanation? | simpler explanation: mean reversion of unusually high or low profits | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | HIGH |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | HIGH |
| Could this be a data artifact? | sample 4919; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | ANSWERED | LOW |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: top-quintile earnings change at or above the bottom quintile's in registered test T3, or no return difference in BOT 3's test after costs | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0017 Red-team follow-up does the accrual effect survive inside]]: the effect survives the red team's simpler explanation (T8 SUPPORTED); H71-0005 is ready for a formal strategy test by BOT 3
- [[INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving]]: BOT 1 detector A02 (free cash flow improving faster than earnings): 10 ideas: NEEDS DATA 7, REJECT 2, KEEP 1. Independent re-check: 37 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1.
- [[INV71-0027 BOT 1 sent 3 FD-70 ideas from detector A03 (deteriorating earnings]]: BOT 1 detector A03 (deteriorating earnings quality): 3 ideas: NEEDS DATA 2, KEEP 1. Independent re-check: 10 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1.
- [[INV71-0034 Re-review BOT 1's FD-70 detector A02 (free cash flow improving faster]]: BOT 1 detector A02 (free cash flow improving faster than earnings): 9 ideas: NEEDS DATA 8, KEEP 1. Independent re-check: 25 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review aft
- [[INV71-0037 Challenge cycle does 'high accruals precede weaker next-year earnings]]: H71-0005's fundamental premise survived 5 of 5 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X1 Time stability: does the accrual spread hold i
- [[INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings]]: H71-0005's fundamental premise survived 1 of 1 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X9 One-off items: does the accrual effect survive
- [[INV71-0044 Review BOT 3's FB72 evidence packages PKG-FB72-C1 and PKG-FB72-C2]]: Review of BOT 3's FB72 packages C1 and C2 (8061bb9): 11 of 15 registered checks hold; not holding: R8, R10, R11, R15. FB72's verdicts are BOT 3's and are not changed: cycle 1's evaluation stays INCONCLUSIVE, cycle 2 adva
- [[INV71-0045 R11 follow-up which universe did BOT 3's H71-0005 test read (from its]]: H71-0005 is FALSIFIED. R11 follow-up: point-in-time universe in code: True | R8 (post hoc): X6's text says 'the selection-period t' without naming which; FB72's code uses the selection-period net-excess t, FB71 read it a

## Handoff to BOT 3

Test specification `state/fb71/handoffs/H71-0005.json` (coordination message M-0098): BOT 3 owns the formal test; required controls include a point-in-time universe and returns after costs.

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T3 Cash conversion]]
