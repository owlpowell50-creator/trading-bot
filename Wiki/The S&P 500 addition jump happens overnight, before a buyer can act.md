---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "Research Loop/Index Rebalancing.md; state/indexrebal/stock_event_study.json and results/*.json (tools/indexrebal, run of 14 Dec 2026 on Wikipedia's S&P 500 change table, revision 1390040279, and Yahoo daily bars); Greenwood & Sammon (2025), The disappearing index effect, Journal of Finance 80(2)"
tags:
  - evergreen
---

# The S&P 500 addition jump happens overnight, before a buyer can act

## Idea

S&P announces an addition after the close, so the first price anyone can trade at is the next morning's open. In the study of 14 Dec 2026 (231 additions from 2007 to Nov 2025 with a dated S&P release and a matching price series), the stock's abnormal return on that first day was +2.2% (t 7.2), and from the release to the index funds' closing auction it was +1.5%. Almost all of it is the overnight gap: a rule that buys at the first open or close after the release and sells in the funds' closing auction earned nothing over SPY (Sharpe 0.52 vs 0.54, deflated Sharpe 0.18 at 685 repository-wide trials; rejected). After the effective date the added stocks lagged the market model by 4.0% over 20 days and 6.2% over 40 days, but those dates cluster, and the clustering-robust test (Kolari-Pynnonen) gives p of about 0.2, so the reversal is not established; it would also need a short sale. The effect has moved by era: day-0 abnormal return about +3.0% in 2007-2010, +2.1% in 2011-2015, +0.1% in 2016-2020 (median -0.8%) and +3.9% in 2021-2025, while Greenwood and Sammon report it fell from about 7.4% in the 1990s to under 1% in the 2010s.

The same holds for the scheduled flows tested alongside it: the Russell 2000 run-up into the June reconstitution (IWM over SPY +1.6% over the 25 days before, t 3.0, but -0.6% in 2021-2025) and month-end pension rebalancing (SPY -0.22% on the last day of months when stocks beat bonds by more than 2%, t -3.4) are measurable, and neither survived as a rule after costs.

## Why it matters

A predictable flow is not a tradable edge when the price moves before the first possible fill, or when the move is a few basis points a few days a year. Event studies on close-to-close returns overstate what a rule can capture; measure from the first tradable price and charge the auction slippage. Before re-testing an index or calendar flow, read [[Index Rebalancing]].

## Related

- [[Published calendar effects in SPY are too weak to beat holding it]]
- [[A rule picked from many tests will do worse live]]
- [[A ticker is an identity only on a date]]
