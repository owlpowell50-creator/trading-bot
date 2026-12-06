---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "GitHub runs of Reality checks on 6 Dec 2026 (commands treasury-raw and consensus-diagnose); bot/reality/treasury.py LIVE_NAMES; bot/reality/consensus.py"
tags:
  - evergreen
---

# A data feed's live payload can differ from its documentation

## Idea

Two sources connected on 6 Dec 2026 did not deliver what their documentation describes. TreasuryDirect's securities service lists `auctionDate` and `closingTimeCompetitive` among its fields, but its JSON carries `competitiveAuctionCloseDate` and `competitiveAuctionCloseTime` (and `indirectBiddersCompetitiveParAwarded` instead of `indirectBidderAccepted`); its dated `search` query answered HTTP 500. A parser written from the documentation silently produced auctions without dates. Alpaca documents its news API as Benzinga's, but every item this account received names Fiscal.ai as the publisher, and the archive for NVIDIA, Costco and Visa starts in April-May 2026; a parser for Benzinga's fixed-form earnings headlines matched none of 24 releases.

The fix in both cases was to print the live payload's structure first (field names; for licensed text, a masked shape that keeps only finance words and numbers as `#`), then map it.

## Why it matters

A parser that finds nothing does not fail: it returns an empty answer that looks like "no data". Checking the live payload before trusting a feed is cheaper than discovering later that a capability reported as working never saw a real record.

## Related

- [[A save step must fail loudly]]
- [[A news ticker tag is trusted only when the headline names the company]]
- [[Licensed market data stays inside the run and only derived figures are committed]]
- [[00 - PROJECT REALITY Command Center]]
