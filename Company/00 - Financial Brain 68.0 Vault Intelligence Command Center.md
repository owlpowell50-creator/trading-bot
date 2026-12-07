---
categories:
  - "[[Bot docs]]"
tags:
  - type/dashboard
  - domain/methods
generated: tools/fb68/dashboard.py (fb68-dashboard-1)
updated: 2026-12-07
---

# Financial Brain 68.0 — Vault Intelligence Command Center

Every number below is read from a file an FB68 step wrote, or measured when this note was generated (repository
claude-2/fb71 at `21332c6155b3`). Regenerate with `python -m tools.fb68 dashboard`. FB68 improves research; it changes no
trading rule, strategy, decision or order, and it claims nothing about returns.

## Financial knowledge

| Measure | Before FB68 | Now |
|---|---|---|
| Notes in the repository | 630 | 876 (246 added, 17 existing notes changed since `e6926ffc`) |
| Substantive notes (150+ words with numbers or sources) | 367 | 598 |
| Research notes (new folder `Research/`) | 0 | 203 (Companies 141, Demonstrations 10, Investigations 6, Lessons 12, Methods 23, Sectors 11) |
| Notes tagged with a financial domain | 0 | 43 |
| Financial domains with at least one note | 0 of 20 | 20 of 20 |
| Sectors with company research | 0 of 11 | 11 of 11 |
| Company research notes | 0 | 141 (43 on fiscal 2025 or later; 98 dated to a decision day on purpose) |
| Analysis profiles (industry templates) used | — | 15: INDUSTRIAL 24, CONSUMER_STAPLES 16, ENERGY_PRODUCER 14, SOFTWARE_INTERNET 13, CONSUMER_DISCRETIONARY 12, UTILITY 11, MATERIALS 8, HEALTH_CARE 8, BIOPHARMA 7, BANK 7, COMMUNICATION 7, REIT 5, SEMICONDUCTOR 4, INSURER 4, GENERAL 1 |

**Domains** (notes tagged, before → now):

| Domain | Before | Now |
|---|---|---|
| equities | 0 | 2 |
| trading | 0 | 3 |
| fixed-income | 0 | 1 |
| derivatives | 0 | 1 |
| quantitative | 0 | 1 |
| portfolio | 0 | 1 |
| risk | 0 | 1 |
| macro | 0 | 1 |
| fx | 0 | 1 |
| commodities | 0 | 1 |
| corporate-finance | 0 | 3 |
| accounting | 0 | 6 |
| valuation | 0 | 2 |
| real-estate | 0 | 1 |
| credit | 0 | 2 |
| private-markets | 0 | 1 |
| banking-insurance | 0 | 2 |
| financial-history | 0 | 1 |
| industry | 0 | 1 |
| methods | 0 | 11 |

Thinnest domains now: fixed-income (1), derivatives (1), quantitative (1), portfolio (1), risk (1).

**Sectors:**

| Sector | Notes tagged | Company notes |
|---|---|---|
| information-technology | 19 | 17 |
| health-care | 17 | 15 |
| financials | 15 | 11 |
| energy | 16 | 14 |
| industrials | 28 | 25 |
| consumer-discretionary | 13 | 12 |
| consumer-staples | 19 | 16 |
| utilities | 14 | 11 |
| real-estate | 7 | 5 |
| materials | 9 | 8 |
| communication-services | 8 | 7 |

## Financial data quality

| Finding | Count | Source |
|---|---|---|
| Snapshots scanned | 155 | `state/fb68/data_defects.json` |
| Stale company financials (revenue concept the map misses) | 2 | [[Financial data defect registry]] |
| Missing revenue concepts | 2 (us-gaap:HealthCareOrganizationPatientServiceRevenue, us-gaap:OperatingLeaseLeaseIncome) | same |
| Zero revenue tag picked over the real figure | 3 | same |
| Priority list picks a smaller revenue concept | 21 | same |
| Share-class gaps (per-class counts missing) | 14; FB64 cases unresolved 11, partial 2 | same; `state/fb68/rejections.json` |
| Reporting identity issues (SPAC shell vs operating company) | 1 company reconstructed (NuScale) | [[Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)]] |
| Third-party news before the decision | INCOMPLETE in 79 of 79 FB64 cases | no free licensed archive before 2026 |
| Raw price files committed to the public repository | 163 (19.5 MB); hashed in manifests: 163 | [[Licensing review of committed market data]] (owner decision) |

