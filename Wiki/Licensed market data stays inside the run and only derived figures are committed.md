---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/titan/data.py (commits 2edd43e and 2e8e149, 5 Dec 2026); tools/macro.py (6 Dec 2026); FRED series notes for BAA10Y and BAMLH0A0HYM2; FRED FAQ on copyrighted series: https://fred.stlouisfed.org/help/fred-faq/frequently_asked_questions/cite; Company/_coordination finding F-021"
tags:
  - evergreen
---

# Licensed market data stays inside the run and only derived figures are committed

## Idea

The repo is public, so anything committed is redistributed. Market data from Alpaca, and FRED series that FRED marks as copyrighted (Moody's corporate bond yields, the ICE BofA high-yield spread), come with terms that forbid sharing them. FRED's own FAQ says copyrighted series need the owner's permission for anything beyond personal, non-commercial use. Use the raw series inside the GitHub run, in memory or in a file the save step never commits. Commit only what is derived from it: returns, volatility, beta, drawdown, warning lights and labels such as "calm" or "stressed". Not even one value of a licensed series goes into a committed file or note. Public-domain FRED series (Treasury yields, NFCI, unemployment) are fine to store.

On 5 Dec 2026 the first Titan data run broke this twice. It saved each S&P 500 stock's 4 Dec 2026 close, and it saved 492 monthly values of Moody's Baa and Aaa spreads since 1986. Both were fixed the same day: closes now stay in memory for the valuation step, and the Moody's series goes to `data/titan_credit_history.json`, which is never committed. The regime analyst uses the full series inside the run and the committed monthly labels elsewhere. On 6 Dec 2026 `state/macro.json` followed: it now keeps the high-yield light and weekly bands ("below 5", "5 to 6", "above 6", and whether the spread rose more than 1 point in 13 weeks), and the vault's home page fetches the values itself on the owner's computer. What was already pushed stays in git history: on 6 Dec 2026 the owner decided not to rewrite it, because scrubbing it would have changed 232 of the repo's 245 commits across all three sessions, and GitHub keeps old commits reachable until its support team purges them.

## Why it matters

A licence breach does not show up in any test of the numbers: the figures are right, only their place is wrong. So check where a new data file goes before it goes there, and read the source's licence notice when adding a series. Tests in `tests/test_titan.py` now fail if the closes, the Moody's series or the high-yield values are saved again, or if the regime output carries a licensed value. Still open (finding F-021): the FB63 snapshot holds daily Moody's Baa and VIX values, and older learning-journal records hold high-yield values; both are hash-chained or frozen, so they can only be handled by their owners.

## Related

- [[A save step must fail loudly]]
- [[Recession lights are context, not trading rules]]
- [[A loss has no price-earnings ratio, so it cannot rank as expensive]]
- [[00 - PROJECT TITAN Command Center]]
