"""python -m tools.mergerarb STAGE

  sec [smoke]   (GitHub Actions) EDGAR form indexes 2008-2025 -> deal episodes -> submissions + documents ->
                data/mergerarb/deals.jsonl, deals_summary.json, samples/ (a few public filing extracts for the tests)
  prices [smoke](GitHub Actions) Alpaca daily bars for the targets (and acquirers) in their deal windows, kept in the
                Actions cache only -> derived per-deal numbers data/mergerarb/deal_metrics.jsonl, the variant return
                tracks data/mergerarb/tracks.json and the announcement event study data/mergerarb/event_study.json
  evaluate      (anywhere) walk-forward choice of the rule variant to 2020, the evidence pipeline once, memory log,
                ledger, note "Research Loop/Merger Arbitrage.md"
  status        what exists and its counts
  verify        the safety checks of this tool (no order code, no raw prices committed, limits respected)
"""
from __future__ import annotations

import sys


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 1
    cmd, rest = argv[0], argv[1:]
    if cmd == "sec":
        from . import stage_sec
        return stage_sec.run(smoke="smoke" in rest)
    if cmd == "prices":
        from . import stage_prices
        return stage_prices.run(smoke="smoke" in rest)
    if cmd == "evaluate":
        from . import evaluate
        return evaluate.main(rest)
    if cmd == "status":
        from . import evaluate
        return evaluate.status()
    if cmd == "verify":
        from . import checks
        probs = checks.problems()
        for p in probs:
            print("❌", p)
        print("✅ merger-arb checks pass" if not probs else f"{len(probs)} problem(s)")
        return 1 if probs else 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
