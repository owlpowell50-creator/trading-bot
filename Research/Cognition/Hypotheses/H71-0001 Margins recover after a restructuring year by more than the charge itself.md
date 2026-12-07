---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0001"
status: "FALSIFIED"
confidence: "LOW"
tags:
  - type/strategy
  - domain/methods
---

# H71-0001 Margins recover after a restructuring year by more than the charge itself

> [!info] Status **FALSIFIED**, evidence support **LOW**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** A restructuring charge makes a year look worse than the business is; if investors extrapolate the depressed margin, the recovery is a surprise.
- **Economic mechanism:** Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes.
- **Financial concepts:** [[Free cash flow can fall while revenue rises]]; [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]
- **Supporting evidence:** registered test T1 (b9664dce0ab2b4a5): SUPPORTED; n: 223; median excess margin change: 0.0223; median excess underlying change: 0.0116; share reported up: 0.6726; share underlying up: 0.5919; median charge: 0.0228
- **Alternative explanations:** low margins simply revert to the mean; companies that restructure were already cheap, so returns reflect value, not the charge
- **Works when:** charges tied to closing sites or cutting staff with stated savings; stable revenue
- **Fails when:** charges that recur every year; restructuring forced by falling demand
- **Confounders:** mean reversion of unusually low margins whatever the cause; sector cycles; acquisitions in the same year
- **Data requirements:** 10-K restructuring charges and operating income (SEC XBRL); filing dates (EDGAR); prices (BOT 3)
- **Testable prediction:** the next fiscal year's operating margin, with the charge added back, rises more than the sector median change in at least 55% of cases, and the shares beat their sector over the 12 months after the filing
- **Falsification criteria:** a sector-relative 12-month return at or below 0 on average for the signal group in BOT 3's test, or underlying margin recovery in 50% or fewer of cases
- **Strategy family:** event-driven fundamental (post-restructuring recovery)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: restructuring charges of at least 1.5% of revenue in the latest 10-K, sector-relative. Universe: S&P 500 non-financial companies with revenue of at least $1bn. Horizon: 12 months after the 10-K filing date.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:24+00:00 |  | DISCOVERED | generated from mechanism 'temporary_expense_reversal' after registered test T1 (SUPPORTED) |
| 2026-12-07T18:20:24+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]] started |
| 2026-12-07T18:20:24+00:00 | RESEARCHING | CHALLENGED | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |
| 2026-12-07T18:20:24+00:00 | CHALLENGED | FALSIFIED | follow-up test T7: FALSIFIED; the simpler explanation accounts for the effect |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:24+00:00 | None | MODERATE | new evidence | registered test T1: SUPPORTED |
| 2026-12-07T18:20:24+00:00 | MODERATE | LOW | new evidence | follow-up T7 FALSIFIED |
| 2026-12-07T23:20:29+00:00 | LOW | LOW | new evidence | challenge X8: falsification holds |

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | for | registered test T1 verdict SUPPORTED; median excess margin change = +0.022; median excess underlying change = +0.012; share reported up = +0.673 |
| bear | against | share underlying up only 59%: close to a coin flip; alternative explanation: low margins simply revert to the mean; alternative explanation: companies that restructure were already cheap, so returns reflect value, not the charge |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes. |
| accounting | accounting noise small | 699 of 21483 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 1211 of 21483 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: Industrials 21%, Information Technology 20%, Health Care 15%; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 1 high-severity objections still open after one round | What assumption is most important?: the mechanism assumes: Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes.; Is there a simpler explanation?: simpler explanation: low margins simply revert to the mean; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test | status: CHALLENGED |

Director's decision: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes. | tested only on fundamentals (registered test T1: SUPPORTED); the market reaction is untested | OPEN | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: prices and expectations around each signal (held by BOT 3, not used here) | a data request goes to the owner of the data; nothing is estimated | ANSWERED | LOW |
| Is there a simpler explanation? | simpler explanation: low margins simply revert to the mean | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | HIGH |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | HIGH |
| Could this be a data artifact? | sample 223; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | ANSWERED | LOW |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: a sector-relative 12-month return at or below 0 on average for the signal group in BOT 3's test, or underlying margin recovery in 50% or fewer of cases | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean]]: the red team was right: Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge? -> FALSIFIED; H71-0001 is falsified and stays in 
- [[INV71-0035 Challenge cycle does 'restructuring recoveries are no larger than]]: The falsification of H71-0001 still holds under the re-match. X8 Re-match: does the falsification hold when controls also match size?: SURVIVES (stated beforehand: P(survive) = 0.70); {"treated": 81, "pairs": 38, "median

## Connections

- **mean reversion → margin recovery** (MEASURED): a matched control with an equally low margin recovers as much (T7). T7: treated minus matched control -1.05% over 78 pairs; treated better in 47%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T1 Temporary expenses]]
