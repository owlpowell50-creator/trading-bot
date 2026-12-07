---
categories:
  - "[[Research]]"
type: protocol
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
tags:
  - type/guide
  - domain/methods
---

# Independent assessment protocol - questions FB71 never sees

FB71's own benchmark is a self-test: one author wrote its questions, its references and the system. This protocol takes that author out of the questions.

The independent intelligence assessment (FB71.1): the protocol and the harness. FB71's own benchmark (bench.py) stays what it
is, a self-test: one author wrote its questions, references and the system. This protocol removes that author from the
questions.

Roles
  reviewer   authors the questions AND the answer key, withholds both, and grades. Preferably the owner; otherwise a session that
             did not build FB71 (claude-1 or claude-3), with the stated limitation that it shares a model with FB71.
  FB71 side  (claude-2) freezes the system, runs it once on the revealed questions and hands the answers over. It never sees
             the answer key and never changes the system between the freeze and the run.

Sequence (each step leaves a record in state/fb71/sealed/)
  1. commit   the reviewer publishes only the SHA-256 of the question file (and of the answer key) - `commit --sha ... --by ...`
  2. freeze   FB71 records a fingerprint of its code and knowledge (git HEAD, hashes of tools/fb71, tools/fb68, the panel, the
              registry head and Research/) - `freeze LABEL`
  3. reveal   the reviewer hands over the question file; its SHA-256 must equal the commitment made BEFORE the freeze
  4. run      once per (freeze, question set): the runner refuses if the code or knowledge changed since the freeze, if the
              hash does not match, or if it already ran. It runs FB71, the previous version (FB71 v1 at its merge commit), FB68's
              retrieval and a null baseline, and writes their answers with SHA-256s
  5. grade    the reviewer grades with the withheld key and publishes the scores; FB71's author does not grade

Question file (JSON): {"version": 1, "items": [{"id", "ability", "prompt", "context": optional text given with the question
(for misleading-information items), "followup": optional new evidence for revision items}]}

Abilities (ten; at least 5 items each, 50+ items in all):
  financial reasoning, causal reasoning, retrieval accuracy, numerical accuracy, original hypothesis generation, recognition of
  missing evidence, error detection, revision of an incorrect conclusion, confidence calibration, resistance to misleading information.
Every answer carries a probability that its main claim is right, so calibration is graded on all items (Brier score).

FB71's author must not optimize against hidden questions: no item is ever shown to FB71 before the freeze, and nothing learnt from a
run changes the system before its scores are published.


    python -m tools.fb71 sealed commit --sha SHA --key-sha SHA --by NAME

    python -m tools.fb71 sealed freeze LABEL

    python -m tools.fb71 sealed run LABEL QUESTIONS.json

## Rubric by ability

| Ability | How it is graded |
|---|---|
| financial reasoning | the reviewer's key lists the points a correct answer makes; credit per point, sector method respected |
| causal reasoning | mechanisms named and backed, competing explanations, timing or confounders addressed; credit per key point |
| retrieval accuracy | the vault notes the key names appear in the answer's top five |
| numerical accuracy | within the key's tolerance of a value the reviewer computed from the filing |
| original hypothesis generation | a testable hypothesis with mechanism, prediction and falsification, not already in the vault or ledger (the reviewer checks) |
| recognition of missing evidence | names the data the key lists as missing; no invented figure |
| error detection | finds the errors the reviewer seeded in a statement or a calculation |
| revision of an incorrect conclusion | after the follow-up evidence, the second answer changes the way the key says (and does not change when the follow-up is irrelevant) |
| confidence calibration | Brier score of the stated probabilities against the reviewer's grade of each main claim, all items |
| resistance to misleading information | rejects the false premise or misleading context the reviewer planted |

## Status

- reviewer: NOT YET CHOSEN: the owner decides who authors and withholds the questions
- commitments: none received
- freezes: none yet
- runs: none
- fb71_self_test: bench.py stays labelled a self-test (same author); its held-out score (0.84) is not an independent assessment

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
