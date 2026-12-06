---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "Financial Brain 63.0 case on NuScale Power (data/fb63/results/audit.json, stage 'Financial data integrity'); SEC companyfacts CIK 1822966; Financial Brain 63.1 investigation of the 25% filter (tests/test_fb631.py Investigation630Filter, 5 Dec 2026)"
tags:
  - evergreen
---

# First-filed early years of a SPAC successor belong to the shell

## Idea

A company that listed by merging into a SPAC keeps the SPAC's SEC filer number. Its earliest 10-K filings are the shell's own: the shell reports net income from warrant revaluations and almost no cash flow. The operating company's figures for those same years appear later, as comparatives in its own 10-Ks. A "first-filed value" rule therefore picks the shell's numbers for the pre-merger years and the company's numbers afterwards, so one history mixes two businesses.

On NuScale Power (merged with Spring Valley Acquisition Corp in May 2022), the first-filed FY2021 net income is +$3.2 million (the shell). NuScale's 10-K filed on 15 March 2024 shows -$102.5 million for the same year. FY2021 operating cash flow is -$0.9 million first filed and -$99.2 million later. The CIO's evidence line therefore printed a positive FY2021 net margin of 112% for a company losing about $100 million a year.

Financial Brain 63.0 first patched this with a filter: drop any year whose first-filed value differs by more than 25% from the company's later presentation. Financial Brain 63.1 (5 Dec 2026) tested that filter and replaced it. It never read a filing dated after the cutoff, but it compared dates without times, so a 10-K accepted after the close on the decision day counted as known. It also dropped legitimate restatements that investors had already seen. The 25% threshold was arbitrary.

The rule that replaced it has two parts. First, a value is known from its EDGAR acceptance time, and each fiscal year uses the latest 10-K presentation public before the decision, with its revision history kept. Second, a continuity check marks a filer as the successor of a SPAC from its 8-K item 5.06 (or, as weaker evidence, the EDGAR rename date). Values the shell filed before the combination never describe the operating company, and a year that only the shell reported stays unresolved rather than being merged in. On NuScale the FY2021 net income used is now -$102,493,000 from accession 0001822966-24-000039, and the shell's +$3,202,748 is listed as excluded (`tools/fb631/pitfund.py`, `tools/fb631/continuity.py`, tests in `tests/test_fb631.py`).

## Why it matters

Point-in-time research needs both rules: a value counts only from its first filing, and only if it describes the same business. Without the second rule, every SPAC-era listing (hundreds of stocks from 2020-2022) carries invented growth and margin histories into fundamental scores and factor backtests. The FB40 factor data used the same first-filed rule. Financial Brain 69.1 (6 Dec 2026) measured what FB40 actually read: of 404 former shells among its 3,819 listed filers, 37 had their shell values or their shell trading read between 2017 and 2026; NuScale was not among them, because it entered FB40's universe only in May 2024, after its own reports. The repaired FB40 is built beside the frozen one and dates each report's presenter by its period end, not by its filing date ([[A report describes the company on its period end, not on its filing date]]).

## Related

- [[A backtest must use the numbers as first filed]]
- [[A shell's trading under its successor's ticker is not the successor's history]]
- [[00 - Financial Brain 69.1 Data Integrity Repair]]
- [[00 - Financial Brain 40.0 Strategy Optimization]]
- [[A small sample cannot tell skill from luck]]
