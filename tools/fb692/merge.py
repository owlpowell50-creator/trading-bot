"""merge.py - FB40 v2.2: FB69.1's v2.1 with each VERIFIED SUCCESSOR's predecessor merged in (FB692-PROTOCOL-1 MERGE),
built with FB69.1's own build (imported, unchanged); the truncation test; the changes against v2.1."""
from __future__ import annotations

from tools.fb691 import build as B
from tools.fb691 import secdata as SD


def merge_lists(succ: dict, pred: dict) -> dict:
    """Per label and fiscal-year end the earliest filing wins (a successor's comparatives never replace what the
    predecessor filed first)."""
    out = {}
    for lab in set(succ or {}) | set(pred or {}):
        by = {}
        for r in list((pred or {}).get(lab) or []) + list((succ or {}).get(lab) or []):
            k = r[0]
            if k not in by or r[2] < by[k][2]:
                by[k] = list(r)
        out[lab] = sorted(by.values(), key=lambda r: (r[0], r[2]))
    return {k: v for k, v in out.items() if v}


def merge_info(si: dict, pi: dict) -> dict:
    ops = [p.get("op") for x in (si, pi) for p in (x or {}).get("periods") or [] if p.get("op")]
    return {"kind": "continuous", "periods": [{"from": "0000", "frm": None, "op": min(ops) if ops else None}],
            "merged_predecessor": True}


def _flat(f):
    return B.facts_at(f, "9999-12-31") if isinstance(f, list) else (f or {})


def data_for(D: dict, chains: dict, preds: dict, month: str = None) -> dict:
    """The build's data (facts, facts_v1, info) for v2.1 (chains={}) or v2.2; `month`: as known at that truncation
    cutoff (FB69.1's truncated derivations for successors, the predecessor's own for predecessors)."""
    filers = D["filers"]
    cut = SD.cutoffs()[month] if month else None
    T = (D.get("trunc") or {}).get(month) or {}
    facts, f1, info = {}, {}, {}
    for c in filers:
        r = filers[c]
        full21 = r.get("v21") if r.get("v21") is not None else r["v2"]
        if month is None:
            facts[c], f1[c], info[c] = full21, r["v1"], r["info"]
        else:
            t = T.get(c) or {}
            facts[c] = t["v21"] if "v21" in t else SD._cut(B.facts_at(full21, cut), cut)       # noqa: SLF001
            f1[c] = SD._cut(r["v1"], cut)                                                       # noqa: SLF001
            info[c] = t.get("info") or r["info"]
    for c, pc in chains.items():
        p = preds.get(pc)
        if not p or c not in filers:
            continue
        pr = p["rec"]
        if month is None:
            pf, p1, pi = pr.get("v21") if pr.get("v21") is not None else pr["v2"], pr["v1"], pr["info"]
        else:
            pt = (p.get("trunc") or {}).get(month) or {}
            base = pr.get("v21") if pr.get("v21") is not None else pr["v2"]
            pf = pt["v21"] if "v21" in pt else SD._cut(B.facts_at(base, cut), cut)            # noqa: SLF001
            p1, pi = SD._cut(pr["v1"], cut), pt.get("info") or pr["info"]                       # noqa: SLF001
        if isinstance(facts[c], list) or isinstance(pf, list):
            continue                               # identity periods on either side: not merged (protocol)
        facts[c] = merge_lists(facts[c], pf)
        f1[c] = merge_lists(f1[c], p1)
        info[c] = merge_info(info[c], pi)
    return {"facts": facts, "facts_v1": f1, "info": info}


def changes(a: dict, b: dict, own: set) -> dict:
    """Universe and top-quintile changes from selection a to b per month; own = the merged successors."""
    out, tot = {}, {"universe_in": 0, "universe_out": 0, "top_changes": {}}
    for m in sorted(set(a) & set(b)):
        ua, ub = set(a[m]["U"]), set(b[m]["U"])
        row = {"universe_in": sorted(ub - ua), "universe_out": sorted(ua - ub)}
        tot["universe_in"] += len(ub - ua)
        tot["universe_out"] += len(ua - ub)
        for comp, ta in (a[m].get("top") or {}).items():
            tb = set((b[m].get("top") or {}).get(comp) or [])
            ta = set(ta or [])
            if ta != tb:
                ins, outs = sorted(tb - ta), sorted(ta - tb)
                row.setdefault("top", {})[comp] = {"in": ins, "out": outs,
                                                   "own": sorted({str(x) for x in ins + outs} & own),
                                                   "displaced": sorted({str(x) for x in ins + outs} - own)}
                tot["top_changes"][comp] = tot["top_changes"].get(comp, 0) + len(ins)
        if row["universe_in"] or row["universe_out"] or row.get("top"):
            out[m] = row
    return {"months": out, "totals": tot}
