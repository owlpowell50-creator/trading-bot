---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0006"
status: "CHALLENGED"
confidence: "MODERATE"
tags:
  - type/strategy
  - domain/methods
---

# H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year

> [!info] Status **CHALLENGED**, evidence support **MODERATE**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** Suppliers build capacity and inventory for the buyers' growth rate, not their level; when growth slows, orders fall faster than spending (the bullwhip).
- **Economic mechanism:** Buyers' capex growth sets suppliers' order growth; a sharp slowdown leaves suppliers and distributors with excess inventory and capacity, so supplier revenue falls even while buyers still spend.
- **Financial concepts:** [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]; [[Order backlog and working capital show an industrial cycle before revenue does]]
- **Supporting evidence:** registered test T9 (57f97cbc7fee339c): SUPPORTED; n: 5; slowdown years: 5; supplier fell after: 4; base rate any two year window: 0.583; share: 0.8
- **Alternative explanations:** supplier revenue falls in many two-year windows anyway (base rate); both follow the economic cycle
- **Works when:** concentrated, inventory-heavy supply chains; booms financed by a few buyers
- **Fails when:** when supplier revenue is driven by other end markets; when a new product cycle (AI accelerators) offsets the slowdown
- **Confounders:** the memory price cycle; the general economy (2015, 2019, 2023 slowdowns); overlapping windows: 2022 and 2023 point to the same 2023 downturn
- **Data requirements:** 10-K capex of spenders and revenue of suppliers (SEC XBRL); dated capex guidance before the year (8-K exhibits; not in an allowed structured source)
- **Testable prediction:** after a sharp slowdown in spender capex growth, constant-set semiconductor revenue falls in that year or the next in at least two thirds of cases
- **Falsification criteria:** supplier revenue fell after one third of slowdown years or fewer (registered test T9); or no better hit rate than the base rate of any two-year window
- **Strategy family:** supply-chain cycle (capex slowdown, supplier downturn)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: the five largest cloud spenders' combined capex growth falling by at least 15 percentage points from the year before (from 10-Ks; earlier from stated capex plans). Universe: S&P 500 semiconductor companies. Horizon: the slowdown year and the year after.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:26+00:00 |  | DISCOVERED | generated from mechanism 'capex_cycle_reversal' after registered test T9 (SUPPORTED) |
| 2026-12-07T18:20:26+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]] started |
| 2026-12-07T18:20:26+00:00 | RESEARCHING | CHALLENGED | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:26+00:00 | None | MODERATE | new evidence | registered test T9: SUPPORTED |
| 2026-12-07T18:26:11+00:00 | MODERATE | MODERATE | corrected historical fact | T9 corrected (the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skippe): verdict unchanged (SUPPORTED) |

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | for | registered test T9 verdict SUPPORTED; share = +0.800 |
| bear | against | small sample (5); alternative explanation: supplier revenue falls in many two-year windows anyway (base rate); alternative explanation: both follow the economic cycle |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Buyers' capex growth sets suppliers' order growth; a sharp slowdown leaves suppliers and distributors with excess inventory and capacity, so supplier revenue falls even while buyers still spend. |
| accounting | accounting noise small | 0 of 0 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 0 of 0 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: ; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 2 high-severity objections still open after one round | What assumption is most important?: the mechanism assumes: Buyers' capex growth sets suppliers' order growth; a sharp slowdown leaves suppliers and distributors with excess inventory and capacity, so supplier revenue falls even while buyer; What relevant information is missing?: missing: dated capex guidance before the year (8-K exhibits; not in an allowed structured source); Is there a simpler explanation?: simpler explanation: supplier revenue falls in many two-year windows anyway (base rate); Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test | status: CHALLENGED |

Director's decision: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Buyers' capex growth sets suppliers' order growth; a sharp slowdown leaves suppliers and distributors with excess inventory and capacity, so supplier revenue falls even while buyer | tested only on fundamentals (registered test T9: SUPPORTED); the market reaction is untested | OPEN | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: dated capex guidance before the year (8-K exhibits; not in an allowed structured source) | a data request goes to the owner of the data; nothing is estimated | OPEN | HIGH |
| Is there a simpler explanation? | simpler explanation: supplier revenue falls in many two-year windows anyway (base rate) | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | MEDIUM |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | HIGH |
| Could this be a data artifact? | sample 5; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | OPEN | HIGH |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: supplier revenue fell after one third of slowdown years or fewer (registered test T9); or no better hit rate than the base rate of any two-year window | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]]: Analogy, not a forecast: one earlier cycle is an anecdote, not a pattern; similarity is not a forecast. The idea it generated (H71-0006) was tested on every slowdown year (T9 SUPPORTED, 4 of 5 vs a 58% base rate): suppor
- [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]]: corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2

## Connections

- **capex slowdown → semiconductors** (ANECDOTE): supplier revenue falls in that year or the next (T9). registered test T9 (SUPPORTED): fell after 3 of 4 slowdowns; base rate 58%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T9 Follow-up to the capex-cycle analogy]]
