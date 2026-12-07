# PKG-FB72-C2

Independent-review evidence package for Financial Brain 72.0 (the cycle 2 strategy-agent pilot).

## What to check

- PROTOCOL-2 (eco_hash) was recorded before data/fb72/eco/results.json was produced
- no bar after 2021-01-08 entered the pilot (eco.restrict)
- random agents went through the same adaptation and elimination as economic agents
- survival and support follow eco.ELIM and eco.SUPPORT exactly; nothing was advanced
- BOT 2's H71-0005 formal test follows its handoff's controls

## Reproduce

```bash
git fetch origin claude-3/fb72 && git checkout claude-3/fb72
python -m tools.fb72 verify
python -m unittest tests.test_fb72
python -c "from tools.fb72 import library as L; print(L.verify_package('PKG-FB72-C2'))"
full lab stages run in GitHub (Actions -> FB72 strategy evolution lab); a re-run needs an amendment record
```

Files and their SHA-256 hashes are in manifest.json. Research only: nothing here trades.
