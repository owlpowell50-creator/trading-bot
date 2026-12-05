---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "Financial Brain 63.0 case on NuScale Power (data/fb63/results/audit.json, stage 'Financial data integrity'); SEC companyfacts CIK 1822966"
tags:
  - evergreen
---

# First-filed early years of a SPAC successor belong to the shell

## Idea

A company that listed by merging into a SPAC keeps the SPAC's SEC filer number. Its earliest 10-K filings are the shell's own: the shell reports net income from warrant revaluations and almost no cash flow. The operating company's figures for those same years appear later, as comparatives in its own 10-Ks. A "first-filed value" rule therefore picks the shell's numbers for the pre-merger years and the company's numbers afterwards, so one history mixes two businesses.

On NuScale Power (merged with Spring Valley Acquisition Corp in May 2022), the first-filed FY2021 net income is +$3.2 million (the shell). NuScale's 10-K filed on 15 March 2024 shows -$102.5 million for the same year. FY2021 operating cash flow is -$0.9 million first filed and -$99.2 million later. The CIO's evidence line therefore printed a positive FY2021 net margin of 112% for a company losing about $100 million a year.

The check: compare each first-filed annual value with the company's latest presentation of that year that was already filed by the as-of date. If they differ by more than 25%, do not use the year. That is either a restatement or a different reporting entity, and neither is what investors knew about this business at the time. `tools/fb46/cio.py` now does this (`entity_breaks`, tests in `tests/test_fb63.py`).

## Why it matters

Point-in-time research needs both rules: a value counts only from its first filing, and only if it describes the same business. Without the second rule, every SPAC-era listing (hundreds of stocks from 2020-2022) carries invented growth and margin histories into fundamental scores and factor backtests. The FB40 factor data uses the same first-filed rule, so it is exposed too.

## Related

- [[A backtest must use the numbers as first filed]]
- [[00 - Financial Brain 40.0 Strategy Optimization]]
- [[A small sample cannot tell skill from luck]]
