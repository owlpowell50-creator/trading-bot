"""
The challenge cycle (FB71.1): during an authorized research run, the Brain attacks its own strongest conclusions.

Selection: hypotheses READY FOR FORMAL TESTING (handed to BOT 3) and CHALLENGED ones whose evidence is MEASURED, plus
falsifications that other conclusions rely on. Each challenge is a registered test: its specification, including the
probability FB71 gave beforehand that the conclusion survives it, is committed to git before the code that runs it.
Those probabilities are scored against the outcomes in tools/fb71/calibration.py.

    python -m tools.fb71 challenge
"""
from __future__ import annotations

import hashlib
import json

CHALLENGES = {
    "X1": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Time stability: does the accrual spread hold in both halves of the sample?",
           "measure": "T3's sample split by fiscal year end: 2011-2016 and 2017-2024; in each half, the top-minus-bottom accrual quintile difference in median next-year change in net income / assets",
           "survives_if": "negative in both halves", "fails_if": "zero or positive in either half", "p_survive": 0.75},
    "X2": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Placebo: is the spread larger than shuffled accruals produce?",
           "measure": "accruals shuffled across companies within each fiscal year (200 shuffles, fixed seed 71); the actual top-minus-bottom difference against the shuffled distribution",
           "survives_if": "the actual difference is below the 5th percentile of the shuffled differences", "fails_if": "it is not", "p_survive": 0.90},
    "X3": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Confounder: is the accrual effect the asset-growth (investment) effect in disguise?",
           "why": "BOT 3's FB72 found the investment factor (low minus high asset growth) dominated related ideas; accruals and asset growth move together",
           "measure": "T3's sample split into asset-growth terciles (assets this year / last year); the top-minus-bottom accrual quintile difference within each tercile; also the correlation of accruals with asset growth",
           "survives_if": "negative in all three asset-growth terciles", "fails_if": "zero or positive in two or more terciles; NOT SUPPORTED if positive in exactly one", "p_survive": 0.65},
    "X4": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Sector neutrality: does the spread hold when accruals are ranked within each sector?",
           "measure": "accrual quintiles formed within GICS sector and fiscal year; pooled top-minus-bottom difference, and the same difference in each sector with at least 100 company-years",
           "survives_if": "pooled difference negative and negative in at least two thirds of those sectors", "fails_if": "pooled difference zero or positive", "p_survive": 0.70},
    "X5": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Alternative definition: accruals and the outcome scaled by average assets",
           "measure": "accruals = (net income - operating cash flow) / average of this and last year's assets; outcome scaled the same way",
           "survives_if": "top-minus-bottom difference negative", "fails_if": "zero or positive", "p_survive": 0.92},
    "X6": {"target": "H71-0003", "conclusion": "the cloud spenders' capex growth moves with semiconductor revenue growth in the same year (T4)",
           "name": "Confounder: does the link survive the business cycle?",
           "measure": "partial correlation of spenders' capex growth and semiconductor revenue growth (T4 series), controlling for the revenue growth of all other S&P 500 non-financial companies (constant composition, each pair of years)",
           "survives_if": "partial correlation at least 0.5", "fails_if": "below 0.3; NOT SUPPORTED between 0.3 and 0.5", "p_survive": 0.55},
    "X7": {"target": "H71-0003", "conclusion": "the cloud spenders' capex growth moves with semiconductor revenue growth in the same year (T4)",
           "name": "Leave one spender out: does any single spender carry the link?",
           "measure": "T4's same-year correlation recomputed five times, each without one of MSFT, AMZN, GOOGL, META, ORCL",
           "survives_if": "at least 0.5 in all five", "fails_if": "below 0.3 in any; NOT SUPPORTED otherwise", "p_survive": 0.60},
    "X8": {"target": "H71-0001", "conclusion": "restructuring recoveries are no larger than mean reversion (T7 falsified H71-0001)",
           "name": "Re-match: does the falsification hold when controls also match size?",
           "measure": "T7 repeated with each restructuring company-year matched to a control in the same sector and year, the same margin-shortfall quintile and the same asset-size tercile",
           "survives_if": "median treated-minus-control difference at most +0.5 percentage points (the falsification holds)", "fails_if": "above +0.5 points (the restructuring effect reappears)",
           "p_survive": 0.70},
    "X9": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "One-off items: does the accrual effect survive without company-years carrying a large one-off item?",
           "why": "added after FB71's forensic check of BOT 1's two KEEP ideas: SOLV's fiscal-2025 operating income holds a $1.55bn item outside gross profit, SG&A and R&D, "
                  "and EW's fiscal-2024 net income holds $2.78bn below continuing pre-tax income; such gains raise accruals and fall away the next year mechanically",
           "measure": "T3's sample without company-years whose formation year has an operating residual (operating income minus gross profit plus SG&A and R&D) or a below-the-line item "
                      "(net income minus pre-tax income plus tax) of at least 2% of assets; the top-minus-bottom accrual quintile difference",
           "survives_if": "the difference stays negative and at least half the size of T3's (-0.0293 on the full sample)", "fails_if": "zero or positive; NOT SUPPORTED if negative but under half the size",
           "p_survive": 0.75},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHALLENGES[cid], sort_keys=True).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ implementations
