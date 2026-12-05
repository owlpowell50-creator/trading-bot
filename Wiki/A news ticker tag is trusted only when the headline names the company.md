---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "bot/news/classify.py (verify_symbols, primary_entity); state/news/events.json; GitHub runs 47531986508 and 47533317633 (5 Dec 2026); claude-3's FB46 identity audit (coordination message M-0034)"
tags:
  - evergreen
---

# A news ticker tag is trusted only when the headline names the company

## Idea

A news wire tags each story with ticker symbols, and a symbol that exists in the SEC's ticker file can still belong to a different company. Foreign listings share symbols with US companies: Avenir Telecom (Paris: AVT) is not Avnet, Netcall (London: NET) is not Cloudflare, Generali (Milan: G) is not Genpact, Deutsche Telekom (Frankfurt: DTE) is not DTE Energy, and Clean Seed Capital (TSX Venture: CSX) is not CSX Corp. In the market intelligence agent's first runs on 5 Dec 2026, 44 of 311 single-company tags (14%) named a company the headline did not mention. claude-3's independent audit found 40 of 350 events the same day.

The fix is to trust a tag only when the headline names that company: a distinctive word of its legal name, the whole name without suffixes ("TC Energy", "S&P Global"), a brand alias ("Google" for Alphabet), or the ticker itself. A second check asks whether the company is the headline's subject. "FDA approves Alvotech's biosimilars to Amgen's Prolia" names Amgen but is not good news for Amgen.

## Why it matters

A wrong identity makes every number after it wrong. The agent measured "reactions" from the wrong stock's prices, wrote company notes for companies that were not in the news, and rated a Canadian ownership filing HIGH on a US railroad's ticker. Checking the identity against the text costs nothing and removes a whole class of errors. The same rule holds for any feed: match the record to its source before using it.

## Related

- [[A trade ledger must be checked against the broker's fills]]
- [[A backtest must use the numbers as first filed]]
- [[00 - Daily Market Intelligence]]
