"""Financial Brain 69.2 PROJECT FOUNDATION II (BOT 1): identity continuity and financial coverage on top of FB69.1.

  protocol.py     the rules, registered (hash-chained, state/fb692/registry.jsonl) before any result
  names.py        company-name normalisation for predecessor candidates
  chains.py       GitHub: the filers FB69.1's point-in-time test keeps out, why, and verified predecessor links
                  (same reporting entity = the successor's own comparative figures equal the predecessor's first-filed ones)
  merge.py        FB40 v2.2 = FB69.1 v2.1 + verified predecessors' point-in-time values; build, truncation test, changes
  independent.py  separate code: the predecessor links re-checked from data.sec.gov with another first-filed reader
  interfaces.py   which consumers use which reporting-period rule and which data version (static, from the repo)
  coverage.py     GitHub: first-filed annual values of concepts FB40 does not carry (working capital, debt maturities,
                  stock compensation, buybacks, acquisitions, interest, dividends), with meaning and coverage
  note.py         the integrity report, the version-adoption matrix, the checkpoint
Research only: no order, no strategy change, frozen code (tools/factor_data.py, tools/fb631/*, bot/reality/pit.py,
tools/fb691/* registered code) is imported, never edited.
"""
VERSION = "fb692-1"