import random
from statistics import median

from . import evidence as E
from . import mechanisms as MT


def _accrual_rows():
    """T3's sample (unchanged rules), with asset growth, average-asset scaling and the sector added."""
    rows = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        es = E.ends(c)
        for i, e in enumerate(es[:-1]):
            n = es[i + 1]
            if e < "2011-01-01" or E.prior_end(c, n) != e:
                continue
            a, ni, ocf, ni1 = E.val(c, e, "assets"), E.val(c, e, "net_income"), E.val(c, e, "ocf"), E.val(c, n, "net_income")
            if not a or a < 1e9 or ni is None or ocf is None or ni1 is None:
                continue
            p = E.prior_end(c, e)
            a0 = E.val(c, p, "assets") if p else None
            a1 = E.val(c, n, "assets")
            rows.append({"cik": c["cik"], "sector": c.get("sector"), "end": e, "year": int(e[:4]), "acc": (ni - ocf) / a, "dni": (ni1 - ni) / a,
                         "ag": (a / a0 - 1) if a0 else None,
                         "acc_avg": (ni - ocf) / ((a + a0) / 2) if a0 else None, "dni_avg": (ni1 - ni) / ((a + a1) / 2) if a1 else None})
    return rows


def _spread(rows, key="acc", out="dni"):
    rs = sorted((r for r in rows if r.get(key) is not None and r.get(out) is not None), key=lambda r: r[key])
    q = len(rs) // 5
    if q < 10:
        return None, len(rs)
    return median(r[out] for r in rs[-q:]) - median(r[out] for r in rs[:q]), len(rs)


def x1():
    rows = _accrual_rows()
    a, na = _spread([r for r in rows if r["year"] <= 2016])
    b, nb = _spread([r for r in rows if r["year"] >= 2017])
    res = {"2011_2016": {"difference": a, "n": na}, "2017_2024": {"difference": b, "n": nb}}
    return res, "SURVIVES" if a < 0 and b < 0 else "FAILS"


def x2():
    rows = _accrual_rows()
    actual, n = _spread(rows)
    rng = random.Random(71)
    by = {}
    for r in rows:
        by.setdefault(r["year"], []).append(r)
    sims = []
    for _ in range(200):
        sh = []
        for yr, rs in by.items():
            accs = [r["acc"] for r in rs]
            rng.shuffle(accs)
            sh += [{"acc": a, "dni": r["dni"]} for a, r in zip(accs, rs)]
        sims.append(_spread(sh)[0])
    sims.sort()
    p5 = sims[int(0.05 * len(sims))]
    res = {"actual_difference": actual, "n": n, "placebo_5th_percentile": p5, "placebo_median": median(sims), "placebo_min": sims[0],
           "share_of_placebos_below_actual": sum(1 for s in sims if s <= actual) / len(sims)}
    return res, "SURVIVES" if actual < p5 else "FAILS"


def _corr(x, y):
    return MT.pearson(x, y)


def x3():
    rows = [r for r in _accrual_rows() if r["ag"] is not None]
    rs = sorted(rows, key=lambda r: r["ag"])
    t = len(rs) // 3
    terc = [rs[:t], rs[t:2 * t], rs[2 * t:]]
    diffs = [_spread(x)[0] for x in terc]
    res = {"n": len(rows), "corr_accruals_asset_growth": _corr([r["acc"] for r in rows], [r["ag"] for r in rows]),
           "terciles": [{"asset_growth_range": [round(x[0]["ag"], 3), round(x[-1]["ag"], 3)], "n": len(x), "difference": d} for x, d in zip(terc, diffs)],
           "negative_terciles": sum(1 for d in diffs if d is not None and d < 0)}
    neg = res["negative_terciles"]
    return res, "SURVIVES" if neg == 3 else ("FAILS" if neg <= 1 else "NOT SUPPORTED")


