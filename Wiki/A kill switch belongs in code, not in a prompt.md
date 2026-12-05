---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "bot/killswitch.py"
tags:
  - evergreen
---

# A kill switch belongs in code, not in a prompt

## Idea

bot/killswitch.py checks every day-trading order before it is sent. It halts trading at a 2% daily loss or an 8% fall from the account's peak, and it refuses any single order that risks more than 1% of equity (without halting). A halt writes state/halt.json, and trading stays stopped until a person deletes that file. No agent, prompt or scheduled task can resume it, and the research desk is not allowed to touch it.

## Why it matters

An AI can misread instructions, be wrong, or be manipulated by text it reads. Hard limits must not depend on anything reading them correctly; they have to sit in the code path that sends orders.

## Related

- [[02 - Risk Limits]]
- [[A stop must never block an order that only reduces risk]]
- [[A small sample cannot tell skill from luck]]
- [[PLAYBOOK]]
