---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-16
status: merged
pr: 73
evidence_passed: false
---
# T-16 IV surface + volatility premium: report

Ticket 16 of 19 in [[00 - Backlog]]. Started 2026-12-14 02:22 UTC, finished 2026-12-14 02:44 UTC. Pull request 73 (merged).

## What was built
Part A: an implied volatility surface for SPY and QQQ (tools/volsurface): Black-Scholes implied vol with bad-quote filters, forwards from put-call parity, out-of-the-money contracts only, a moneyness-by-tenor grid with skew and term structure, vault charts and a rotating page (`Vol Surface/IV Surface.html`). The data client is GET-only on the free indicative feed with the existing read-only keys. A Vol surface workflow runs weekdays 21:30 UTC. First run (11 Dec quotes): SPY 30-day ATM vol 20.3%, QQQ 28.9%. Part B: a volatility-premium findings report, with no options strategy built.

## Test results
tests/test_volsurface.py: 25 tests pass, 2 skipped until a binomial pricer lands; also pass on bare Python 3.11. check_done volsurface passes; the only other failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Inverted only out-of-the-money contracts, because SPY and QQQ options are American.
- Committed derived numbers only, never the feed's bid, ask or trade data.
- Ran the crash tests (2008, 2020, 2022) on modelled option prices before the one registered evaluation.
- Did not buy paid history (ORATS, $599 one time or $99 a month); only proposed it.
- Scheduled the surface builder weekdays at 21:30 UTC.

## Did any strategy pass the evidence pipeline?
**No.** The VIX sat about 4 points above realised volatility on average in every period (positive on 86% of days in 1990-2020). The one registered test (family volpremium, 3 variants) was insufficient evidence: Sharpe over cash 0.32 vs SPY 0.53, PBO 0.84. A cash-secured put on the whole account would have fallen 28% in 2008; put spreads sized to the 1% risk limit added only 0.31% a year.

## Still open
- Turning options on for a bot is an account and risk-layer change that waits for the owner.
- The long-term account's options level could not be read because APCA_API_KEY_ID is blank.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 73 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
