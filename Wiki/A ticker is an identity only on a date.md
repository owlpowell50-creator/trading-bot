---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "state/reality/corporate_actions_validation.json (Alpaca corporate actions 2020-2026), state/reality/issuers_validation.json (SEC EDGAR submissions), state/reality/secmaster_validation.json (5 Dec 2026)"
tags:
  - evergreen
---

# A ticker is an identity only on a date

## Idea

A ticker symbol belongs to a security for a span of dates, not forever. Alpaca's corporate-action records show that "META" was the Roundhill Ball Metaverse ETF until 31 Jan 2022 (it became METV), nobody's from then until 9 Jun 2022, and Facebook's Class A shares from 9 Jun 2022, when FB was renamed META. The company itself had changed its name to Meta Platforms in October 2021, eight months before its ticker changed: a company rename and a ticker change are different events. One company can also have several securities: Alphabet's Class A (GOOGL) and Class C (GOOG) shares split 20-for-1 together on 18 Jul 2022 but are two lines with two CUSIPs. And a delisted name does not vanish from history: Twitter traded until the 54.20 cash merger of 28 Oct 2022 and must still be in any universe dated before it.

The security master in `bot/reality/secmaster.py` stores each listing with its dates, resolves a ticker on a date, and passed all 16 checks against those source records.

## Why it matters

A backtest that looks up "META" in 2021 with today's mapping gets Meta Platforms' prices for a decision that was really about a small ETF, or drops Twitter because it is not listed today. Both errors are silent and both make history look better than it was (survivorship). Resolve every ticker with the date it was used.

## Related

- [[A news ticker tag is trusted only when the headline names the company]]
- [[A backtest must use the numbers as first filed]]
- [[00 - PROJECT REALITY Command Center]]
