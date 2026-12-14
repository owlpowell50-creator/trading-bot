"""The six-agent trading desk (owner request 14 Dec 2026, PLAYBOOK section 33).

Researcher -> Quant -> Risk manager -> Auditor -> Oliver; Trader -> Analyst -> Researcher. Each role has one job and
writes only its own outbox (state/desk/outbox/<role>.jsonl); tickets move between roles through the desk queue, the
merge of those outboxes. Research and governance only: no role places an order or changes a strategy, a limit, a
halt or the off switch.

    python -m tools.tradedesk status | step [ROLE|all] | verify | view | roles
    python -m tools.tradedesk act ROLE KIND --actor NAME [--type T] [--ticket ID] [--ref ID] --subject "..." [--body JSON]
    python -m tools.tradedesk signoff IDEA-TICKET --actor claude-3      (Claude 3 signs off a passed idea as the Quant)
"""
