"""independent.py - the predecessor verdicts re-checked with separate code: tools/fb70/independent.py's first-filed
reader (its own concept lists and annual-form rules, not tools/factor_data.extract) on data.sec.gov companyfacts. For
every VERIFIED SUCCESSOR and DIFFERENT REPORTING ENTITY verdict, each overlap row is recomputed: the successor's earliest
annual value for that fiscal-year end and the predecessor's."""
from __future__ import annotations

from tools.fb70 import independent as IN

IN.CONCEPTS.setdefault("equity_total", ["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", "StockholdersEquity"])


def recheck(gaps: list) -> dict:
    out = []
    for g in gaps:
        if g.get("class") not in ("VERIFIED SUCCESSOR", "DIFFERENT REPORTING ENTITY") and not \
                (g.get("class") == "UNRESOLVED" and any(x.get("verdict") == "UNRESOLVED" for x in g.get("candidates") or [])):
            continue
        pc = g.get("predecessor") or next((x["cik"] for x in g.get("candidates") or []
                                           if x["verdict"] in ("DIFFERENT REPORTING ENTITY", "UNRESOLVED")), None)
        cand = next((x for x in g.get("candidates") or [] if x["cik"] == pc), None)
        if not cand:
            continue
        try:
            sc, pcf = IN.companyfacts(g["cik"]), IN.companyfacts(pc)
        except RuntimeError as e:
            out.append({"cik": g["cik"], "error": str(e)})
            continue
        rows = []
        for r in cand["rows"]:
            if r["label"] not in IN.CONCEPTS:
                continue
            s = IN.first_filed(sc, r["label"], r["end"], "9999-12-31")
            p = IN.first_filed(pcf, r["label"], r["end"], "9999-12-31")
            sv, pv = s.get("value"), p.get("value")
            eq = sv is not None and pv is not None and abs(sv - pv) <= 0.005 * max(abs(pv), 1.0)
            rows.append({"label": r["label"], "end": r["end"], "successor": sv, "predecessor": pv, "equal": eq,
                         "ours_equal": r["equal"], "agrees": eq == r["equal"] if sv is not None and pv is not None else None})
        labs = len({x["label"] for x in rows if x["equal"]})
        contra = sum(1 for x in rows if x["successor"] is not None and x["predecessor"] is not None and
                     abs(x["successor"] - x["predecessor"]) > 0.05 * max(abs(x["predecessor"]), 1.0))
        # the protocol's rule (amendment 1), written out again here rather than imported
        if labs >= 3:
            verdict = "VERIFIED SUCCESSOR"
        elif labs == 2:
            verdict = "VERIFIED SUCCESSOR" if not contra else "UNRESOLVED"
        else:
            verdict = "DIFFERENT REPORTING ENTITY" if contra else "NO OVERLAP"
        out.append({"cik": g["cik"], "company": g.get("company"), "predecessor": pc, "ours": g["class"], "independent": verdict,
                    "agree": verdict == g["class"], "rows": rows})
    return {"cases": out, "n": len(out), "agree": sum(1 for x in out if x.get("agree")),
            "method": "tools/fb70/independent.py first_filed on data.sec.gov companyfacts (separate code from factor_data.extract)"}
