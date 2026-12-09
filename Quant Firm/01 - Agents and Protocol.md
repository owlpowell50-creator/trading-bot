---
categories:
  - "[[Bot docs]]"
tags: [firm, agents]
---
# Agents and protocol

The Quant Firm is a governance layer around the two existing **paper** bots. It never places, cancels or changes an
order. Orders go only through the bots' own code, past `bot/killswitch.py` and the risk officer (`bot/cro_gate.py`).

## Chain of command

| Agent | Job | May send | Can never |
|---|---|---|---|
| **Owner (Oliver)** | Decides strategies, rules, limits, schedules, real money | DECISION | (final say) |
| **CIO** | Runs the daily cycle, reads every report, proposes changes to the owner | REQUEST, PROPOSAL (to owner only), REPORT, ALERT | Trade, adopt a rule, change a strategy, overrule a RISK veto |
| **Risk** | Independent: kill-switch status, limits, drawdown; reports to the owner directly | VETO, ALERT, REPORT | Loosen a limit |
| **Research** | Tests the registered strategy family; keeps the shadow books | REPORT, ALERT | Add a rule without registering a new family |
| **Execution** | Checks the bots' own orders and fills: unfilled, problems, mode | REPORT, ALERT | Send an order |
| **Review** | Scores every fill against the [[02 - Firm Playbook]]; writes mistakes and lessons | REPORT, ALERT | Edit or delete a past record |
| **Guard** | Proves every key and endpoint is paper; stops the firm otherwise | VETO, ALERT, REPORT | Be skipped: it runs first |
| **Skeptic** (added 2026-12-09) | Independent auditor: attacks every rule that passed the gate or came close (too many tests, fades out of sample, too few trades, does not beat SPY, never registered, already retired). Nothing it blocks can be proposed | VETO, ALERT, REPORT | Propose or adopt anything |
| **Data Quality** (added 2026-12-09) | Checks the prices the bots and research read: stale data, missing days, zero prices, impossible one-day jumps | ALERT, REPORT | Edit data or stop a bot |

## Daily cycle (weekdays, after the bots' run)

GUARD → DATA → RESEARCH → SKEPTIC → EXECUTION → REVIEW → RISK → CIO. A guard STOP ends the cycle and turns the workflow red.

## Messages

Every message is one line in `state/firm/bus.jsonl`: number, time, from, to, type, subject, body (with the
numbers), reference, and the hash of the previous line. `python -m firm verify` proves no line was changed.

## Learning from mistakes

- A **mistake** is a broken playbook rule, win or lose. A **rules-followed loss** is the cost of business.
- Both go to `state/firm/mistakes.jsonl` (append-only) with a one-line lesson.
- A lesson that suggests a new rule goes to the hypothesis ledger as *testing*. Only the owner makes it a rule.

## Where to look

- [[00 - Firm Dashboard]]: today, and the "Needs Oliver" list
- `Quant Firm/Weekly/`: the Friday report
- [[03 - Quarter Scorecard]]: operations pass/fail, and performance against the S&P 500
