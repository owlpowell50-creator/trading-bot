"""
Fundamental mechanism tests (Phases 4, 7, 12): the premise of a strategy idea is tested on company fundamentals before
anyone tests a trading rule. A premise that fails here saves BOT 3 a backtest; one that holds goes to BOT 3 as a
handoff, still unvalidated as a strategy.

Each test is REGISTERED before it runs: its sample rule, measure and the result that would support or falsify it are
fixed in TESTS below and written to the registry (TEST_REGISTER, with the hash of the spec) before the data is read.
Values are the 10-K figures AS FIRST FILED (state/fb71/panel.json.gz). Every test inherits two stated biases: the
universe is today's S&P 500 (survivorship) and SEC XBRL starts around 2009.

    from tools.fb71 import mechanisms as MT; MT.run("T1")
"""
from __future__ import annotations

import hashlib
import json
from statistics import mean, median

from . import evidence as E

TESTS = {
    "T1": {"name": "Temporary expenses: do margins recover after a restructuring year, and is the recovery more than the charge going away?",
           "premise": "investors who treat restructuring charges as permanent are too pessimistic, because margins recover once the charge stops",
           "sample": "non-financial company-years from fiscal 2011 with revenue of at least $1bn and restructuring charges of at least 1.5% of revenue, with the next fiscal year reported",
           "measure": "change in operating margin from year t to t+1, minus the median change of same-sector companies without a charge of 1.5% that year; and the same for the margin with the charge added back (underlying)",
           "support": "median excess change in reported margin above 0 AND median excess change in underlying margin above 0",
           "falsify": "median excess change in underlying margin at or below 0 (any recovery is only the charge disappearing)"},
    "T2": {"name": "Financing structure: did companies with more short-term debt see faster interest-expense growth when rates rose (fiscal 2021 to 2023)?",
           "premise": "companies differ in rate sensitivity because of how their debt is financed; short-term and maturing debt reprices first",
           "sample": "non-financial companies with interest expense (or interest paid) and debt reported for fiscal years ending in 2021 and 2023, interest of at least $10m in 2021",
           "measure": "Spearman rank correlation between the 2021 short-term debt share (current portion + short-term borrowings over total debt) and interest growth 2021 to 2023; median growth by tercile of share",
           "support": "rank correlation above 0.10 AND top-tercile median growth above bottom-tercile median growth",
           "falsify": "rank correlation at or below 0"},
    "T3": {"name": "Cash conversion: do earnings built on accruals (net income well above operating cash flow) grow less the next year?",
           "premise": "operating cash flow carries information that earnings growth misses; accrual-heavy earnings tend to reverse",
           "sample": "non-financial company-years from fiscal 2011 with total assets of at least $1bn and the next fiscal year reported",
           "measure": "accruals = (net income - operating cash flow) / total assets; next-year change in net income / total assets, by accrual quintile",
           "support": "median next-year change in the highest-accrual quintile below that of the lowest-accrual quintile",
           "falsify": "median next-year change in the highest-accrual quintile at or above the lowest quintile's",
           "prior_art": "Sloan (1996), The Accounting Review, 'Do stock prices fully reflect information in accruals and cash flows about future earnings?': a replication on recent data, not an original idea"},
    "T4": {"name": "Industry capital expenditure: does the big cloud spenders' capex growth line up with semiconductor revenue growth?",
           "premise": "a customer industry's capex is a supplier industry's revenue; capex plans could identify suppliers with improving demand",
           "sample": "calendar years 2012-2025; spenders = MSFT, AMZN, GOOGL, META, ORCL (capex summed by fiscal year end's calendar year); suppliers = S&P 500 members in the Semiconductors sub-industry (revenue summed)",
           "measure": "Pearson correlation of yearly growth rates, same year and supplier one year later",
           "support": "same-year or one-year-lagged correlation above 0.5",
           "falsify": "both correlations at or below 0.2"},
    "T5": {"name": "Capital allocation: do companies that spend more than half their operating cash flow on acquisitions see lower returns on assets two years later than their sector?",
           "premise": "large acquisitions are often paid at prices that lower returns; a change in capital allocation signals a change in future returns",
           "sample": "non-financial company-years from fiscal 2011 with operating cash flow above 0, total assets of at least $1bn and fiscal year t+2 reported",
           "measure": "change in return on assets (net income / total assets) from t to t+2 minus the same-sector median change; acquirers (acquisitions > 50% of operating cash flow in t) vs the rest",
           "support": "acquirers' median excess change below the rest's AND below 0",
           "falsify": "acquirers' median excess change at or above the rest's"},
    "T7": {"name": "Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge?",
           "premise": "the T1 recovery is more than ordinary mean reversion of a low margin",
           "sample": "non-financial company-years from fiscal 2011, revenue of at least $1bn, next year reported, operating margin at least 2 points below the company's own median of the prior five years; split by restructuring charges of at least 1.5% of revenue (treated) or under 0.5% (controls), matched within sector and fiscal year by the size of the shortfall (nearest control)",
           "measure": "next-year change in UNDERLYING operating margin (charge added back), treated minus matched control",
           "support": "median treated-minus-control difference above 0 with at least 50 matched pairs",
           "falsify": "median difference at or below 0 (the recovery is mean reversion, not the end of the charge)"},
    "T8": {"name": "Follow-up to T3 (red team: mean reversion of profit levels): does the accrual effect survive inside profitability bands?",
           "premise": "high accruals predict weaker earnings changes even among companies with the same return on assets",
           "sample": "the T3 sample split into return-on-assets terciles",
           "measure": "within each tercile, median next-year change in net income / assets for the top accrual quintile minus the bottom quintile",
           "support": "the difference is below 0 in all three terciles",
           "falsify": "the difference is at or above 0 in two or more terciles"},
    "T9": {"name": "Follow-up to the capex-cycle analogy: when the cloud spenders' capex growth slows sharply, does semiconductor revenue fall in that year or the next?",
           "premise": "a capex boom ends in a supplier downturn: when the buyers' spending growth slows sharply, the suppliers' revenue falls",
           "sample": "the T4 series (calendar years 2013-2025): spender capex growth and constant-set S&P 500 semiconductor revenue growth",
           "measure": "slowdown years = capex growth at least 15 percentage points below the year before; for each, whether supplier revenue growth is below 0 in that year or the next",
           "support": "at least 3 slowdown years AND supplier revenue fell after at least two thirds of them",
           "falsify": "supplier revenue fell after one third of the slowdown years or fewer",
           "insufficient": "fewer than 3 slowdown years: an anecdote, not a pattern",
           "disclosure": "written after the analogy investigation had shown the 2021-2023 case (spender capex -5% and supplier revenue -10% in 2023); the test adds every other slowdown year in the series"},
    "T6": {"name": "Expectations: how many companies with strong reported growth saw their shares fall over the last year?",
           "premise": "strong results can still disappoint when expectations were higher",
           "sample": "S&P 500 members with net income and operating cash flow both up at least 15% in the latest fiscal year, and a 252-day return in state/titan/stock_stats.json",
           "measure": "share with a negative 252-day return; median earnings-yield percentile in sector (TITAN valuation) of fallers vs risers",
           "support": "descriptive only: cannot support or falsify the mechanism without pre-event expectations (consensus estimates), which no allowed source holds",
           "falsify": "descriptive only"},
}


