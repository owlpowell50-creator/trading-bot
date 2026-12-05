---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "bot/cro_gate.py, tools/fb46/cro.py (reduces_risk), tests/test_cro_gate.py"
tags:
  - evergreen
---

# A stop must never block an order that only reduces risk

## Idea

Since 5 December 2026 both paper bots send every order through the Financial Brain 46.0 risk officer first (`bot/cro_gate.py`). The gate can refuse an order for a stale price, a data fault, a size limit, a closed market or an active stop. None of those refusals apply to an order that only shrinks exposure: selling part or all of a long the bot holds, buying back a short, or the long-term bot moving into its T-bill cash fund. The gate still checks and logs those orders, but it lets them through.

The test that proves it (`test_cash_move_goes_through_a_cro_stop_and_bad_data`, synthetic account): with the CRO stop tripped and PDBC's price marked as failing, the cash-policy sells of VNQ and PDBC and the buy of SGOV all go through. A buy of VOO under the same stop is refused.

## Why it matters

A stop exists to protect the account. A stop that also blocks the exit traps the account in the risk it was meant to escape, at exactly the moment the risk is highest. The same applies to broken data. PDBC's price file showed a false −25.5% day on 3 December 2026, a distribution Yahoo missed. That must block new PDBC buys, not the sale of PDBC already held.

The same holds when the gate itself breaks. If it cannot run, a new entry is not sent, but an order that only reduces risk still goes and the error is printed in the run log (`test_broken_gate_still_lets_risk_reducing_orders_go`). The day trader's exits never pass through the gate at all: it flattens through its own close job and its bracket stops.

## Related

- [[A kill switch belongs in code, not in a prompt]]
- [[A big one-day move confirmed by a second source is news, not a data error]]
- [[A close is refused while bracket legs still hold the shares]]
- [[02 - Risk Limits]]
