"""
Multi-perspective reasoning (Phase 5): eight roles, each a separate procedure with its own evidence requirement.

HONEST LABEL: this is scripted role-based analysis. Every role is deterministic code written by one author and run in
one process; no independent model was called and no agent "argued". What makes the roles different is the evidence
each must gather and the question each must answer, and the director's rule never forces a consensus: disagreements
are kept in the record.
"""
from __future__ import annotations

from statistics import median

from . import evidence as E
from . import mechanisms as MT

LABEL = "scripted role-based analysis (deterministic code, one author, no independent model calls)"

REQUIREMENTS = {
    "bull": "the strongest evidence FOR the mechanism: the registered test's supporting measures and concrete company examples with filings",
    "bear": "the strongest evidence AGAINST: weak margins of support, counter-examples, measures near the no-effect line",
    "economist": "the broader mechanism: the macro path in the test window (FRED series) and sector sensitivities (PROJECT TITAN)",
    "accounting": "whether the numbers mean what they seem: concept switches inside the sample, restatements (first-filed vs latest), shell years removed (FD-691)",
    "market_structure": "whether a signal could be traded: when it is known (10-K filing date), universe liquidity, costs, capacity",
    "risk": "downside: concentration of the sample by sector, dependence on one regime, crowding, how a wrong signal would hurt",
    "skeptic": "whether the evidence supports the conclusion at all: sample size, survivorship, look-ahead, correlation vs cause, multiple tests",
    "director": "a synthesis that keeps the disagreements and decides the next research step",
}


def _sample_rows(tid: str):
    """Rebuild the test's sample once to let the accounting and risk roles inspect it."""
    out = []
    if tid in ("T1", "T3", "T5"):
        for c in E.companies():
            if not E.nonfinancial(c):
                continue
            for e in E.ends(c):
                if e >= "2011-01-01":
                    out.append((c, e))
    elif tid in ("T2",):
        for c in E.companies():
            if E.nonfinancial(c):
                out += [(c, e) for e in E.ends(c) if e[:4] in ("2021", "2023")]
    elif tid == "T4":
        out = [(c, e) for c in E.companies() if c.get("sub_industry") == "Semiconductors" or c["ticker"] in MT.SPENDERS for e in E.ends(c)]
    return out


def bull(h, t):
    r = t["result"]
    claims = [f"registered test {t['test']} verdict {t['verdict']}"]
    for k, v in r.items():
        if isinstance(v, float) and any(w in k for w in ("excess", "share", "corr", "spearman", "median")):
            claims.append(f"{k.replace('_', ' ')} = {v:+.3f}")
    pos = "for" if t["verdict"] == "SUPPORTED" else "weakly for" if t["verdict"] == "NOT SUPPORTED" else "cannot argue for"
    return {"position": pos, "claims": claims[:5], "evidence": t["evidence"][:4]}


def bear(h, t):
    r, claims = t["result"], []
    if t["verdict"] in ("FALSIFIED",):
        claims.append(f"the registered falsification rule was met: {h['falsification_criteria'][:160]}")
    for k, v in r.items():
        if isinstance(v, float) and "share" in k and v < 0.6:
            claims.append(f"{k.replace('_', ' ')} only {v:.0%}: close to a coin flip")
        if isinstance(v, float) and ("corr" in k or k == "spearman") and abs(v) < 0.3:
            claims.append(f"{k.replace('_', ' ')} {v:+.2f}: weak")
    n = r.get("n") or r.get("years") or r.get("n_acquirers")
    if n is not None and n < 30:
        claims.append(f"small sample ({n})")
    claims += [f"alternative explanation: {a}" for a in h["alternative_explanations"][:2]]
    return {"position": "against" if t["verdict"] in ("FALSIFIED",) or len(claims) > 2 else "mild doubts", "claims": claims[:6], "evidence": []}


def economist(h, t):
    claims = []
    rates = E.series("T10Y3M")
    if rates:
        lo = min(rates, key=lambda x: x[1] if x[1] is not None else 9)
        hi = max(rates, key=lambda x: x[1] if x[1] is not None else -9)
        claims.append(f"the 10-year minus 3-month spread ranged {lo[1]:+.2f} pp ({lo[0]}) to {hi[1]:+.2f} pp ({hi[0]}) in the data: the test window spans one zero-rate era and one rate shock")
    rows = (E.network().get("sensitivity") or {}).get("rows", [])
    kept = [r for r in rows if r.get("kept")]
    claims.append(f"PROJECT TITAN found {len(kept)} sector-factor sensitivities stable in both windows (of {len(rows)} tried): " + "; ".join(f"{r['sector']} ~ {r['factor']}" for r in kept[:5]))
    claims.append(f"mechanism: {h['economic_mechanism']}")
    return {"position": "mechanism plausible; regime-dependent", "claims": claims, "evidence": []}


