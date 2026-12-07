---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0007"
status: "EVIDENCE INCOMPLETE"
confidence: "LOW"
tags:
  - type/strategy
  - domain/methods
---

# H71-0007 Strong results can still disappoint when expectations were higher

> [!info] Status **EVIDENCE INCOMPLETE**, evidence support **LOW**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** Price reflects what investors expected, not what happened; good news below expectations is bad news.
- **Economic mechanism:** A stock priced for very high growth falls when growth is merely high; the gap between expected and actual drives the move.
- **Financial concepts:** [[Beating its own guidance is not a surprise to the market]]
- **Supporting evidence:** registered test T6 (344b8af1cd9e5d36): DESCRIPTIVE ONLY; n: 85; fell: 22; share fell: 0.2588; fallers median ey pct in sector: 0.683; risers median ey pct in sector: 0.346
- **Alternative explanations:** valuation multiples fell for all growth stocks (rates), not for missed expectations
- **Works when:** richly valued growth stocks
- **Fails when:** when expectations data is stale or biased
- **Confounders:** market-wide moves; multiple compression from rates
- **Data requirements:** pre-event consensus estimates: NOT available in any allowed source; prices (TITAN derived)
- **Testable prediction:** companies whose results fall short of pre-report expectations underperform even when growth is strong
- **Falsification criteria:** no relation between the expectation gap and returns after the report
- **Strategy family:** earnings-surprise (expectations)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: reported growth minus expected growth before the report. Universe: S&P 500. Horizon: around and after the earnings report.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:26+00:00 |  | DISCOVERED | generated from mechanism 'expectations_gap' after registered test T6 (DESCRIPTIVE ONLY) |
| 2026-12-07T18:20:26+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0019 Is there evidence for the mechanism 'Strong results can still]] started |
| 2026-12-07T18:20:26+00:00 | RESEARCHING | EVIDENCE INCOMPLETE | not ready: the evidence the mechanism needs is not in an allowed source; file a data request |
| 2026-12-07T18:22:48+00:00 | EVIDENCE INCOMPLETE | RESEARCHING | new evidence from BOT 1's consensus interface |
| 2026-12-07T18:22:48+00:00 | RESEARCHING | EVIDENCE INCOMPLETE | still too few point-in-time estimates (1) to test the mechanism |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:26+00:00 | None | LOW | new evidence | registered test T6: DESCRIPTIVE ONLY |
| 2026-12-07T18:22:48+00:00 | LOW | LOW | new evidence | 3 of 5 beats followed by a loss vs SPY: consistent with the mechanism, far too few to count |

> [!note] corrected fact about the data (2026-12-07T18:22:48+00:00): earlier records said no allowed source holds pre-event estimates; BOT 1's FB57 interface holds 1 point-in-time estimate and 4 post-release quotes for COST, NVDA, V

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | cannot argue for | registered test T6 verdict DESCRIPTIVE ONLY; share fell = +0.259; fallers median ey pct in sector = +0.683; risers median ey pct in sector = +0.346 |
| bear | mild doubts | share fell only 26%: close to a coin flip; alternative explanation: valuation multiples fell for all growth stocks (rates), not for missed expectations |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: A stock priced for very high growth falls when growth is merely high; the gap between expected and actual drives the move. |
| accounting | accounting noise small | 0 of 0 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 0 of 0 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data); event-window reactions need intraday or daily prices around the report, which only BOT 3's licensed pipeline holds |
| risk | risks named | sample concentration: ; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 1 high-severity objections still open after one round | What relevant information is missing?: missing: pre-event consensus estimates: NOT available in any allowed source; Is there a simpler explanation?: simpler explanation: valuation multiples fell for all growth stocks (rates), not for missed expectations; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | not ready: the evidence the mechanism needs is not in an allowed source; file a data request | status: EVIDENCE INCOMPLETE |

Director's decision: not ready: the evidence the mechanism needs is not in an allowed source; file a data request

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: A stock priced for very high growth falls when growth is merely high; the gap between expected and actual drives the move. | tested only on fundamentals (registered test T6: DESCRIPTIVE ONLY); the market reaction is untested | ANSWERED | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: pre-event consensus estimates: NOT available in any allowed source | a data request goes to the owner of the data; nothing is estimated | OPEN | HIGH |
| Is there a simpler explanation? | simpler explanation: valuation multiples fell for all growth stocks (rates), not for missed expectations | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | MEDIUM |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | MEDIUM |
| Could this be a data artifact? | sample 85; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | ANSWERED | LOW |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: no relation between the expectation gap and returns after the report | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0019 Is there evidence for the mechanism 'Strong results can still]]: This hypothesis is not ready because we lack credible pre-event estimates. Reported growth and price moves are measured (registered test T6), but what investors expected is not in any allowed source; a data request is fi
- [[INV71-0021 BOT 1's consensus interface (built 2026-12-06T130123Z) does it pass]]: This hypothesis is still not ready because we lack credible pre-event estimates: BOT 1's interface has 1 point-in-time estimate among 24 releases. 3 of 5 beats were followed by a loss against SPY, which illustrates the m

## Connections

- **strong reported growth → multiple compression** (MEASURED): a price can fall when the multiple falls faster than earnings rise. T6: 22 of 85 companies with net income and cash flow up 15%+ fell over the year; fallers' median earnings-yield rank in sector 0.683 vs risers' 0.346

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T6 Expectations]]
