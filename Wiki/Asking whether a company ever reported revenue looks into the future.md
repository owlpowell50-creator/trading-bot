---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "Financial Brain 69.1 (tools/fb691/facts.py derive, state/fb691/checks.json point_in_time_operating_exclusions and truncation, registry amendments 4 and 6, GitHub run 47672311983, 6 Dec 2026); frozen tools/factor_data.py operating()"
tags:
  - evergreen
---

# Asking whether a company ever reported revenue looks into the future

## Idea

Frozen FB40 (`tools/factor_data.py`, `operating()`) keeps a filer in the universe if it has *ever* reported revenue and assets, over its whole SEC history. In a backtest month that question uses filings made years later. A filer that had not yet filed a single operating report counts as an operating company from the first month it traded.

Financial Brain 69.1 asks the question as of the cutoff instead: a revenue fact (or a bank, insurer or REIT revenue line) and an assets fact must both have been filed before the formation month. On the full 2012-2026 run this kept 9,903 stock-months out of the v2 universe. Of the filers frozen FB40 actually held, 296 were kept out for at least one month (2,687 stock-months). Most are new holding-company CIKs that trade under an old ticker before their first 10-Q: Brookfield Asset Management (CIK 1937926, first revenue fact 9 May 2025, 103 months), BlackRock's new holdco (CIK 2012383, 97 months), Smurfit Westrock and Bunge Global.

## Why it matters

The truncation test exposes this kind of look-ahead and nothing else does: recompute each month from data cut at its cutoff and compare with the full run. Two shortcuts that looked harmless failed it. An "IPO prospectus counts as operating" rule (amendment 4) and an "operating before the merger" date taken from later filings (amendment 6) both changed earlier months once later data existed. After those fixes all 8 test months were identical in v2 and v2.1.

The cost is real. A new holdco CIK has no history of its own, so a genuine operating business sits out until its first report. Mapping a holdco to its predecessor's CIK is a separate repair that FB69.1 did not make.

## Related

- [[First-filed early years of a SPAC successor belong to the shell]]
- [[A shell's trading under its successor's ticker is not the successor's history]]
- [[A backtest must use the numbers as first filed]]
- [[00 - Financial Brain 69.1 Data Integrity Repair]]
