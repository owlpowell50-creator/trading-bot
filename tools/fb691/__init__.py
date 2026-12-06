"""
Financial Brain 69.1 - PROJECT FOUNDATION: the financial data integrity repair (BOT 1; research only, never trades).

FB40's stock-factor data (tools/factor_data.py) keeps the FIRST filed annual value of every fiscal year. A company that
listed by merging into a SPAC keeps the shell's SEC filer number, so for the years before the merger the first filed
values are the shell's, and the shell's months of trading under the successor's ticker entered the universe and the
volatility inputs. tools/factor_data.py is decision code frozen by FB64-PROTOCOL-1 (BOT 2/3), so it is never edited:
this package rebuilds FB40 beside it, from the same caches, and proves that its unchanged variant reproduces the frozen
result before any corrected variant is reported.

  classify.py  which entity presented each value (shell / accounting predecessor / post-merger / valid continuous /
               unresolved) from EDGAR evidence known at the time
  facts.py     the first-filed lists rebuilt from raw companyfacts with every value's accession (identical to
               factor_data.extract when nothing is excluded), the corrected lists, operating dates, quality checks
  build.py     FB40's universe and portfolios with the corrections as switches (v1 / v2-spac / v2 / v2.1)
  secdata.py   GitHub-only: companyfacts.zip and submissions.zip -> the per-filer inputs (Actions cache)
  verify.py    GitHub-only: an independent re-derivation from data.sec.gov for sampled cases and controls
  trust.py     the trust label of a value (VERIFIED / VERIFIED WITH LIMITATIONS / UNRESOLVED / INVALID / MISSING)
  report.py    registry, comparison, note, checkpoint
"""
VERSION = "fb691-1"
CLASS_VERSION = "fb691-class-1"
