---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0003"
status: "CHALLENGED"
confidence: "MODERATE"
tags:
  - type/strategy
  - domain/methods
---

# H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year

> [!info] Status **CHALLENGED**, evidence support **MODERATE**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** One industry's investment budget is another's sales; watching the buyers' capex should tell you about the suppliers' demand.
- **Economic mechanism:** Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay.
- **Financial concepts:** [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]; [[Order backlog and working capital show an industrial cycle before revenue does]]
- **Supporting evidence:** registered test T4 (409acb5b45a754e9): SUPPORTED; years: 13; same year corr: 0.7805; lag1 corr: 0.2697
- **Alternative explanations:** both follow the general economic cycle
- **Works when:** concentrated buyer spending cycles (data-centre build-outs)
- **Fails when:** when suppliers' revenue mix is mostly other end markets (autos, phones, industrial)
- **Confounders:** the memory price cycle; the 2021-2022 shortage and inventory build; a common driver (the economy)
- **Data requirements:** 10-K capex of spenders and revenue of suppliers (SEC XBRL); dated capex guidance (8-K exhibits; not in an allowed structured source)
- **Testable prediction:** supplier revenue growth correlates above 0.5 with spender capex growth in the same year (fundamentals); a strategy needs the capex PLAN, published before the year, to lead supplier revenue
- **Falsification criteria:** same-year and next-year correlations both at or below 0.2 (registered test T4); for a strategy, capex guidance that does not lead supplier revenue
- **Strategy family:** supply-chain lead-lag (fundamental momentum)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: year-on-year growth in the five largest cloud spenders' capex, and their stated capex plans (8-K, earnings calls). Universe: S&P 500 semiconductor companies. Horizon: same fiscal year; next fiscal year.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:25+00:00 |  | DISCOVERED | generated from mechanism 'capex_supplier_demand' after registered test T4 (SUPPORTED) |
| 2026-12-07T18:20:25+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]] started |
| 2026-12-07T18:20:25+00:00 | RESEARCHING | CHALLENGED | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:25+00:00 | None | MODERATE | new evidence | registered test T4: SUPPORTED |
| 2026-12-07T18:26:11+00:00 | MODERATE | MODERATE | corrected historical fact | T4 corrected (the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skippe): verdict unchanged (SUPPORTED) |
| 2026-12-07T23:20:30+00:00 | MODERATE | MODERATE | new evidence | survived 2 of 2 registered challenges |

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | for | registered test T4 verdict SUPPORTED; same year corr = +0.781; lag1 corr = +0.270 |
| bear | against | lag1 corr +0.27: weak; small sample (13); alternative explanation: both follow the general economic cycle |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay. |
| accounting | accounting noise small | 46 of 1272 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 38 of 1272 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: Information Technology 89%, Consumer Discretionary 6%, Communication Services 5%; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 2 high-severity objections still open after one round | What assumption is most important?: the mechanism assumes: Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay.; What relevant information is missing?: missing: dated capex guidance (8-K exhibits; not in an allowed structured source); Is there a simpler explanation?: simpler explanation: both follow the general economic cycle; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test | status: CHALLENGED |

Director's decision: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay. | tested only on fundamentals (registered test T4: SUPPORTED); the market reaction is untested | OPEN | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: dated capex guidance (8-K exhibits; not in an allowed structured source) | a data request goes to the owner of the data; nothing is estimated | OPEN | HIGH |
| Is there a simpler explanation? | simpler explanation: both follow the general economic cycle | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | MEDIUM |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | HIGH |
| Could this be a data artifact? | sample 13; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | OPEN | HIGH |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: same-year and next-year correlations both at or below 0.2 (registered test T4); for a strategy, capex guidance that does not lead supplier revenue | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]]: corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2
- [[INV71-0036 Challenge cycle does 'the cloud spenders' capex growth moves with]]: H71-0003's fundamental premise survived 2 of 2 challenges; evidence support now MODERATE. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X6 Confounder: does the link survive the busi

## Connections

- **cloud spenders' capital spending → semiconductors** (MEASURED): one industry's capex is another's revenue (T4). registered test T4 (SUPPORTED): same-year correlation 0.88, one-year lag 0.13, 13 years

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T4 Industry capital expenditure]]
