"""
The red team (Phase 12): ten questions asked of every major conclusion before it is accepted, each answered from the
evidence with an objection, a response and whether the objection stays OPEN. One round only: an objection still open
after the response lowers the conclusion (the hypothesis becomes CHALLENGED), it does not start another round.
"""
from __future__ import annotations

QUESTIONS = ["What assumption is most important?", "Which source is weakest?", "What relevant information is missing?",
             "Is there a simpler explanation?", "Am I confusing correlation with causation?", "Is the finding already priced in?",
             "Could this be a data artifact?", "Could this be survivorship bias?", "Could this be hindsight bias?",
             "What observation would disprove the idea?"]


def review(h: dict, test: dict, registered_before_run: bool) -> dict:
    r, v = test["result"], test["verdict"]
    n = r.get("n") or r.get("years") or r.get("n_acquirers") or 0
    obj = []

    def add(q, objection, response, status, severity):
        obj.append({"question": q, "objection": objection, "response": response, "status": status, "severity": severity})

    add(QUESTIONS[0], f"the mechanism assumes: {h['economic_mechanism'][:180]}",
        f"tested only on fundamentals (registered test {test['test']}: {v}); the market reaction is untested", "OPEN" if v == "SUPPORTED" else "ANSWERED", "MEDIUM")
    add(QUESTIONS[1], "XBRL concept choice: a company can file the same item under different concepts across years",
        "first-filed values with concept priority lists; the accounting role counts concept switches in the sample", "ANSWERED", "LOW")
    miss = h.get("data_missing") or []
    add(QUESTIONS[2], "missing: " + ("; ".join(miss) if miss else "prices and expectations around each signal (held by BOT 3, not used here)"),
        "a data request goes to the owner of the data; nothing is estimated", "OPEN" if miss else "ANSWERED", "HIGH" if miss else "LOW")
    alt = h.get("alternative_explanations") or []
    add(QUESTIONS[3], f"simpler explanation: {alt[0] if alt else 'none named'}",
        "sector-relative measures remove sector-wide moves; mean reversion is NOT removed by the registered design", "OPEN" if alt else "ANSWERED",
        "HIGH" if alt and "mean" in alt[0].lower() else "MEDIUM")
    add(QUESTIONS[4], "an observational association across companies, no experiment", "stated as an association; a causal claim needs a design BOT 3 has not run",
        "OPEN", "MEDIUM")
    add(QUESTIONS[5], "a fundamental pattern can be fully reflected in prices already",
        "only a return test after costs can answer it: written into the BOT 3 handoff as a required control; FB71 makes no return claim",
        "DEFERRED TO FORMAL TEST", "HIGH" if v == "SUPPORTED" else "MEDIUM")
    add(QUESTIONS[6], f"sample {n}; zero tags, concept switches and restatements could create the pattern",
        "zero tags skipped, FD-691 shell years removed, first-filed values used", "ANSWERED" if n >= 30 else "OPEN", "LOW" if n >= 30 else "HIGH")
    add(QUESTIONS[7], "the universe is today's S&P 500: failed and shrunk companies are missing",
        "stated on every result; the formal test must use a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's): written into the handoff",
        "DEFERRED TO FORMAL TEST", "HIGH")
    add(QUESTIONS[8], "thresholds could have been chosen after seeing the data",
        "the sample, measure and support/falsify rule were registered and committed before the run" if registered_before_run else "not registered before the run",
        "ANSWERED" if registered_before_run else "OPEN", "LOW" if registered_before_run else "HIGH")
    add(QUESTIONS[9], f"disproof: {h['falsification_criteria'][:200]}", "the criterion is numeric and written before the test", "ANSWERED", "LOW")
    open_high = [o for o in obj if o["status"] == "OPEN" and o["severity"] == "HIGH"]
    return {"rounds": 1, "stop_rule": "one round; open objections are recorded, not argued further; objections only a return test can answer are DEFERRED TO FORMAL TEST and become required controls in the BOT 3 handoff", "objections": obj,
            "open": sum(1 for o in obj if o["status"] == "OPEN"), "open_high": len(open_high),
            "deferred": [o["question"] for o in obj if o["status"] == "DEFERRED TO FORMAL TEST"],
            "accept": not open_high}
