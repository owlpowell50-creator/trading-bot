---
categories:
  - "[[Evergreen]]"
created: 2026-12-03
source: "GitHub Actions runs 47182369281 and 47195162319 (3 Dec 2026), bot/daytrade_live.py flatten(), Alpaca error 40310000"
tags:
  - evergreen
---

# A close is refused while bracket legs still hold the shares

## Idea

A day trade entered as a bracket order has two exit orders waiting at the broker, a take-profit and a stop. Until both are cancelled, Alpaca counts the position's shares as "held for orders", and any order to close the position is refused (`HTTP 403`, code `40310000`, "insufficient qty available"). On 3 Dec 2026 the morning's QQQ trade (106 shares) was still open at 15:55 New York. The close job cancelled every order and tried to close eight times in about half a minute, but the legs were not gone yet, so every attempt was refused. The job reported "NOT FLAT" and failed. A second close trigger that had been waiting in the queue started at 15:56, found the legs cleared and closed the position in parts (106 → 101 → 78 → 10 → 1 → 0). Cancelling everything again on every retry, as the old loop did, also cancelled that half-filled close and restarted it.

The fix (`flatten()` in `bot/daytrade_live.py`):
- Cancel everything once.
- For each position still held, cancel its remaining legs one by one, and leave a market order alone, because that is the close filling.
- Keep checking with longer waits for about 2.5 minutes, so the last close is still sent before 16:00.
- If the account is still not flat, tell the owner through a GitHub Issue, and leave a later close trigger to retry.

## Why it matters

A day trader that assumes it is flat can carry a leveraged position overnight. SPY was carried overnight this way on 24 Nov 2026. The close has to be checked against the broker's own positions, it has to be patient with the broker's cancellations, and it must never undo its own close order.

## Related

- [[Scheduled cloud jobs can start an hour late]]
- [[A save step must fail loudly]]
- [[A kill switch belongs in code, not in a prompt]]
- [[12 - Live Day Trading]]
