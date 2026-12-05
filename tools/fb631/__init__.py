"""Financial Brain 63.1: validation, repair and a multi-case historical cohort.

Financial Brain 63.0 (data/fb63, tools/fb63, commit 98f5c53) is a completed, frozen experiment: nothing here changes it.

  pitfund      point-in-time fundamentals: the latest presentation public before the decision (bot/reality/pit.py
               records with EDGAR acceptance times), reporting-entity continuity, provenance per value
  continuity   SPAC shells, accounting predecessors and business combinations from SEC disclosures
  pricecheck   multi-stage validation of large price moves (CONFIRMED MARKET MOVE / LIKELY DATA ERROR / UNRESOLVED)
  shares       share-count reconciliation by class and date (no weighted averages as point-in-time counts)
  events       report-date calendar from the company's own filing history and SEC deadlines (estimated vs confirmed)
  newsarchive  dated archive of authoritative disclosures with publication, event and retrieval times
  strategy     the exact CIO strategy (fb46-cio-1 + ta-signal@1) and its 63.1 version as executable rules, and a backtest
  cohort       the frozen multi-case protocol, selection, per-case freeze/decide/outcome/simulate/audit, scorecard
"""
