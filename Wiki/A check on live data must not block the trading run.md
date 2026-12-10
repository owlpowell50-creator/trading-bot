---
categories:
  - "[[Evergreen]]"
created: 2026-12-10
source: "GitHub Actions run 48643079158 (Trading bot daily run, 10 Dec 2026); tests/test_fb66.py lines 23-26; .github/workflows/daily.yml (Self-tests step); local python run.py test, 10 Dec 2026"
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

The fix is to keep the two kinds of test apart.
- **Code tests** (fixed fixtures) gate the trading run.
- **Data-quality checks** on live outputs run in *Checks* or their own job. They turn red and open an issue, but they do not stop an unrelated bot from trading.

## Why it matters

A missed day costs the go-live gate more than a bad data row costs the research. The gate allows at most 2 missed days in the paper quarter. 10 Dec was the long-term bot's third (2 Dec, 9 Dec, 10 Dec).

A gate that fails for reasons outside the bot's own code also trains people to ignore red runs. That is the opposite of failing loudly.

When a scheduled job turns red, first ask whether the failing test reads fixed fixtures or today's files.

## Related

- [[Self-tests must run on the same Python as the bots]]
- [[A ticker is an identity only on a date]]
- [[A save step must fail loudly]]
- [[Scheduled cloud jobs can start an hour late]]
- [[A missing API key must turn a scheduled job red]]
