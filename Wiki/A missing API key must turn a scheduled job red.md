---
categories:
  - "[[Evergreen]]"
created: 2026-12-09
source: "GitHub Actions runs of 9 Dec 2026 (Day trader morning 48325568159, Opportunity scan 48324185064, Trading bot daily run 48399843345) and 14 Dec 2026 (Trading bot daily run 49388028276, Quant Firm theme baskets 49388433117, Reality checks 49393160672); bot/daytrade_live.py run(); Research Desk/Desk Note 2026-12-09.md; Research Desk/Desk Note 2026-12-14.md"
updated: 2026-12-14
tags:
  - evergreen
---

# A missing API key must turn a scheduled job red

## Idea

On 9 Dec 2026 the GitHub secrets holding the Alpaca key IDs were blank for part of the day. Logs show `APCA_DT_KEY_ID:` and `APCA_API_KEY_ID:` with no value. Four jobs reacted in three different ways:

- **The long-term bot's daily run** (20:37 and 20:48 UTC) crashed with `RuntimeError: Alpaca keys not found`. It opened Issues #46 and #47 and turned red. This is correct, but the bot still missed the day.
- **The Opportunity scan** (14:28, 15:20 and 15:44 UTC) printed "MARKET DATA UNAVAILABLE" and exited with code 3, so the run turned red. This is also correct.
- **The day trader's morning job** (12:48 to 15:25 UTC) printed "Day trading is not connected yet", and `run()` returned False. `run.py` still exited 0, so all five runs showed green. The morning session was never watched, and no shadow ORB or skill-pack decision was journaled. The close job at 20:39 UTC, by then with keys, saved a normal-looking "0 trades" review.

The message was written for the first setup, before keys existed. Once the bot is in service, the same message hides a missing secret as a quiet day.

**A key that is present but rejected fails the same way, and it fails in every job that shares it.** On 14 Dec 2026 the long-term key was set (masked `***` in the log), but Alpaca's paper host answered HTTP 401 "unauthorized":

- **The daily run** (20:42 UTC) passed all 1,685 self-tests, then crashed on `GET /v2/positions`. It turned red and opened Issue #89. Its backup slot at 20:57 UTC skipped green because it was outside the 13:00-15:50 New York window.
- **Quant Firm theme baskets** (20:44 UTC) stopped at its paper guard: "paper host refused the key: HTTP 401".
- **Reality checks** (21:08 UTC) crashed on `GET /v2/account` with HTTP 401.
- **The day trader** uses its own key and ran normally.

All three red jobs had one cause. Read every red run of the day before filing three separate faults.

## Why it matters

A green run with nothing done looks exactly like a quiet day with no setup. Neither the Heartbeat nor the go-live gate's "ran every trading day" count can tell them apart. Once a bot is in service, a missing key is a failure. It should exit non-zero and name the missing secret.

The fix belongs to the owner: `bot/` and the workflows are off limits to the desk. The desk also cannot see when a secret was changed, only that its value was empty in the log.

## Related

- [[A save step must fail loudly]]
- [[Scheduled cloud jobs can start an hour late]]
- [[A kill switch belongs in code, not in a prompt]]
