---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0004"
status: "FALSIFIED"
confidence: "LOW"
tags:
  - type/strategy
  - domain/methods
---

# H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards

> [!info] Status **FALSIFIED**, evidence support **LOW**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** Managers are rewarded for size; acquisitions are often paid at full prices, so returns on the bigger asset base fall.
- **Economic mechanism:** Acquisition premiums add assets (goodwill) faster than profits, lowering return on assets for years.
- **Financial concepts:** [[A strategy's own backtest is the first evidence against it]]
- **Supporting evidence:** registered test T5 (e2962f1e9485f297): FALSIFIED; n acquirers: 542; n rest: 3848; acquirers median excess roa change: 0.001; rest median excess roa change: 0.0; acquirers share below sector: 0.4649
- **Alternative explanations:** acquirers buy growth that offsets the asset increase
- **Works when:** large, expensive, diversifying deals
- **Fails when:** bolt-on deals in the same business; acquirers with a record of integration
- **Confounders:** goodwill accounting (assets jump at once, profits phase in); sector consolidation waves
- **Data requirements:** 10-K acquisitions, net income, total assets (SEC XBRL)
- **Testable prediction:** acquirers' return on assets falls by more than their sector's over two years
- **Falsification criteria:** acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5)
- **Strategy family:** capital-allocation screen
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: acquisitions above 50% of operating cash flow in a fiscal year. Universe: S&P 500 non-financial companies. Horizon: two fiscal years.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:25+00:00 |  | DISCOVERED | generated from mechanism 'acquisition_return_drag' after registered test T5 (FALSIFIED) |
| 2026-12-07T18:20:25+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0015 Is there evidence for the mechanism 'Companies that spend most of]] started |
| 2026-12-07T18:20:25+00:00 | RESEARCHING | FALSIFIED | the premise failed its registered test: record the falsification and keep the idea from being re-proposed |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:25+00:00 | None | LOW | new evidence | registered test T5: FALSIFIED |

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | cannot argue for | registered test T5 verdict FALSIFIED; acquirers median excess roa change = +0.001; rest median excess roa change = +0.000; acquirers share below sector = +0.465 |
| bear | against | the registered falsification rule was met: acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5); acquirers share below sector only 46%: close to a coin flip; alternative explanation: acquirers buy growth that offsets the asset increase |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Acquisition premiums add assets (goodwill) faster than profits, lowering return on assets for years. |
| accounting | accounting noise small | 699 of 21483 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 1211 of 21483 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: Industrials 21%, Information Technology 20%, Health Care 15%; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 0 high-severity objections still open after one round | Is there a simpler explanation?: simpler explanation: acquirers buy growth that offsets the asset increase; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | the premise failed its registered test: record the falsification and keep the idea from being re-proposed | status: FALSIFIED |

Director's decision: the premise failed its registered test: record the falsification and keep the idea from being re-proposed

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Acquisition premiums add assets (goodwill) faster than profits, lowering return on assets for years. | tested only on fundamentals (registered test T5: FALSIFIED); the market reaction is untested | ANSWERED | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: prices and expectations around each signal (held by BOT 3, not used here) | a data request goes to the owner of the data; nothing is estimated | ANSWERED | LOW |
| Is there a simpler explanation? | simpler explanation: acquirers buy growth that offsets the asset increase | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | MEDIUM |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | MEDIUM |
| Could this be a data artifact? | sample 542; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | ANSWERED | LOW |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5) | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0015 Is there evidence for the mechanism 'Companies that spend most of]]: the premise failed its registered test: record the falsification and keep the idea from being re-proposed

## Connections

- **acquisition spending → return on assets** (REJECTED): heavy acquirers earn lower returns later (T5). T5 FALSIFIED: acquirers' median sector-relative change +0.10% vs +0.00% (542 acquirer-years)

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T5 Capital allocation]]