def x4():
    rows = _accrual_rows()
    groups = {}
    for r in rows:
        groups.setdefault((r["sector"], r["year"]), []).append(r)
    ranked = []
    for g, rs in groups.items():
        rs = sorted(rs, key=lambda r: r["acc"])
        n = len(rs)
        for i, r in enumerate(rs):
            ranked.append({**r, "q": min(4, int(5 * i / n))})
    top, bot = [r for r in ranked if r["q"] == 4], [r for r in ranked if r["q"] == 0]
    pooled = median(r["dni"] for r in top) - median(r["dni"] for r in bot)
    secs = {}
    for s in {r["sector"] for r in ranked}:
        rs = [r for r in ranked if r["sector"] == s]
        if len(rs) >= 100:
            t_, b_ = [r["dni"] for r in rs if r["q"] == 4], [r["dni"] for r in rs if r["q"] == 0]
            if t_ and b_:
                secs[s] = {"n": len(rs), "difference": median(t_) - median(b_)}
    neg = sum(1 for v in secs.values() if v["difference"] < 0)
    res = {"pooled_difference": pooled, "n": len(ranked), "sectors": secs, "sectors_negative": neg, "sectors_tested": len(secs)}
    return res, "SURVIVES" if pooled < 0 and neg >= (2 / 3) * len(secs) else ("FAILS" if pooled >= 0 else "NOT SUPPORTED")


def x5():
    d, n = _spread(_accrual_rows(), "acc_avg", "dni_avg")
    return {"difference": d, "n": n}, "SURVIVES" if d is not None and d < 0 else "FAILS"


def _t4_series(drop=None):
    cap = {}
    for t in MT.SPENDERS:
        if t == drop:
            continue
        c = E.company(t)
        if not c:
            raise ValueError(f"{t} missing")
        for e in E.ends(c):
            v = E.val(c, e, "capex")
            if v:
                cap.setdefault(int(e[:4]), {})[t] = v
    gc = {}
    for y in sorted(cap):
        both = [t for t in cap[y] if t in cap.get(y - 1, {})]
        if both:
            gc[y] = sum(cap[y][t] for t in both) / sum(cap[y - 1][t] for t in both) - 1
    base, _, _ = MT.t4()
    gr = {int(y): v for y, v in base["supplier_revenue_growth"].items()}
    ys = [y for y in sorted(gc) if y in gr]
    return ys, [gc[y] for y in ys], [gr[y] for y in ys]


def _rest_revenue_growth(exclude: set):
    rev = {}
    for c in E.companies():
        if not E.nonfinancial(c) or c["ticker"] in exclude or c.get("sub_industry") == "Semiconductors":
            continue
        for e in E.ends(c):
            v = E.val(c, e, "revenue")
            if v:
                rev.setdefault(int(e[:4]), {})[c["cik"]] = v
    g = {}
    for y in sorted(rev):
        both = [k for k in rev[y] if k in rev.get(y - 1, {})]
        if len(both) > 50:
            g[y] = sum(rev[y][k] for k in both) / sum(rev[y - 1][k] for k in both) - 1
    return g


def x6():
    ys, x, y = _t4_series()
    z0 = _rest_revenue_growth(set(MT.SPENDERS) | {"GOOG"})
    keep = [i for i, yr in enumerate(ys) if yr in z0]
    x, y, z = [x[i] for i in keep], [y[i] for i in keep], [z0[ys[i]] for i in keep]
    rxy, rxz, ryz = _corr(x, y), _corr(x, z), _corr(y, z)
    partial = (rxy - rxz * ryz) / (((1 - rxz ** 2) * (1 - ryz ** 2)) ** 0.5)
    res = {"years": [ys[i] for i in keep], "n": len(keep), "corr_capex_semis": rxy, "corr_capex_economy": rxz, "corr_semis_economy": ryz, "partial_corr": partial}
    return res, "SURVIVES" if partial >= 0.5 else ("FAILS" if partial < 0.3 else "NOT SUPPORTED")


def x7():
    out = {}
    for t in MT.SPENDERS:
        ys, x, y = _t4_series(drop=t)
        out[t] = _corr(x, y)
    lo = min(out.values())
    return {"without": out, "lowest": lo}, "SURVIVES" if lo >= 0.5 else ("FAILS" if lo < 0.3 else "NOT SUPPORTED")


