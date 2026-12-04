---
categories:
  - "[[Evergreen]]"
created: 2026-12-03
source: "bot/brain.py account_weights() (ETF map and the line w['CASH'] = max(0.0, 1 - sum(w.values()))), state/alpaca_snapshot.json and state/brain.json of 2026-12-03, research desk 2026-12-03"
tags:
  - evergreen
---

# A leftover cash weight must add to the cash fund, not replace it

## Idea

Code that turns broker positions into weights often finishes with "cash = 1 − everything else". That is a bug when a real fund is also mapped to the cash bucket. On 3 Dec 2026, `bot/brain.py` mapped SGOV (the T-bill fund) to CASH and gave it its real weight, 42.3%. The next line then overwrote CASH with 1 minus the sum of all weights, SGOV included, which left 0.9%. The Bot Brain's "held" column therefore showed 58% of the account and the T-bill fund vanished. Its month-end preview said cash would rise from 0.9% to 33%; in fact it would fall from 42% to 33%. A related gap: the ETF map knows GLD and IAU but not GLDM, the gold fund the long-term bot actually trades, so a GLDM holding would be dropped entirely.

**Fixed on 4 Dec 2026:** `account_weights()` now adds the residual to the cash bucket and maps GLDM to gold, with a test that a snapshot holding SGOV and GLDM gives weights that sum to 1 (`tests/test_bot.py`, class `BrainWeights`). The Brain's preview now reads "cash 43% → 33%".

**How to spot it:** add the "held" weights. If they do not sum to about 100%, something was overwritten or left unmapped. The fix is to add the residual (`w["CASH"] = w.get("CASH", 0) + max(0, 1 - sum(w.values()))`) and to map every symbol in the instrument list, with a test that the weights sum to 1.

## Why it matters

The Brain's preview and its risk figures are what the owner reads to judge the next rebalance. A missing 42% makes a planned sale look like a large purchase, and a missing fund hides its risk. Mapping errors like this fail silently because nothing crashes.

## Related

- [[16 - Bot Brain]]
- [[A save step must fail loudly]]
- [[10 - Live Paper Account]]
- [[Momentum across asset classes is the long-term bot's edge]]
