"""Financial Brain 46.0: integration layer (research and paper only).

    python -m tools.fb46 audit            # verified baseline + health of every component (functional checks)
    python -m tools.fb46 dataq [--save]   # data quality of the price files + dataset availability report
    python -m tools.fb46 daily [--no-trip]   # the scheduled daily health check (fb46_health.yml)
    python -m tools.fb46 verify           # hash-chain integrity of every state/fb46/*.jsonl log
    python -m tools.fb46 gate '<order json>'      # central pre-trade risk gate (CRO); the bots call it via bot/cro_gate.py
    python -m tools.fb46 kill status|trip "<why>"|recover --confirm "<why>"   # global paper kill switch
    python -m tools.fb46 lab              # strategy validation registry + independent historical example
    python -m tools.fb46 leaderboard      # forecast accuracy by task, from the hash-chained learning journal
    python -m tools.fb46 jobs             # job registry from the GitHub Actions schedules and run history
    python -m tools.fb46 cio SYMBOL       # CIO research decision (needs Alpaca and SEC: runs in GitHub)
    python -m tools.fb46 qa               # held-out question suite, baseline vs FB46
    python -m tools.fb46 report --out DIR # Master and Integration command centers

Nothing here places, changes or cancels an order, edits a bot's rules, or touches state/halt.json or the owner's
off switch. The kill switch here only ADDS a stop (state/fb46/kill.json). Since 5 Dec 2026 (owner's approval) both bots call the
gate immediately before every paper order (bot/cro_gate.py) and so honour the CRO stop; orders that only reduce risk
are never blocked.
"""
