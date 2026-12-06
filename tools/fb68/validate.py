"""
Independent cross-check of FB68's metrics engine against BOT 3's sealed fundamental tables (FB63.1 and FB64 decisions):
for every case, the latest fiscal year's revenue, net income and operating cash flow, each computed by FB68's code from the
same snapshot and cutoff. Two codebases, one source: agreement is evidence both read the filings right; a disagreement is
listed with its explanation (a known defect) or left UNEXPLAINED.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from . import coverage as CV
from . import metrics as M

ROOT = M.ROOT
OUT = ROOT / "state" / "fb68" / "validation_vs_bot3.json"


def run() -> dict:
    defects = {(r["cik"], r["case"]): [d["kind"] for d in r["defects"]] for r in json.loads(CV.OUT.read_text())["rows"]}
    rows = []
    for s in CV.snapshots():
        if not s["case"]:
            continue
        base = ROOT / ("data/fb64/cases" if s["source"] == "FB64" else "data/fb631/cases") / s["case"]
        dp = base / "decision" / "decision.json"
        if not dp.exists():
            continue
        t = ((json.loads(dp.read_text())["decision"].get("fundamental_table") or {}).get("years") or [])
        if not t:
            rows.append({"case": s["case"], "symbol": s["symbol"], "result": "NO BOT 3 TABLE"})
            continue
        last = t[-1]
        with gzip.open(s["path"], "rt") as fh:
            S = M.Statements(json.load(fh), s["cutoff"])
        y = last["fiscal_year_end"]
        cmp = {}
        for mine, theirs in (("revenue", "revenue"), ("net_income", "net_income"), ("ocf", "ocf")):
            a = (S.get(mine, y) or {}).get("value")
            b = last.get(theirs)
            cmp[mine] = {"fb68": a, "bot3": b, "agree": (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= 0.5)}
        newer = [yy for yy in S.fiscal_years() if yy > y]
        res = "AGREE" if all(v["agree"] for v in cmp.values()) and not newer else "DIFFER"
        why = []
        if not cmp["revenue"]["agree"]:
            k = defects.get((s["cik"], s["case"]), [])
            why.append("ZERO_REVENUE_PICKED: BOT 3's table took the 0-valued concept; FB68 skips a zero when another concept has the figure"
                       if "ZERO_REVENUE_PICKED" in k else "revenue differs: UNEXPLAINED")
        if newer:
            k = defects.get((s["cik"], s["case"]), [])
            why.append(f"FB68 finds newer fiscal years {newer}: " + ("STALE_REVENUE in BOT 3's map (a revenue concept it lacks)" if "STALE_REVENUE" in k
                                                                    else "NO_REVENUE_REPORTED: the newer years have no revenue concept (pre-revenue)" if "NO_REVENUE_REPORTED" in k
                                                                    else "UNEXPLAINED"))
        if not cmp["net_income"]["agree"] or not cmp["ocf"]["agree"]:
            why.append("net income or cash flow differs: UNEXPLAINED")
        rows.append({"case": s["case"], "symbol": s["symbol"], "fiscal_year": y, "result": res, "compare": cmp, "why": why})
    res = {"version": "fb68-validate-1", "cases": len(rows), "agree": sum(r["result"] == "AGREE" for r in rows),
           "differ": sum(r["result"] == "DIFFER" for r in rows), "no_table": sum(r["result"] == "NO BOT 3 TABLE" for r in rows),
           "unexplained": [r["case"] for r in rows if any("UNEXPLAINED" in w for w in r.get("why", []))], "rows": rows}
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res
