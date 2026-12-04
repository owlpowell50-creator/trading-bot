"""
bot.learn - Financial Brain 39.0: the bots' learning system (owner's request, 4 Dec 2026).

Paper money only. Nothing in this package places, changes or cancels an order, changes a strategy, a risk limit
or the kill switch, or marks a rule approved: it records, reviews, tests and proposes. Approval of any strategy
change is the owner's (CLAUDE.md, PLAYBOOK section 3).

What it does (each module says how):
    core.py      the immutable decision and trade journal (append-only JSONL, SHA-256 hash chain, amendments never
                 overwrite) and the append-only registries (lessons, strategy versions, holdout use)
    ingest.py    turns the bots' own records (state/*.json) into journal entries, idempotently
    review.py    post-trade reviews (15 questions), decision quality vs outcome, mistake classification
    evaluate.py  walk-forward splits with purge/embargo, the holdout register, champion vs challenger with
                 acceptance criteria written first, and an independent risk review
    forecast.py  forecast registry and scoring (Brier, calibration), skipped-candidate (opportunity) review
    regime.py    market regimes from a documented, point-in-time classification
    report.py    lesson registry views, research queue, learning scorecard, the Command Center note, checkpoint
    demo.py      demonstrations A-H on labelled historical records or synthetic fixtures (a separate journal)

Three kinds of learning (section 22 of the request): A memory (implemented: lessons are stored and retrieved
by bot, strategy, symbol and regime), B strategy improvement (implemented: challengers are proposed and tested;
the owner approves), C model training (research only: one trained filter, failed its test, not deployed; see
training.py). optimize.py writes the Financial Brain 40.0 strategy dashboard and checkpoint.
Writing notes or JSON does not change any model's weights.

    python -m bot.learn run        # ingest + review + forecasts + notes (what the workflows call)
    python -m bot.learn verify     # check the journal's hash chain and the registries
    python -m bot.learn demo       # rebuild the demonstrations A-H (separate demo journal)
    python -m bot.learn lessons --bot day-trader --strategy orb-pair    # memory retrieval
"""
