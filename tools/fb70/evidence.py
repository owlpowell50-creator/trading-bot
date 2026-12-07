"""evidence.py - the seven evidence classes (Phase 6) and the rules a claim must pass before it enters a research
candidate. Every item names its source and the moment it became available; the checks below refuse what the system
could not have known at the candidate's cutoff."""
from __future__ import annotations

CLASSES = ["VERIFIED FINANCIAL FACT", "VERIFIED MARKET OBSERVATION", "PUBLISHED FORECAST", "MODEL ESTIMATE",
           "CAUSAL HYPOTHESIS", "SPECULATIVE INTERPRETATION", "MISSING EVIDENCE"]
NEEDS_SOURCE = {"VERIFIED FINANCIAL FACT", "VERIFIED MARKET OBSERVATION", "PUBLISHED FORECAST", "MODEL ESTIMATE"}
# strength used by the prioritizer (0-3); hypotheses and interpretations add no evidence by themselves
STRENGTH = {"VERIFIED FINANCIAL FACT": 3, "VERIFIED MARKET OBSERVATION": 3, "PUBLISHED FORECAST": 2, "MODEL ESTIMATE": 1,
            "CAUSAL HYPOTHESIS": 0, "SPECULATIVE INTERPRETATION": 0, "MISSING EVIDENCE": 0}


def item(cls: str, claim: str, source: str = None, available_at: str = None, value=None, **extra) -> dict:
    assert cls in CLASSES, cls
    x = {"class": cls, "claim": claim, "source": source, "available_at": available_at}
    if value is not None:
        x["value"] = value
    x.update({k: v for k, v in extra.items() if v is not None})
    return x


def problems(x: dict, cutoff: str) -> list:
    """Why an evidence item cannot be used at `cutoff` (ISO date or datetime); empty when it can."""
    out = []
    cls = x.get("class")
    if cls not in CLASSES:
        return [f"unknown evidence class {cls!r}"]
    if cls in NEEDS_SOURCE:
        if not x.get("source"):
            out.append("no source")
        if not x.get("available_at"):
            out.append("no availability time")
        elif str(x["available_at"])[:10] >= str(cutoff)[:10] and not x.get("same_day_ok"):
            out.append(f"available {str(x['available_at'])[:10]}, not before the cutoff {str(cutoff)[:10]} (look-ahead)")
    if cls == "PUBLISHED FORECAST":
        rel = x.get("event_at")
        if rel and x.get("available_at") and str(x["available_at"]) >= str(rel):
            out.append("published at or after the event it forecasts: a post-release estimate is not pre-event "
                       "information")
    if cls == "VERIFIED FINANCIAL FACT" and x.get("revised_after"):
        out.append("a value revised after the cutoff cannot stand for what was known")
    if cls == "MISSING EVIDENCE" and x.get("value") is not None:
        out.append("missing evidence carries a value (a gap must stay a gap)")
    return out


def check(items: list, cutoff: str) -> dict:
    bad = [{"claim": x.get("claim"), "problems": p} for x in items for p in [problems(x, cutoff)] if p]
    return {"ok": not bad, "refused": bad,
            "counts": {c: sum(1 for x in items if x.get("class") == c) for c in CLASSES}}


def strength(items: list) -> int:
    """0-3: the best verified support; a candidate resting on hypotheses alone scores 0."""
    usable = [STRENGTH.get(x.get("class"), 0) for x in items]
    n3 = sum(1 for s in usable if s == 3)
    if n3 >= 3:
        return 3
    if n3 >= 1:
        return 2
    return 1 if any(usable) else 0
