"""PROJECT TITAN, Financial Brain 47.0-54.0 (research and paper only; claude-2, T-018).

    python -m tools.titan audit                 # verified starting state: inventory with evidence (54)
    python -m tools.titan readiness [--save]    # production readiness registry + dashboard (54)
    python -m tools.titan release NAME --components a,b [--base REF] [--extra-test PATH]   # release gate (54)
    python -m tools.titan security [--save]     # permission policy, write scan, workflow and secret audit, injection tests (51)
    python -m tools.titan perf [--save]         # independent performance verification from raw records (52)
    python -m tools.titan review [ID]           # adversarial bull / bear / independent review of live theses (47)
    python -m tools.titan network [--shock X]   # economic relationship network and shock tracing (48)
    python -m tools.titan regime [--as-of D]    # market regime analyst, point in time (50)
    python -m tools.titan lab [run ID]          # experiment laboratory: proposals, pre-registration, execution (49)
    python -m tools.titan allocate              # capital allocation scenarios with risk review (53)
    python -m tools.titan workflow "QUESTION"   # end-to-end research workflow to a journaled decision (Phase 9)
    python -m tools.titan questions             # the Phase 10 question suite with before/after evaluation (Phase 17)
    python -m tools.titan dashboards            # PROJECT TITAN Command Center + Production Readiness + checkpoint

Reuses rather than rebuilds: FB46 (health, job registry, lab gates, CIO, CRO gate, record envelope, hash-chained
journals), bot.learn regime R1, tools/risk42, the hypothesis ledger, FB41/FB43/FB45 outputs. Nothing here places,
changes or cancels an order, changes a strategy, touches the kill switch, state/halt.json or the owner's off switch.
"""
