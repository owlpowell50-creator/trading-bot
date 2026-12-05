"""Financial Brain 63.0: one real historical investment decision, end to end, with the outcome sealed until the
decision is frozen. Research only: never trades, never touches the paper bots. See data/fb63/preregistration.json.

    python -m tools.fb63 snapshot      # GitHub: pick the company by the pre-registered rule, freeze the 2025-09-30 information set
    python -m tools.fb63 decide        # run the research and the CIO on the snapshot only (file guard on), write the frozen decision
    python -m tools.fb63 outcome       # GitHub: download what happened after the decision (refused without a valid decision)
    python -m tools.fb63 simulate      # execution, accounting, dividends, benchmark, post-mortem inputs
    python -m tools.fb63 audit         # independent recomputation from the raw records
    python -m tools.fb63 report --out DIR   # the Obsidian case study
    python -m tools.fb63 verify        # hashes of the snapshot, decision and outcome; decision unchanged
"""
