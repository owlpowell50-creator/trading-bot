"""
tools/yearsim - the one-year learning simulation (9 Dec 2025 to the latest close).

A historical REPLAY of the current paper model and its agents: it places no orders, calls no broker, reads no keys and
changes no strategy, limit or kill switch. Every decision is recomputed from data up to its own date (a look-ahead test
checks this), executed at the next close with the model's own costs, and scored afterwards against SPY after costs.

The owner's rule for this data (Oliver, 9 Dec 2026, decision card in the project thread): "Replay and learn, no new
rules". The replay may produce PROPOSED lessons; it must not tune or select any new rule on this year, and any fix it
suggests has to be confirmed on forward shadow data before it can be adopted. Lessons land in the hash-chained
state/yearsim/lessons.jsonl at status DISCOVERED or HYPOTHESIS PROPOSED; only the owner approves a lesson.
"""
