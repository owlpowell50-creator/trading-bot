---
categories:
  - "[[Research]]"
type: hypothesis
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "H71-0002"
status: "EVIDENCE INCOMPLETE"
confidence: "LOW"
tags:
  - type/strategy
  - domain/methods
---

# H71-0002 Short-term and maturing debt decides who pays for a rate rise first

> [!info] Status **EVIDENCE INCOMPLETE**, evidence support **LOW**. A research hypothesis, not a strategy: FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.

## The thirteen fields

- **Original intuition:** Two companies with the same debt load feel a rate rise differently: the one whose debt reprices soon pays first.
- **Economic mechanism:** Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock.
- **Financial concepts:** [[Interest-rate changes reach every sector through a different channel]]; [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- **Supporting evidence:** registered test T2 (c8b34ac11bd792da): NOT SUPPORTED; n: 300; spearman: 0.0424; bottom tercile median growth: 0.1636; top tercile median growth: 0.3134; bottom tercile max share: 0.015; top tercile min share: 0.0942
- **Alternative explanations:** interest growth driven by new borrowing, not repricing
- **Works when:** a fast rate rise from a low base
- **Fails when:** companies that hedge with swaps; companies that refinance early; floating debt that sits in long-term debt
- **Confounders:** swap hedging is not in XBRL; debt growth from acquisitions; floating-rate debt classified as long-term
- **Data requirements:** 10-K interest expense, current debt, short-term borrowings (SEC XBRL); floating-rate share (NOT in XBRL; 10-K debt footnotes)
- **Testable prediction:** Spearman rank correlation of at least 0.10 between the short-term share and interest-expense growth over the following two fiscal years
- **Falsification criteria:** rank correlation at or below 0 in the fiscal 2021-2023 rise (registered test T2)
- **Strategy family:** fundamental risk screen (rate sensitivity)
- **Originality assessment:** NO CLOSE MATCH IN THE VAULT OR LEDGER; no published source was checked by the system (it has no literature search), so academic novelty is unknown

Signal: short-term debt share (current portion plus short-term borrowings over total debt) at the start of a rate-rise year. Universe: S&P 500 non-financial companies with interest expense of at least $10m. Horizon: the two fiscal years after a 2-point rise in short rates.

## Lifecycle

| When (UTC) | From | To | Why |
|---|---|---|---|
| 2026-12-07T18:20:25+00:00 |  | DISCOVERED | generated from mechanism 'financing_structure_rates' after registered test T2 (NOT SUPPORTED) |
| 2026-12-07T18:20:25+00:00 | DISCOVERED | RESEARCHING | investigation [[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]] started |
| 2026-12-07T18:20:25+00:00 | RESEARCHING | EVIDENCE INCOMPLETE | not ready: the evidence the mechanism needs is not in an allowed source; file a data request |

## Confidence history

| When (UTC) | From | To | Kind of change | Why |
|---|---|---|---|---|
| 2026-12-07T18:20:25+00:00 | None | LOW | new evidence | registered test T2: NOT SUPPORTED |

## Debate

> [!warning] scripted role-based analysis (deterministic code, one author, no independent model calls). Each role argues from its own evidence requirement; disagreements are kept, not averaged.

| Role | Position | Claims |
|---|---|---|
| bull | weakly for | registered test T2 verdict NOT SUPPORTED; spearman = +0.042; bottom tercile median growth = +0.164; top tercile median growth = +0.313 |
| bear | against | spearman +0.04: weak; bottom tercile max share only 1%: close to a coin flip; top tercile min share only 9%: close to a coin flip; alternative explanation: interest growth driven by new borrowing, not repricing |
| economist | mechanism plausible; regime-dependent | the 10-year minus 3-month spread ranged -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the data: the test window spans one zero-rate era and one rate shock; PROJECT TITAN found 5 sector-factor sensitivities stable in both windows (of 50 tried): Energy ~ oil; Consumer Staples ~ 10-year yield; Materials ~ gold; Materials ~ US dollar; Materials ~ credit (high yield minus Treasuries); mechanism: Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock. |
| accounting | accounting noise small | 46 of 3017 values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend); 92 of 3017 values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak); 4 fiscal years of former SPAC shells were removed under BOT 1's FD-691 |
| market_structure | tradable in principle; timing must follow filing dates | the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then; universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open; capacity is not a constraint at research scale; crowding is unknown (no positioning data) |
| risk | risks named | sample concentration: Industrials 21%, Information Technology 20%, Health Care 16%; regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part; a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data) |
| skeptic | 1 high-severity objections still open after one round | What relevant information is missing?: missing: floating-rate share (NOT in XBRL; 10-K debt footnotes); Is there a simpler explanation?: simpler explanation: interest growth driven by new borrowing, not repricing; Am I confusing correlation with causation?: an observational association across companies, no experiment |
| director | not ready: the evidence the mechanism needs is not in an allowed source; file a data request | status: EVIDENCE INCOMPLETE |

Director's decision: not ready: the evidence the mechanism needs is not in an allowed source; file a data request

## Red team (one round)

| Question | Objection | Response | Status | Severity |
|---|---|---|---|---|
| What assumption is most important? | the mechanism assumes: Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock. | tested only on fundamentals (registered test T2: NOT SUPPORTED); the market reaction is untested | ANSWERED | MEDIUM |
| Which source is weakest? | XBRL concept choice: a company can file the same item under different concepts across years | first-filed values with concept priority lists; the accounting role counts concept switches in the sample | ANSWERED | LOW |
| What relevant information is missing? | missing: floating-rate share (NOT in XBRL; 10-K debt footnotes) | a data request goes to the owner of the data; nothing is estimated | OPEN | HIGH |
| Is there a simpler explanation? | simpler explanation: interest growth driven by new borrowing, not repricing | sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design | OPEN | MEDIUM |
| Am I confusing correlation with causation? | an observational association across companies, no experiment | stated as an association; a causal claim needs a design BOT 3 has not run | OPEN | MEDIUM |
| Is the finding already priced in? | a fundamental pattern can be fully reflected in prices already | only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim | DEFERRED TO FORMAL TEST | MEDIUM |
| Could this be a data artifact? | sample 300; zero tags, concept switches and restatements could create the pattern | zero tags skipped, FD-691 shell years removed, first-filed values used | ANSWERED | LOW |
| Could this be survivorship bias? | the universe is today's S&P 500: failed and shrunk companies are missing | stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff | DEFERRED TO FORMAL TEST | HIGH |
| Could this be hindsight bias? | thresholds could have been chosen after seeing the data | the sample, measure and support/falsify rule were registered and committed before the run | ANSWERED | LOW |
| What observation would disprove the idea? | disproof: rank correlation at or below 0 in the fiscal 2021-2023 rise (registered test T2) | the criterion is numeric and written before the test | ANSWERED | LOW |

## Investigations

- [[INV71-0013 Is there evidence for the mechanism 'Short-term and maturing debt]]: not ready: the evidence the mechanism needs is not in an allowed source; file a data request

## Connections

- **interest rates → debt financing cost** (REJECTED): short-term and maturing debt reprices first (T2). registered test T2: NOT SUPPORTED; Spearman +0.042 over 300 companies (fiscal 2021-2023); utilities only: Spearman +0.053, n 28, median interest growth +42%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[Test T2 Financing structure]]