## Research intelligence

| Measure | Before | Now |
|---|---|---|
| Retrieval, held-out questions, hit@5 | 9% (search over pre-FB68 notes) | 100% (router + entities + cutoff); search alone over the new notes 86% |
| Retrieval, held-out, mean reciprocal rank | 0.07 | 0.97 (search alone 0.65) |
| Numeric answers matching an independent reference calculator | — | 10/10 (first run 7/10: reference-side mismatches, documented) |
| FB68 tables vs BOT 3's tables | — | 108 agree, 2 differ with the reason found, 0 unexplained, of 111 |
| Research demonstrations passing their independent checks | — | 10/10 |
| Contradictions found / resolved by evidence / open with an owner | — | 24 / 10 / 14 (LOW 7, HIGH 3, MEDIUM 14) |
| Wikilinks inside `Research/` resolving to a note | — | 1637 of 1637 (233 distinct targets) |

Supported analytical methods: the router's 17 profiles (bank, insurer, REIT, utility, midstream, pre-revenue
biotech, biopharma, health care, semiconductor, software and internet, energy producer, industrial, materials, consumer
staples, consumer discretionary, communication, general), 15 of them used by the company notes, and
23 method notes covering 20 of the 20 financial domains. See [[Contradictions in the Brain's research]].

## Historical lessons

12 lessons from FB63-FB65 ([[Lessons from FB63 to FB65]]): MEASURED 6, TESTED IN CODE 4, VALIDATED ON UNTOUCHED 2.
Nothing is marked validated because it was written down.

| Lesson | Evidence level |
|---|---|
| [[Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company]] | TESTED IN CODE |
| [[Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old]] | TESTED IN CODE |
| [[Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins]] | TESTED IN CODE |
| [[Lesson - share counts - per-class counts and several registrants make a cover page ambiguous]] | MEASURED |
| [[Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility]] | MEASURED |
| [[Lesson - event dates - historical results dates are estimates, bounded by SEC deadlines]] | MEASURED |
| [[Lesson - extreme moves - a large one-day move is data until a second source confirms it]] | MEASURED |
| [[Lesson - stop gaps - a stop limits the planned loss, not the realised one]] | MEASURED |
| [[Lesson - rule approximations - rounding, quarter counting and fixed stances distort the CIO's gates]] | MEASURED |
| [[Lesson - information leakage - every source must be dated before the decision, to the minute]] | VALIDATED ON UNTOUCHED |
| [[Lesson - audit discrepancies - two auditors disagreed because the seal order was not provable]] | VALIDATED ON UNTOUCHED |
| [[Lesson - accounting assumptions - zero tags, payout ratios and concept names each broke a calculation]] | TESTED IN CODE |

Repeated weaknesses (FB65 classifier, development data): seal order not proven, shares unresolved, HIGH challenges,
report-date misses. Unresolved: whether any research view adds value once a strategy is validated (FB65 CH-1
inconclusive on cohort B).

## Trading research support

| Why FB64 said no buy (79 cases) | Count |
|---|---|
| Decisive gate: G3 track record not validated | 72 |
| Decisive gate: G2 two negative lines | 3 |
| Decisive gate: G0 engine error | 1 |
| Decisive gate: G1 missing evidence | 3 |
| Research verdict: DATA INTEGRITY FAILURE | 6 |
| Research verdict: INSUFFICIENT EVIDENCE | 0 |
| Research verdict: UNATTRACTIVE OPPORTUNITY | 32 |
| Research verdict: POTENTIALLY ATTRACTIVE OPPORTUNITY | 14 |
| Research verdict: STRATEGY NOT VALIDATED | 27 |

- **Strategy validation gap:** 78 of 79 cases had no validated edge on their date; 4 were supportive on two research lines and stopped only by it.
- **Data limitations:** 6 data integrity failures; 3 corrected research replays, decisions changed: 0.
- **Sector-specific issues:** utility leverage judged on an industrial threshold in 7 cases; the quarterly freshness flag was a false alarm in 11 of 12 cases.
- **Decision-engine integrations (BOT 3):** cio-631.1 zero-revenue guard and stop rounding: merged into main (FB64's records stay on the frozen cio-631). Still pending: revenue concept map; SEC-deadline cap on report dates; sector leverage thresholds; SIC classification conflicts.

See [[Why FB64 approved no investments]] and [[Research verdicts for the FB64 decisions]].

## Obsidian graph

| Where | Notes | Wikilinks | Orphans | Broken links | Colour groups | Groups matching a note |
|---|---|---|---|---|---|---|
| Vault (Mac), before FB68 (2026-12-06T14:21Z) | 623 | 3220 | 29 | 170 | 136 (sha 22d98d179f40) | 12 groups, 287 notes |
| Vault (Mac), measured: FB68 on main and mirrored (Research/ not yet mirrored) (2026-12-06T15:33Z) | 627 | 3254 | 29 | 196 | 136 (sha 22d98d179f40) | 13 groups, 288 notes |
| Vault (Mac), simulated: Research/ mirrored too (needs BOT 3, M-0086) (2026-12-06T15:33Z) | 830 | 4882 | 29 | 171 | 136 (sha 22d98d179f40) | 43 groups, 491 notes |
| Repository, before FB68 | 630 | 3231 | 40 | 197 | — | — |
| Repository, now (claude-2/fb71 21332c61) | 876 | 5140 | 40 | 219 | — | — |

The vault already mirrors FB68's Command Center and Wiki notes (vault-galaxy synced main at 15:32 UTC); their 26 links to Research/ notes stay unresolved until BOT 3 adds Research/ to MIRROR_RX (M-0086, M-0087). With Research/ mirrored the vault has 171 broken links, none in an FB68 note (170 before FB68; the extra one is outside FB68), and the same 29 orphans, none of them an FB68 note.

The 136 colour groups and their order are unchanged (sha shown); the canonical registry
`Company/_registry/knowledge_colors.json` belongs to BOT 3 and was not edited. New notes use the existing
`domain/*`, `sector/*` and `type/*` tags, so they colour by the existing groups. `Research/` reaches the vault only when
BOT 3 adds it to the vault-galaxy mirror list (requested in M-0086).

## Multi-bot integration

| Item | Status |
|---|---|
| Shared data contracts (FB66) on the bots' real outputs | PASS (check_done validation group, 6 Dec) |
| FB68 tables vs BOT 3's fundamental tables (111 FB64/FB63.1 cases) | 108 agree, 2 differ with the reason found (HCA, FLS), 0 unexplained |
| FB64 frozen records (2,009 files) | unchanged; cohort C never read |
| M-0088 to BOT 1: revenue concepts, CECL HTM concepts, share classes, price checks | sent 6 Dec 15:23 UTC (FYI, no change to BOT 1 files) |
| F-025 finding: five verdicts, two misfiring engine flags | recorded |
| T-025 FB68 task | READY FOR INTEGRATION |
| REQ-0004 (owner grant request for FB67 shadow forecasts) | registered by BOT 1 as a request only (M-0089); nothing starts without the owner's grant |
| cio-631.1 (BOT 3): zero-revenue guard and stop rounding | merged into main by BOT 3 at b49651b (6 Dec 15:34 UTC); FB64's records stay on cio-631 as frozen; re-running FB64 cases on cio-631.1 would be a new validation experiment, not an edit |
| M-0090 to BOT 1: Checks fail on main because expansion_checkpoint_69_1.json has no time stamp (contract CM-1) | reported 6 Dec 15:26 UTC; BOT 1's file, not edited by BOT 2 |
| M-0085: BOT 3 review of FB64 (sent 6 Dec 14:09 UTC) | no reply yet |
| M-0086 / M-0087 / I-014: Research/ in the vault-galaxy mirror (BOT 3) | requested; 25 vault links unresolved until done |
| Engine findings for BOT 3: revenue map, zero tag, quarterly flag, utility threshold, G6 structure, report-date cap, SIC conflicts | handed over in M-0087; nothing changed by BOT 2 |
| Licensing of 163 committed Yahoo price files (data/fb63, data/fb631) | escalated to the owner; BOT 3 asked not to move or delete |
| GDELT historical news (REQ-0003) | waiting for the owner |

Shared interfaces: FB64 frozen records unchanged: **True** (0 changed or missing, 0 added, cohort C cases []).
Tests: FB68 branch: 657 self-tests pass (636 before + 21 FB68), 607 on bare Python 3.11, check_done all 112/112. Main after merge: 682 of 683 pass; the 1 failure and 5 check_done failures are in BOT 1's FB69.1 work in progress (reported in M-0090); FB68's atlas group passes.
