"""
tools/fb64 - Financial Brain 64.0-65.0: the historical decision challenge and the improvement loop (claude-2 runs it
because BOT 3 was not working on it, owner's instruction 6 Dec 2026). Research only: no order is sent anywhere; each case
is its own hypothetical $100,000 cash account.

  status631.py  phase 1-2: what 63.1 repaired, each problem classified with evidence from code BOT 3 did not write
  protocol.py   phase 3-5: FB64-PROTOCOL-1 (cohorts A / B / C by date, sector strata, eligibility, frozen strategy and
                code hashes, pre-registered questions) and the append-only experiment registry
  select.py     phase 4: the hash-ordered, sector-stratified selection walk (BOT 3's eligibility rules and helpers)
  pipeline.py   phase 6-7: select -> snapshot -> guarded decide -> reveal -> simulate -> BOT 3 audit -> BOT 2 audit,
                with BOT 3's FB63.1 pipeline (tools/fb631) pointed at data/fb64 through its FB631_DATA setting; licensed
                prices stay in the GitHub run (cache), only derived records are committed
  report.py     phase 8-9: reliability, decision quality, investment performance on valid observations only, the
                pre-registered H-FB64-1 test
  improve.py    phase 10-12 (FB65): recurring mistakes on development cases, challengers, the learning scorecard

  python -m tools.fb64 status            phase 1-2 (state/fb64/status_631.json)
  python -m tools.fb64 freeze            write and register the protocol (refuses twice)
  python -m tools.fb64 run A|B           the cohort's stages (GitHub: data/fb64/STAGE on branch claude-2/fb64)
  python -m tools.fb64 report            reports and notes
"""
