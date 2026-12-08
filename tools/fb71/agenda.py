"""
Research questions the Brain raises itself, and the order it works on them (Phases 2, 7).

intake() scans the allowed sources for things worth investigating, without being given a company:
  * open contradictions in FB68's research (critical)
  * margin jumps that coincide with a change of XBRL cost concept: "verify that the margin expansion isn't an accounting
    classification issue" before anything else (critical)
  * large restatements (first-filed vs latest presentation) (critical)
  * earnings far ahead of cash (net income up, operating cash flow down)
  * strong reported growth with a falling share price (expectations)
  * strategy mechanisms in tools/fb71/ideas.py not yet researched, and follow-up tests the red team asked for
score() rates each item on ten transparent criteria (0-3 each); critical items (contradictions, data defects, accounting
checks) come before speculative ideas whatever their score. approve() admits an item only if policy.py allows every
source and action it needs; anything else is NEEDS PERMISSION.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import evidence as E
from . import ideas as I
from . import mechanisms as MT
from . import policy

ROOT = Path(__file__).resolve().parents[2]
CRITERIA = ["analytical_value", "evidence_quality", "missing_evidence_importance", "falsifiability", "novelty", "economic_plausibility",
            "data_accessibility", "financial_significance", "research_cost", "misleading_risk"]
TIER = {"contradiction": 0, "accounting_check": 0, "restatement": 0, "followup_test": 1, "earnings_quality": 1, "expectations": 2, "mechanism": 2, "analogy": 2, "owner_question": 1, "bot1_package": 0, "correction": 0, "identity_gap": 0, "bot1_ideas": 1, "challenge": 0, "causal": 1, "fb72_review": 1, "fb72_followup": 0}


def _mcap_rank():
    v = E.valuation()["rows"]
    return v


def intake(limit_per_kind: int = 6) -> list:
    items = []
    ct = json.loads((ROOT / "state" / "fb68" / "contradictions.json").read_text()) if (ROOT / "state" / "fb68" / "contradictions.json").exists() else {}
    for r in (ct.get("rows") or ct.get("contradictions") or []):
        if r.get("status", "").upper().startswith("OPEN") or r.get("resolved") is False:
            items.append({"kind": "contradiction", "key": f"contradiction:{r.get('id') or r.get('check')}:{str(r.get('subject') or r.get('company') or '')[:40]}",
                          "question": f"Resolve the FB68 contradiction: {str(r.get('detail') or r.get('what') or r)[:220]}", "source": "state/fb68/contradictions.json",
                          "needs": ["read state/fb68/*"], "owner": r.get("owner")})
    # margin jumps with a cost-concept switch, restatements, earnings ahead of cash
    acc, rst, eq = [], [], []
    for c in E.companies():
        e = E.latest_end(c)
        p = E.prior_end(c, e) if e else None
        if not p:
            continue
        rev, revp = E.val(c, e, "revenue"), E.val(c, p, "revenue")
        if rev and revp and rev > 1e9:
            gp, gpp = E.fact(c, e, "gross_profit"), E.fact(c, p, "gross_profit")
            cr, crp = E.fact(c, e, "cost_of_revenue"), E.fact(c, p, "cost_of_revenue")
            m = (gp["v"] / rev) if gp else ((rev - cr["v"]) / rev if cr else None)
            mp = (gpp["v"] / revp) if gpp else ((revp - crp["v"]) / revp if crp else None)
            switched = (cr and crp and cr["c"] != crp["c"]) or (bool(gp) != bool(gpp))
            if m is not None and mp is not None and m - mp > 0.05 and switched:
                acc.append((m - mp, c, e, p))
        for f in ("revenue", "net_income"):
            x = E.fact(c, p, f)
            if x and x["v"] and x.get("lv") is not None and abs(x["lv"] / x["v"] - 1) > 0.05 and abs(x["v"]) > 5e8:
                rst.append((abs(x["lv"] / x["v"] - 1), c, p, f))
        gn, _ = E.growth(c, e, "net_income")
        go, _ = E.growth(c, e, "ocf")
        if gn is not None and go is not None and gn > 0.25 and go < -0.25 and (E.val(c, e, "net_income") or 0) > 5e8:
            eq.append((gn - go, c, e))
    for d, c, e, p in sorted(acc, key=lambda x: -x[0])[:3]:
        items.append({"kind": "accounting_check", "key": f"acct:{c['ticker']}:{e}", "company": c["ticker"], "cik": c["cik"], "end": e, "prior": p,
                      "question": f"{c['ticker']}'s gross margin rose {d * 100:.1f} points in the fiscal year ended {e} while its cost line changed XBRL concept: is the expansion real or a classification change?",
                      "source": "state/fb71/panel.json.gz", "needs": ["read state/fb71/panel.json.gz"]})
    for d, c, p, f in sorted(rst, key=lambda x: -x[0])[:3]:
        items.append({"kind": "restatement", "key": f"restate:{c['ticker']}:{p}:{f}", "company": c["ticker"], "cik": c["cik"], "end": p, "field": f,
                      "question": f"{c['ticker']}'s {f.replace('_', ' ')} for the year ended {p} was later presented {d:.0%} differently from its first filing: restatement, discontinued operations or a definition change?",
                      "source": "state/fb71/panel.json.gz", "needs": ["read state/fb71/panel.json.gz"]})
    eq = [x for x in eq if E.nonfinancial(x[1])]
    for d, c, e in sorted(eq, key=lambda x: -x[0])[:3]:
        items.append({"kind": "earnings_quality", "key": f"eq:{c['ticker']}:{e}", "company": c["ticker"], "cik": c["cik"], "end": e,
                      "question": f"{c['ticker']}'s net income rose while operating cash flow fell sharply in the year ended {e}: temporary working capital, one-off gains, or weaker earnings quality?",
                      "source": "state/fb71/panel.json.gz", "needs": ["read state/fb71/panel.json.gz"]})
    nodata = [c for c in E.companies() if not E.ends(c)]
    if nodata:
        items.append({"kind": "identity_gap", "key": "identity-v2:" + ",".join(sorted(c["ticker"] for c in nodata)), "companies": [[c["ticker"], c["cik"], c.get("name")] for c in nodata],
                      "question": f"{len(nodata)} S&P 500 members have no 10-K under the CIK the universe lists ({', '.join(c['ticker'] for c in nodata)}): identity change, new spin-off, or a wrong map?",
                      "source": "state/fb71/panel.json.gz", "needs": ["read state/fb71/panel.json.gz"]})
    for m in [m for m in I.MECHS if not m.get("origin")]:  # mechanisms born in an investigation are reached through it
        items.append({"kind": "expectations" if m["test"] == "T6" else "mechanism", "key": f"mech:{m['key']}", "mechanism": m["key"], "test": m["test"],
                      "question": f"Is there evidence for the mechanism '{m['title']}', and could it become a testable strategy?",
                      "source": "tools/fb71/ideas.py MECHS + registered test " + m["test"], "needs": ["read state/fb71/panel.json.gz"] + (["read state/titan/stock_stats.json"] if m["test"] == "T6" else [])})
    return items


def score(it: dict, done_keys: set = frozenset()) -> dict:
    k = it["kind"]
    s = {"analytical_value": 3 if k in ("contradiction", "accounting_check", "followup_test", "bot1_package", "correction") else 2,
         "evidence_quality": 3 if k in ("accounting_check", "restatement", "followup_test") else 2,
         "missing_evidence_importance": 3 if k in ("contradiction", "accounting_check", "restatement") else 2 if k == "followup_test" else 1,
         "falsifiability": 3 if k in ("mechanism", "followup_test", "accounting_check", "restatement") else 1 if k == "expectations" else 2,
         "novelty": 1 if it.get("key") in done_keys else 2 if k != "mechanism" else (1 if it.get("mechanism") == "accrual_reversal" else 3),
         "economic_plausibility": 2 if k != "mechanism" else 3,
         "data_accessibility": 3 if k != "expectations" else 1,
         "financial_significance": 2 if k in ("earnings_quality", "restatement") else 3,
         "research_cost": 3 if k in ("accounting_check", "restatement", "contradiction") else 2,
         "misleading_risk": 3 if k in ("accounting_check", "restatement", "contradiction", "followup_test", "identity_gap", "correction", "challenge") else 1 if k == "expectations" else 2}
    why = {"tier": f"{TIER[k]} ({'critical: contradictions and data defects come first' if TIER[k] == 0 else 'follow-up' if TIER[k] == 1 else 'speculative idea'})"}
    return {"tier": TIER[k], "score": sum(s.values()), "criteria": s, "why": why}


def approve(it: dict) -> str:
    for need in it.get("needs", []):
        act, _, path = need.partition(" ")
        try:
            policy.guard(act, str(ROOT / path.rstrip("*")) if "*" not in path else str(ROOT / path.replace("*", "x")))
        except PermissionError:
            return "NEEDS PERMISSION"
    return "APPROVED"


def ranked(items: list, done_keys: set = frozenset()) -> list:
    out = []
    for it in items:
        sc = score(it, done_keys)
        out.append({**it, **sc, "approval": approve(it)})
    return sorted(out, key=lambda x: (x["tier"], -x["score"], x["key"]))[:policy.BUDGETS["max_queue_items"]]