def accounting(h, t):
    rows = _sample_rows(t["test"])
    switches = restated = total = 0
    for c, e in rows[:6000]:
        p = E.prior_end(c, e)
        for f in ("revenue", "operating_income", "net_income", "ocf"):
            a, b = E.fact(c, e, f), E.fact(c, p, f) if p else None
            if a:
                total += 1
                if b and a["c"] != b["c"]:
                    switches += 1
                if a.get("lv") is not None and a["v"] and abs(a["lv"] / a["v"] - 1) > 0.02:
                    restated += 1
    fd = sum(len(c.get("fd691_dropped") or []) for c in E.companies())
    claims = [f"{switches} of {total} values in the sample changed XBRL concept from the prior year (a definition change can masquerade as a trend)",
              f"{restated} of {total} values were later restated by more than 2% (the test uses first-filed values, so restatements do not leak)",
              f"{fd} fiscal years of former SPAC shells were removed under BOT 1's FD-691"]
    worry = total and (switches / total > 0.05 or restated / total > 0.10)
    return {"position": "material accounting noise" if worry else "accounting noise small", "claims": claims, "evidence": [],
            "measures": {"concept_switches": switches, "restated": restated, "values": total, "fd691_years_removed": fd}}


def market_structure(h, t):
    claims = ["the signal is known only when the 10-K is filed (EDGAR acceptance time), weeks after the fiscal year ends; a test must start then",
              "universe: S&P 500 large caps (liquid); FB63.1's execution model charges 10 basis points per trade and fills gaps at the open",
              "capacity is not a constraint at research scale; crowding is unknown (no positioning data)"]
    if "expect" in h["mechanism_key"]:
        claims.append("event-window reactions need intraday or daily prices around the report, which only BOT 3's licensed pipeline holds")
    return {"position": "tradable in principle; timing must follow filing dates", "claims": claims, "evidence": []}


def risk(h, t):
    rows = _sample_rows(t["test"])
    by = {}
    for c, e in rows:
        by[c["sector"]] = by.get(c["sector"], 0) + 1
    top = sorted(by.items(), key=lambda x: -x[1])[:3]
    tot = sum(by.values()) or 1
    claims = [f"sample concentration: {', '.join(f'{s} {n / tot:.0%}' for s, n in top)}",
              "regime: most observations are from 2011-2021 low rates; a 2022-style shock is a small part",
              "a wrong signal fails quietly: a fundamental premise can hold while prices already reflect it (no expectations data)"]
    return {"position": "risks named", "claims": claims, "evidence": []}


def debate(h: dict, test_result: dict, redteam_result: dict) -> dict:
    """Run every role on one hypothesis; the director decides the next step without erasing disagreement."""
    out = {"label": LABEL, "requirements": REQUIREMENTS}
    roles = {"bull": bull(h, test_result), "bear": bear(h, test_result), "economist": economist(h, test_result),
             "accounting": accounting(h, test_result), "market_structure": market_structure(h, test_result), "risk": risk(h, test_result)}
    open_high = [o for o in redteam_result["objections"] if o["severity"] == "HIGH" and o["status"] == "OPEN"]
    roles["skeptic"] = {"position": f"{len(open_high)} high-severity objections still open after one round",
                        "claims": [f"{o['question']}: {o['objection']}" for o in redteam_result["objections"] if o["status"] == "OPEN"][:6], "evidence": []}
    v = test_result["verdict"]
    missing = h.get("data_missing") or []
    if v == "FALSIFIED":
        decision, status = "the premise failed its registered test: record the falsification and keep the idea from being re-proposed", "FALSIFIED"
    elif v == "DESCRIPTIVE ONLY" or (missing and v != "SUPPORTED"):
        decision, status = "not ready: the evidence the mechanism needs is not in an allowed source; file a data request", "EVIDENCE INCOMPLETE"
    elif v == "NOT SUPPORTED":
        decision, status = "the premise is not supported on the registered rule; challenge it and look for the missing variable", "CHALLENGED"
    elif open_high:
        decision, status = "supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test", "CHALLENGED"
    else:
        decision, status = "supported on fundamentals with no high-severity objection open: hand to BOT 3 for a formal strategy test (not approved, not validated)", "READY FOR FORMAL TESTING"
    disagreements = [f"{a} ({roles[a]['position']}) vs {b} ({roles[b]['position']})" for a, b in (("bull", "bear"), ("economist", "skeptic"), ("market_structure", "risk"))]
    roles["director"] = {"position": decision, "claims": [f"status: {status}"], "disagreements_kept": disagreements, "evidence": []}
    out.update({"roles": roles, "decision": decision, "status": status})
    return out
