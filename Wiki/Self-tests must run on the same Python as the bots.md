---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "GitHub Actions runs 46930977799 and 46964542772 (Trading bot daily run, 2 Dec 2026); tools/scoreboard.py line 137; Research Desk/Desk Note 2026-12-02.md"
tags:
  - evergreen
---

# Self-tests must run on the same Python as the bots

## Idea

On 2 Dec 2026 the long-term bot's daily run did not trade. Both scheduled attempts (17:02 and 20:32 UTC) stopped at the Self-tests step. The same 65 tests passed on the machines where the code was written. There were two causes:

- **A newer f-string feature.** `tools/scoreboard.py` line 137 (commit 77fc289) put double quotes inside a double-quoted f-string. Python 3.12 and later accept that. GitHub's workflows run Python 3.11, where it is a `SyntaxError`.
- **A missing package.** `tests/test_evolution.py` (added the same afternoon) imports numpy. The daily run never installs numpy.

The same SyntaxError also made the scoreboard step in the day trader's close job fail. That step has `continue-on-error`, so the job still showed green and [[19 - Scoreboard]] was simply not updated.

**How to spot it:** compile every file with the workflows' Python before pushing:

```
python3.11 -m py_compile <file>
```

Then run the tests in an environment that has only the packages the workflow installs. A test that needs an optional package should skip itself when that package is missing.

## Why it matters

The self-tests guard the trading step, so a test-environment bug stops the bot from trading. That costs a day on the go-live gate, which allows 2 missed days in the quarter. "Passes on my machine" proves nothing about the runner.

## Related

- [[A save step must fail loudly]]
- [[Scheduled cloud jobs can start an hour late]]
- [[19 - Scoreboard]]
