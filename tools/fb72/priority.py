"""
priority.py - the preregistered rubric that decides which hypotheses deserve expensive testing.

Written and frozen (registry record 'priority' with the rubric's hash) before any strategy return is computed. The
judgment scores are claude-3's, recorded with a one-line reason each; the data and sample scores are measured
(tools/fb72/lab.py eligibility pass: counts only, no returns).

  rationale        0-3  credible economic mechanism, stated incentives
  data             0-3  3 if every input exists in approved sources, else 0 (and the idea is not testable)
  falsifiable      0-2  a clear number that would kill it
  novelty          0-2  0 = a well-known factor or a dead ledger family, 2 = not a published factor
  lookahead_safety 0-2  2 = only dated filings and prices; 1 = some timing ambiguity (Q4, share classes)
  execution        0-2  2 = monthly, liquid; 0 = weekly round trips in volatile names
  research_value   0-2  what the result teaches even if it fails
  sample           0-3  development observations (stock-months or events): >=3000 -> 3, >=1000 -> 2, >=300 -> 1, else 0

Gates: committee verdict TEST; data 3; sample >= 1 for development testing. A card with NO free parameter and sample 0
in development may instead take one preregistered evaluation (CONFIRMATORY path). At most five cards are selected:
highest total first, ties by id. Children (CHILD) follow their parent and do not use a slot.
"""
from __future__ import annotations

from . import critique as CR, ideas as I

MAX_SELECTED = 5
JUDGMENT = {  # rationale, falsifiable, novelty, lookahead_safety, execution, research_value, reason
    "H72-01": (3, 2, 1, 2, 2, 2, "strong mechanism; accruals overlap"),
    "H72-02": (2, 2, 0, 1, 2, 1, "well-known PEAD; Q4 missing"),
    "H72-03": (3, 2, 1, 1, 2, 2, "funding test is new; share-class ambiguity"),
    "H72-04": (2, 2, 2, 2, 2, 2, "less studied; debt concepts vary"),
    "H72-05": (3, 2, 2, 1, 1, 2, "clear mechanism; annual data stale at crash time; wider spreads"),
    "H72-06": (3, 2, 2, 2, 2, 2, "capital-cycle mechanism; few independent industries"),
    "H72-10": (2, 2, 1, 2, 2, 1, "known drift; small sample"),
    "H72-11": (2, 2, 0, 2, 0, 1, "known reversal; weekly costs"),
    "H72-13": (2, 2, 2, 2, 1, 2, "incentive framing; avoid-list only"),
    "H72-15": (3, 2, 1, 2, 1, 2, "structural incentive; BOT 1 evidence; one cohort"),
}
NO_FREE_PARAMETER = {"H72-15"}


def sample_score(n) -> int:
    if n is None:
        return 0
    return 3 if n >= 3000 else 2 if n >= 1000 else 1 if n >= 300 else 0


def score(eligibility: dict) -> list:
    rows = []
    for c in I.CARDS:
        r = CR.review(c["id"])
        v = r["committee"]["verdict"]
        ok, _ = I.testable(c)
        data = 3 if ok else 0
        j = JUDGMENT.get(c["id"])
        n_dev = (eligibility.get(c["id"]) or {}).get("dev_observations")
        s = sample_score(n_dev)
        row = {"hypothesis": c["id"], "title": c["title"], "committee": v, "data": data, "sample": s, "dev_observations": n_dev,
               "eval_observations": (eligibility.get(c["id"]) or {}).get("eval_observations")}
        if j:
            row.update(dict(zip(("rationale", "falsifiable", "novelty", "lookahead_safety", "execution", "research_value", "reason"), j)))
            row["total"] = sum(j[:6]) + data + s
        else:
            row["total"] = None
        gates = []
        if v != "TEST":
            gates.append(f"committee {v}")
        if not ok:
            gates.append("data missing")
        path = "DEVELOPMENT"
        if s < 1:
            if c["id"] in NO_FREE_PARAMETER and (row["eval_observations"] or 0) >= 300:
                path = "CONFIRMATORY"
            else:
                gates.append(f"development sample {n_dev} < 300")
        row["gates_failed"], row["path"] = gates, (path if not gates else None)
        rows.append(row)
    return rows


def select(rows: list) -> list:
    ok = [r for r in rows if not r["gates_failed"] and r["total"] is not None]
    ok.sort(key=lambda r: (-r["total"], r["hypothesis"]))
    return [r["hypothesis"] for r in ok[:MAX_SELECTED]]
