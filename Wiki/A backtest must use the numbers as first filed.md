---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/factor_data.py, state/fb40_factors.json (GitHub runs 47523230440 and 47524869462, 5 Dec 2026), tools/sec_fundamentals.py"
tags:
  - evergreen
---

# A backtest must use the numbers as first filed

## Idea

A company's financial figures change after the fact: restatements, and comparatives re-reported under new XBRL tags. A test that, in 2018, uses a FY2017 revenue figure from the 2019 filing is using a number nobody had in 2018. The test must take each period's value from its first filing, and use it only from the day after that filing.

Two traps showed up on 5 Dec 2026. First, `tools/sec_fundamentals.py` (the vault's company pages, branch `sec-data`) keeps the latest filed value per period: right for describing a company today, wrong for a backtest. Second, when most companies switched revenue tags with the 2018 revenue standard, a first-filing extractor that preferred the new tag found FY2017 revenue only in the 2019 restatement. That cut the stocks scored for the growth composite in 2018 from about 577 to 214. That bug only delayed data (no look-ahead), but it broke the registered rule, so it was fixed, re-run and disclosed, and both runs were registered as looks at the test window.

## Why it matters

Look-ahead from restated numbers flatters every fundamental strategy, and nothing in the results shows it. Check how a data set picks among several filings of the same period before trusting a backtest built on it. Also check how many stocks each year could be scored: a sudden dip is usually a data problem, not a market event.

## Related

- [[A test period can only be used once]]
- [[First-filed early years of a SPAC successor belong to the shell]]
- [[A rule picked from many tests will do worse live]]
- [[00 - Financial Brain 40.0 Strategy Optimization]]
