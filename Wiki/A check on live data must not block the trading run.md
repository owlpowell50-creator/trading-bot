---
categories:
  - "[[Evergreen]]"
created: 2026-12-10
source: "GitHub Actions run 48643079158 (Trading bot daily run, 10 Dec 2026); runs 48871347978 and 48872926177 (11 Dec 2026); tests/test_fb66.py lines 23-26; .github/workflows/daily.yml (Self-tests step); local python run.py test, 10 Dec 2026"
tags:
  - evergreen
---

# A check on live data must not block the trading run

## Idea

The long-term bot's daily job runs the full self-test suite before it trades. If any test fails, the job stops. Most tests check code against fixed fixtures, so a failure there means the code is broken. A few tests instead check the bots' **real, changing outputs**, and those can fail on a day when nothing is wrong with the code.

On 10 Dec 2026 the 20:42 UTC daily run stopped at its self-tests on one such test: `test_fb66.Contracts.test_every_contract_passes_on_the_real_outputs`.
- **The cause:** a contract that cross-checks ticker identities. The market-intelligence agent had filed a 9 Dec news event for ticker CDLR under CIK 2063345. The repo's ticker file (`tools/ciks.tsv`, dated 30 Nov 2026) maps CDLR to CIK 1978867.
- **The result:** one disagreement over one small-cap ticker in a research agent's news file meant the long-term paper account did not run. The account holds only a T-bill fund and never trades CDLR.
- **The same pattern locally:** run on the evening of 10 Dec, `test_risk42 … test_candidates_are_valid_and_reviewed` also failed because its VIX input was from 2 Dec ("Volatility input is recent"). That test went stale with the calendar, not because the code changed.

**It does not heal by itself.** On 11 Dec 2026 both daily runs (20:41 and 20:50 UTC) stopped at the same test. The news agent had filed CDLR under CIK 2063345 again, now for both 9 Dec and 11 Dec, so the contract found two disagreements instead of one. A live-data failure that nobody fixes repeats every day, and each repeat is another missed trading day. 11 Dec was the long-term bot's fourth missed day of the go-live quarter.

The fix is to keep the two kinds of test apart.
- **Code tests** (fixed fixtures) gate the trading run.
- **Data-quality checks** on live outputs run in *Checks* or their own job. They turn red and open an issue, but they do not stop an unrelated bot from trading.

**Changed on 21 Dec 2026** (owner's request; `tools/fb66/contracts.py` `set_aside`). When a company moves to a new SEC number, that one stock is set aside with a warning in *Checks* and in the watch's log, and the daily run carries on. A fund the bots trade, or more than 5 tickers at once, still fails the check. Before this, Sysco's move (17 Dec) would have stopped the 22 Dec run.

## Why it matters

A missed day costs the go-live gate more than a bad data row costs the research. The gate allows at most 2 missed days in the paper quarter. By 11 Dec 2026 the long-term bot had missed four (2, 9, 10 and 11 Dec), two of them to this one ticker row.

A gate that fails for reasons outside the bot's own code also trains people to ignore red runs. That is the opposite of failing loudly.

When a scheduled job turns red, first ask whether the failing test reads fixed fixtures or today's files.

## Related

- [[Self-tests must run on the same Python as the bots]]
- [[A ticker is an identity only on a date]]
- [[A save step must fail loudly]]
- [[Scheduled cloud jobs can start an hour late]]
- [[A missing API key must turn a scheduled job red]]