def x8():
    cands = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        es = E.ends(c)
        om = {e: E.val(c, e, "operating_income") / E.val(c, e, "revenue") for e in es if E.val(c, e, "operating_income") is not None and E.val(c, e, "revenue")}
        for i, e in enumerate(es):
            if e < "2011-01-01" or i < 5 or i + 1 >= len(es) or e not in om:
                continue
            n = es[i + 1]
            if E.prior_end(c, n) != e or n not in om or (E.val(c, e, "revenue") or 0) < 1e9:
                continue
            hist = [om[x] for x in es[i - 5:i] if x in om]
            if len(hist) < 3:
                continue
            gap = om[e] - median(hist)
            if gap > -0.02:
                continue
            r0 = (E.val(c, e, "restructuring") or 0) / E.val(c, e, "revenue")
            r1 = (E.val(c, n, "restructuring") or 0) / E.val(c, n, "revenue")
            cands.append({"ticker": c["ticker"], "sector": c["sector"], "year": e[:4], "gap": gap, "du": (om[n] + r1) - (om[e] + r0), "charge": r0,
                          "assets": E.val(c, e, "assets") or 0})
    gs = sorted(x["gap"] for x in cands)
    sz = sorted(x["assets"] for x in cands)
    qcut = [gs[int(len(gs) * k / 5)] for k in range(1, 5)]
    tcut = [sz[int(len(sz) * k / 3)] for k in range(1, 3)]
    for x in cands:
        x["gq"] = sum(1 for q in qcut if x["gap"] >= q)
        x["st"] = sum(1 for q in tcut if x["assets"] >= q)
    treated = [x for x in cands if x["charge"] >= 0.015]
    pool = {}
    for x in cands:
        if x["charge"] < 0.005:
            pool.setdefault((x["sector"], x["year"], x["gq"], x["st"]), []).append(x)
    d = []
    for t in treated:
        p = pool.get((t["sector"], t["year"], t["gq"], t["st"]))
        if p:
            m = min(p, key=lambda x: abs(x["gap"] - t["gap"]))
            d.append(t["du"] - m["du"])
    res = {"treated": len(treated), "pairs": len(d), "median_difference": median(d) if d else None, "share_treated_better": sum(1 for x in d if x > 0) / len(d) if d else None}
    return res, ("SURVIVES" if d and res["median_difference"] <= 0.005 else "FAILS") if len(d) >= 30 else "INSUFFICIENT DATA"


def x9():
    rows = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        es = E.ends(c)
        for i, e in enumerate(es[:-1]):
            n = es[i + 1]
            if e < "2011-01-01" or E.prior_end(c, n) != e:
                continue
            a, ni, ocf, ni1 = E.val(c, e, "assets"), E.val(c, e, "net_income"), E.val(c, e, "ocf"), E.val(c, n, "net_income")
            if not a or a < 1e9 or ni is None or ocf is None or ni1 is None:
                continue
            o = E.oneoff(c, e)
            rows.append({"acc": (ni - ocf) / a, "dni": (ni1 - ni) / a, "oneoff": o["largest_share_of_assets"]})
    full, n_full = _spread(rows)
    clean = [r for r in rows if r["oneoff"] is not None and r["oneoff"] < 0.02]
    d, n = _spread(clean)
    flagged = [r for r in rows if r["oneoff"] is not None and r["oneoff"] >= 0.02]
    unknown = sum(1 for r in rows if r["oneoff"] is None)
    srt = sorted(rows, key=lambda r: r["acc"])
    q = len(srt) // 5
    res = {"full_difference": full, "n_full": n_full, "difference_without_one_offs": d, "n_clean": n, "flagged_company_years": len(flagged),
           "unmeasurable_company_years": unknown, "share_of_top_quintile_flagged": sum(1 for r in srt[-q:] if r["oneoff"] is not None and r["oneoff"] >= 0.02) / q,
           "share_of_bottom_quintile_flagged": sum(1 for r in srt[:q] if r["oneoff"] is not None and r["oneoff"] >= 0.02) / q}
    v = "SURVIVES" if d is not None and d <= -0.5 * 0.0293 else ("FAILS" if d is None or d >= 0 else "NOT SUPPORTED")
    return res, v


RUN = {"X9": x9, "X1": x1, "X2": x2, "X3": x3, "X4": x4, "X5": x5, "X6": x6, "X7": x7, "X8": x8}


def run(cid: str, registry=None) -> dict:
    spec = CHALLENGES[cid]
    if registry is not None and not any(e["type"] == "TEST_REGISTER" and e["key"] == cid and e["data"]["spec_hash"] == spec_hash(cid) for e in registry.events):
        registry.append("TEST_REGISTER", cid, {"spec_hash": spec_hash(cid), "spec": spec, "kind": "challenge"})
    res, verdict = RUN[cid]()
    out = {"test": cid, "target": spec["target"], "name": spec["name"], "verdict": verdict, "p_survive": spec["p_survive"], "result": res, "spec_hash": spec_hash(cid)}
    if registry is not None:
        registry.append("TEST_RESULT", cid, {"verdict": verdict, "result": res, "spec_hash": spec_hash(cid), "kind": "challenge", "p_survive": spec["p_survive"]})
    return out
