# PKG-FB72-C1

Independent-review evidence package for Financial Brain 72.0 (cycle 1 and its postmortem).

## What to check

- the registry chain is intact and each stage's input hash appears in a record dated before the stage's output
- no bar after 2024-06-28 was used (lab.HARD; Data masks it) and FB64 cohort B/C outcomes are not evidence
- recompute H72-14's t-statistic from data/fb72/eval/results.json series (verify_package does)
- the trial reconciliation in data/fb72/postmortem.json (17 counted, 16 Sharpe ratios) and its effect on the verdict
- every development decision follows the gate in specs.PROTOCOL (decide.dev_gate)
- the 8% kill-switch escalations: drawdowns of 27-37%

## Reproduce

```bash
git fetch origin claude-3/fb72 && git checkout claude-3/fb72
python -m tools.fb72 verify
python -m unittest tests.test_fb72
python -c "from tools.fb72 import library as L; print(L.verify_package('PKG-FB72-C1'))"
full lab stages run in GitHub (Actions -> FB72 strategy evolution lab); a re-run needs an amendment record
```

Files and their SHA-256 hashes are in manifest.json. Research only: nothing here trades.
