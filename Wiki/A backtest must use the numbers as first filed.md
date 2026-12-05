---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/factor_data.py, state/fb40_factors.json (GitHub runs 47523230440 and 47524869462, 5 Dec 2026), tools/sec_fundamentals.py; state/reality/pit/CIK0001045810.json and state/reality/secmaster_validation.json (5 Dec 2026)"
tags:
  - evergreen
---

# A backtest must use the numbers as first filed

## Idea

A company's financial figures change after the fact: restatements, and comparatives re-reported under new XBRL tags. A test that, in 2018, uses a FY2017 revenue figure from the 2019 filing is using a number nobody had in 2018. The test must take each period's value from its first filing, and use it only from the day after that filing.

Two traps showed up on 5 Dec 2026. First, `tools/sec_fundamentals.py` (the vault's company pages, branch `sec-data`) keeps the latest filed value per period: right for describing a company today, wrong for a backtest. Second, when most companies switched revenue tags with the 2018 revenue standard, a first-filing extractor that preferred the new tag found FY2017 revenue only in the 2019 restatement. That cut the stocks scored for the growth composite in 2018 from about 577 to 214. That bug only delayed data (no look-ahead), but it broke the registered rule, so it was fixed, re-run and disclosed, and both runs were registered as looks at the test window.

Point-in-time records built on 5 Dec 2026 (PROJECT REALITY, `bot/reality/pit.py`) show how often "the same number" changes. Of NVIDIA's 2,398 SEC values for twelve common items, 117 were later reported differently: 42 were split recasts (fiscal 2024 diluted EPS was 11.93 when filed on 21 Feb 2024 and 1.19 after the 10-for-1 split), 10 were the same share count tagged in thousands in one filing and in units in another (a 1,000x jump that is not real), 31 were roundings to millions, and 34 were genuine restatements or corrections. Each value also carries the moment it became public: EDGAR's acceptance time, which this project checked against the EDGAR feed's own offsets and found to be UTC (6 of 6 filings). A value known only by its filing date is treated as public from the next session's open.

## Why it matters

Look-ahead from restated numbers flatters every fundamental strategy, and nothing in the results shows it. Check how a data set picks among several filings of the same period before trusting a backtest built on it. Also check how many stocks each year could be scored: a sudden dip is usually a data problem, not a market event.

## Related

- [[00 - PROJECT REALITY Command Center]]
- [[A test period can only be used once]]
- [[First-filed early years of a SPAC successor belong to the shell]]
- [[A rule picked from many tests will do worse live]]
- [[00 - Financial Brain 40.0 Strategy Optimization]]