def spec_hash(tid: str) -> str:
    return hashlib.sha256(json.dumps(TESTS[tid], sort_keys=True).encode()).hexdigest()[:16]


def _rank(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = mean(x), mean(y)
    sx = sum((a - mx) ** 2 for a in x) ** 0.5
    sy = sum((b - my) ** 2 for b in y) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else None


def spearman(x, y):
    return pearson(_rank(x), _rank(y))


def _q(xs, k, n=5):
    s = sorted(xs)
    return s[int(len(s) * k / n): int(len(s) * (k + 1) / n)]


def _examples(rows, key, n=3, reverse=True):
    rows = sorted(rows, key=lambda r: r[key], reverse=reverse)
    return rows[:n]


# ------------------------------------------------------------------------------------------------------------------ tests
def t1():
    rows, base = [], {}
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        for e in E.ends(c):
            if e < "2011-01-01":
                continue
            n = None
            es = E.ends(c)
            i = es.index(e)
            if i + 1 < len(es):
                n = es[i + 1]
            if not n or E.prior_end(c, n) != e:
                continue
            rev0, rev1 = E.val(c, e, "revenue"), E.val(c, n, "revenue")
            oi0, oi1 = E.val(c, e, "operating_income"), E.val(c, n, "operating_income")
            if not rev0 or not rev1 or oi0 is None or oi1 is None or rev0 < 1e9:
                continue
            r0 = (E.val(c, e, "restructuring") or 0) / rev0
            r1 = (E.val(c, n, "restructuring") or 0) / rev1
            d = oi1 / rev1 - oi0 / rev0
            du = (oi1 / rev1 + r1) - (oi0 / rev0 + r0)
            rec = {"cik": c["cik"], "ticker": c["ticker"], "sector": c["sector"], "year": e[:4], "end": e, "next": n, "charge": r0, "d": d, "du": du}
            (rows if r0 >= 0.015 else base.setdefault((c["sector"], e[:4]), [])).append(rec)
    out = []
    for r in rows:
        peers = base.get((r["sector"], r["year"])) or []
        if len(peers) < 5:
            continue
        r["xd"] = r["d"] - median(p["d"] for p in peers)
        r["xdu"] = r["du"] - median(p["du"] for p in peers)
        out.append(r)
    xd, xdu = [r["xd"] for r in out], [r["xdu"] for r in out]
    res = {"n": len(out), "median_excess_margin_change": median(xd) if xd else None, "median_excess_underlying_change": median(xdu) if xdu else None,
           "share_reported_up": sum(1 for x in xd if x > 0) / len(xd) if xd else None, "share_underlying_up": sum(1 for x in xdu if x > 0) / len(xdu) if xdu else None,
           "median_charge": median(r["charge"] for r in out) if out else None, "companies": len({r["cik"] for r in out})}
    ok_rep = res["median_excess_margin_change"] is not None and res["median_excess_margin_change"] > 0
    ok_und = res["median_excess_underlying_change"] is not None and res["median_excess_underlying_change"] > 0
    verdict = "SUPPORTED" if ok_rep and ok_und else ("FALSIFIED" if not ok_und else "NOT SUPPORTED")
    ex = []
    for r in _examples(out, "charge", 3):
        c = E.company(r["cik"])
        ex += [E.item(c, r["end"], "restructuring", f"{r['ticker']} restructuring charges, fiscal {r['year']} ({r['charge']:.1%} of revenue)"),
               E.item(c, r["end"], "operating_income"), E.item(c, r["next"], "operating_income")]
    return res, verdict, [x for x in ex if x]


def t2():
    rows = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        e21 = next((e for e in E.ends(c) if e.startswith("2021")), None)
        e23 = next((e for e in E.ends(c) if e.startswith("2023")), None)
        if not e21 or not e23:
            continue
        i21, ev21, f21 = E.interest(c, e21)
        i23, ev23, f23 = E.interest(c, e23)
        sh, evd = E.short_debt_share(c, e21)
        if not i21 or not i23 or sh is None or i21 < 1e7 or f21 != f23:
            continue
        rows.append({"cik": c["cik"], "ticker": c["ticker"], "sector": c["sector"], "share": sh, "growth": i23 / i21 - 1, "e21": e21, "e23": e23, "field": f21})
    x, y = [r["share"] for r in rows], [r["growth"] for r in rows]
    rho = spearman(x, y)
    srt = sorted(rows, key=lambda r: r["share"])
    t = len(srt) // 3
    lo, hi = srt[:t], srt[-t:]
    res = {"n": len(rows), "spearman": rho, "bottom_tercile_median_growth": median(r["growth"] for r in lo) if lo else None,
           "top_tercile_median_growth": median(r["growth"] for r in hi) if hi else None,
           "bottom_tercile_max_share": lo[-1]["share"] if lo else None, "top_tercile_min_share": hi[0]["share"] if hi else None}
    ut = [r for r in rows if r["sector"] == "Utilities"]
    if len(ut) >= 8:
        res["utilities"] = {"n": len(ut), "spearman": spearman([r["share"] for r in ut], [r["growth"] for r in ut]),
                            "median_growth": median(r["growth"] for r in ut)}
    verdict = "SUPPORTED" if rho is not None and rho > 0.10 and res["top_tercile_median_growth"] > res["bottom_tercile_median_growth"] else \
        ("FALSIFIED" if rho is not None and rho <= 0 else "NOT SUPPORTED")
    ex = []
    for r in _examples(rows, "share", 2) + _examples(rows, "share", 1, reverse=False):
        c = E.company(r["cik"])
        ex += [E.item(c, r["e21"], r["field"], f"{r['ticker']} interest, fiscal 2021"), E.item(c, r["e23"], r["field"], f"{r['ticker']} interest, fiscal 2023")]
        ex += [E.item(c, r["e21"], f) for f in ("lt_debt_current", "short_borrowings") if E.val(c, r["e21"], f)]
    return res, verdict, [x for x in ex if x]


def t3():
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
            rows.append({"cik": c["cik"], "ticker": c["ticker"], "end": e, "next": n, "acc": (ni - ocf) / a, "dni": (ni1 - ni) / a})
    srt = sorted(rows, key=lambda r: r["acc"])
    q = len(srt) // 5
    low, high = srt[:q], srt[-q:]
    res = {"n": len(rows), "companies": len({r["cik"] for r in rows}), "low_accrual_median_next_change": median(r["dni"] for r in low),
           "high_accrual_median_next_change": median(r["dni"] for r in high), "low_quintile_max_accrual": low[-1]["acc"], "high_quintile_min_accrual": high[0]["acc"],
           "quintile_medians": [median(r["dni"] for r in srt[k * q:(k + 1) * q]) for k in range(5)]}
    verdict = "SUPPORTED" if res["high_accrual_median_next_change"] < res["low_accrual_median_next_change"] else "FALSIFIED"
    ex = []
    for r in _examples(high, "acc", 2):
        c = E.company(r["cik"])
        ex += [E.item(c, r["end"], "net_income"), E.item(c, r["end"], "ocf"), E.item(c, r["next"], "net_income")]
    return res, verdict, [x for x in ex if x]


SPENDERS = ["MSFT", "AMZN", "GOOGL", "META", "ORCL"]


def t4():
    cap, rev = {}, {}
    ev = []
    for t in SPENDERS:
        c = E.company(t)
        if not c:
            raise ValueError(f"T4: spender {t} is not in the panel; the registered sample names it, so the test does not run without it")
        for e in E.ends(c):
            v = E.val(c, e, "capex")
            if v:
                cap.setdefault(int(e[:4]), {})[t] = v
        le = E.latest_end(c)
        ev += [E.item(c, le, "capex", f"{t} capital expenditure, fiscal year ended {le}")]
    semis = [c for c in E.companies() if c.get("sub_industry") == "Semiconductors"]
    for c in semis:
        for e in E.ends(c):
            v = E.val(c, e, "revenue")
            if v:
                rev.setdefault(int(e[:4]), {})[c["ticker"]] = v
    years = list(range(2012, 2026))
    common = [t for t in rev.get(2012, {}) if all(t in rev.get(y, {}) for y in years)]
    rv = {y: sum(rev[y][t] for t in common) for y in years}
    gc = {}
    for y in years:  # growth over the spenders reporting in both years (Alphabet's filings start in 2013): no composition drift
        both = [t for t in cap.get(y, {}) if t in cap.get(y - 1, {})]
        if both:
            gc[y] = sum(cap[y][t] for t in both) / sum(cap[y - 1][t] for t in both) - 1
    gr = {y: rv[y] / rv[y - 1] - 1 for y in years if y - 1 in rv}
    same = [(gc[y], gr[y]) for y in gc if y in gr]
    lag = [(gc[y], gr[y + 1]) for y in gc if y + 1 in gr]
    res = {"years": len(same), "same_year_corr": pearson(*zip(*same)) if len(same) > 2 else None,
           "lag1_corr": pearson(*zip(*lag)) if len(lag) > 2 else None, "suppliers_constant_set": common, "spenders": SPENDERS,
           "capex_growth": {y: round(v, 3) for y, v in sorted(gc.items())}, "supplier_revenue_growth": {y: round(v, 3) for y, v in sorted(gr.items())}}
    s, l = res["same_year_corr"] or -1, res["lag1_corr"] or -1
    verdict = "SUPPORTED" if max(s, l) > 0.5 else ("FALSIFIED" if max(s, l) <= 0.2 else "NOT SUPPORTED")
    for t in ("NVDA", "AMD"):
        c = E.company(t)
        if c:
            le = E.latest_end(c)
            ev += [E.item(c, le, "revenue")]
    return res, verdict, [x for x in ev if x]


def t5():
    rows, base = [], {}
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        es = E.ends(c)
        for i, e in enumerate(es[:-2]):
            e2 = es[i + 2]
            if e < "2011-01-01" or E.prior_end(c, es[i + 1]) != e or E.prior_end(c, e2) != es[i + 1]:
                continue
            a0, a2, n0, n2, ocf = E.val(c, e, "assets"), E.val(c, e2, "assets"), E.val(c, e, "net_income"), E.val(c, e2, "net_income"), E.val(c, e, "ocf")
            if not a0 or not a2 or n0 is None or n2 is None or not ocf or ocf <= 0 or a0 < 1e9:
                continue
            acq = (E.val(c, e, "acquisitions") or 0) / ocf
            r = {"cik": c["cik"], "ticker": c["ticker"], "sector": c["sector"], "year": e[:4], "end": e, "end2": e2, "acq": acq, "d": n2 / a2 - n0 / a0}
            base.setdefault((c["sector"], e[:4]), []).append(r)
            rows.append(r)
    for r in rows:
        r["x"] = r["d"] - median(p["d"] for p in base[(r["sector"], r["year"])])
    acq = [r for r in rows if r["acq"] > 0.5]
    rest = [r for r in rows if r["acq"] <= 0.5]
    res = {"n_acquirers": len(acq), "n_rest": len(rest), "acquirers_median_excess_roa_change": median(r["x"] for r in acq) if acq else None,
           "rest_median_excess_roa_change": median(r["x"] for r in rest) if rest else None,
           "acquirers_share_below_sector": sum(1 for r in acq if r["x"] < 0) / len(acq) if acq else None}
    a, b = res["acquirers_median_excess_roa_change"], res["rest_median_excess_roa_change"]
    verdict = "SUPPORTED" if a is not None and a < b and a < 0 else ("FALSIFIED" if a is not None and a >= b else "NOT SUPPORTED")
    ex = []
    for r in _examples(acq, "acq", 3):
        c = E.company(r["cik"])
        ex += [E.item(c, r["end"], "acquisitions", f"{r['ticker']} acquisitions, fiscal {r['year']} ({r['acq']:.0%} of operating cash flow)"), E.item(c, r["end"], "ocf")]
    return res, verdict, [x for x in ex if x]


def t6():
    st = E.stock_stats()["stats"]
    va = E.valuation()["rows"]
    rows = []
    for c in E.companies():
        e = E.latest_end(c)
        if not e or e < "2025-01-01":
            continue
        gn, evn = E.growth(c, e, "net_income")
        go, evo = E.growth(c, e, "ocf")
        s = st.get(c["ticker"]) or {}
        if gn is None or go is None or not s.get("available") or s.get("ret_252") is None:
            continue
        if gn >= 0.15 and go >= 0.15:
            v = va.get(c["ticker"]) or {}
            rows.append({"cik": c["cik"], "ticker": c["ticker"], "end": e, "ni_growth": gn, "ocf_growth": go, "ret_252": s["ret_252"],
                         "ey_pct": v.get("earnings_yield_pct_in_sector"), "pe": v.get("pe"), "as_of": s.get("as_of")})
    fall = [r for r in rows if r["ret_252"] < 0]
    rise = [r for r in rows if r["ret_252"] >= 0]
    res = {"n": len(rows), "fell": len(fall), "share_fell": len(fall) / len(rows) if rows else None,
           "fallers_median_ey_pct_in_sector": E.med([r["ey_pct"] for r in fall]), "risers_median_ey_pct_in_sector": E.med([r["ey_pct"] for r in rise]),
           "price_as_of": rows[0]["as_of"] if rows else None,
           "examples": [{k: r[k] for k in ("ticker", "end", "ni_growth", "ocf_growth", "ret_252", "pe")} for r in sorted(fall, key=lambda r: r["ret_252"])[:5]]}
    ex = []
    for r in sorted(fall, key=lambda r: r["ret_252"])[:3]:
        c = E.company(r["cik"])
        p = E.prior_end(c, r["end"])
        ex += [E.item(c, p, "net_income"), E.item(c, r["end"], "net_income"), E.item(c, p, "ocf"), E.item(c, r["end"], "ocf")]
    return res, "DESCRIPTIVE ONLY", [x for x in ex if x]


def t7():
    treated, controls = [], {}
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
            du = (om[n] + r1) - (om[e] + r0)
            rec = {"cik": c["cik"], "ticker": c["ticker"], "sector": c["sector"], "year": e[:4], "end": e, "gap": gap, "du": du, "charge": r0}
            if r0 >= 0.015:
                treated.append(rec)
            elif r0 < 0.005:
                controls.setdefault((c["sector"], e[:4]), []).append(rec)
    pairs = []
    for t in treated:
        pool = controls.get((t["sector"], t["year"])) or []
        if pool:
            m = min(pool, key=lambda x: abs(x["gap"] - t["gap"]))
            pairs.append({"treated": t["ticker"], "control": m["ticker"], "year": t["year"], "diff": t["du"] - m["du"], "t_gap": t["gap"], "c_gap": m["gap"]})
    d = [p["diff"] for p in pairs]
    res = {"pairs": len(pairs), "treated": len(treated), "median_difference": median(d) if d else None,
           "share_treated_better": sum(1 for x in d if x > 0) / len(d) if d else None,
           "median_treated_gap": median(p["t_gap"] for p in pairs) if pairs else None, "median_control_gap": median(p["c_gap"] for p in pairs) if pairs else None}
    verdict = "SUPPORTED" if d and len(d) >= 50 and res["median_difference"] > 0 else ("FALSIFIED" if d and res["median_difference"] <= 0 else "NOT SUPPORTED")
    ex = []
    for p in sorted(pairs, key=lambda p: -abs(p["diff"]))[:2]:
        for tk in (p["treated"], p["control"]):
            c = E.company(tk)
            e = next(x for x in E.ends(c) if x.startswith(p["year"]))
            ex += [E.item(c, e, "operating_income"), E.item(c, e, "restructuring")]
    return res, verdict, [x for x in ex if x]


def t8():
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
            rows.append({"roa": ni / a, "acc": (ni - ocf) / a, "dni": (ni1 - ni) / a})
    rows.sort(key=lambda r: r["roa"])
    t = len(rows) // 3
    bands, diffs = [], []
    for k, band in enumerate((rows[:t], rows[t:2 * t], rows[2 * t:])):
        b = sorted(band, key=lambda r: r["acc"])
        q = len(b) // 5
        d = median(r["dni"] for r in b[-q:]) - median(r["dni"] for r in b[:q])
        diffs.append(d)
        bands.append({"roa_band": ["low", "middle", "high"][k], "n": len(b), "roa_range": [round(b and min(r["roa"] for r in b), 4), round(max(r["roa"] for r in b), 4)],
                      "top_minus_bottom_accrual_quintile": d})
    res = {"n": len(rows), "bands": bands, "bands_negative": sum(1 for d in diffs if d < 0)}
    verdict = "SUPPORTED" if res["bands_negative"] == 3 else ("FALSIFIED" if res["bands_negative"] <= 1 else "NOT SUPPORTED")
    return res, verdict, []


def t9():
    base, _, ev = t4()
    gc = {int(y): v for y, v in base["capex_growth"].items()}
    gr = {int(y): v for y, v in base["supplier_revenue_growth"].items()}
    slow = [y for y in sorted(gc) if y - 1 in gc and gc[y] <= gc[y - 1] - 0.15]
    rows = [{"year": y, "capex_growth": gc[y], "capex_growth_year_before": gc[y - 1], "supplier_growth_same_year": gr.get(y),
             "supplier_growth_next_year": gr.get(y + 1), "supplier_fell": any(v is not None and v < 0 for v in (gr.get(y), gr.get(y + 1)))} for y in slow]
    known = [r for r in rows if r["supplier_growth_same_year"] is not None]
    fell = sum(r["supplier_fell"] for r in known)
    wins = [y for y in sorted(gr) if y + 1 in gr]
    base_rate = sum(1 for y in wins if gr[y] < 0 or gr[y + 1] < 0) / len(wins) if wins else None
    res = {"n": len(known), "slowdown_years": len(known), "supplier_fell_after": fell, "base_rate_any_two_year_window": round(base_rate, 3) if base_rate is not None else None,
           "note": "reported beside the registered rule: how often supplier revenue fell in ANY year-or-next window, so the hit rate can be judged against it", "share": round(fell / len(known), 3) if known else None, "episodes": rows,
           "supplier_down_years_total": sorted(y for y, v in gr.items() if v < 0)}
    if len(known) < 3:
        verdict = "INSUFFICIENT DATA"
    elif fell / len(known) >= 2 / 3:
        verdict = "SUPPORTED"
    elif fell / len(known) <= 1 / 3:
        verdict = "FALSIFIED"
    else:
        verdict = "NOT SUPPORTED"
    return res, verdict, ev


RUN = {"T1": t1, "T2": t2, "T3": t3, "T4": t4, "T5": t5, "T6": t6, "T7": t7, "T8": t8, "T9": t9}


def run(tid: str, registry=None) -> dict:
    """Register the spec, run the test, record the result (both as registry events when a registry is given)."""
    spec = TESTS[tid]
    if registry is not None and not any(e["type"] == "TEST_REGISTER" and e["key"] == tid and e["data"]["spec_hash"] == spec_hash(tid) for e in registry.events):
        registry.append("TEST_REGISTER", tid, {"spec_hash": spec_hash(tid), "spec": spec})
    res, verdict, ev = RUN[tid]()
    out = {"test": tid, "name": spec["name"], "verdict": verdict, "result": res, "evidence": ev, "spec_hash": spec_hash(tid),
           "biases": ["survivorship: today's S&P 500 members only", "first-filed 10-K values; XBRL coverage starts around 2009",
                      "observational: an association, not proof of cause"]}
    if registry is not None:
        registry.append("TEST_RESULT", tid, {"verdict": verdict, "result": res, "spec_hash": spec_hash(tid)})
    return out
