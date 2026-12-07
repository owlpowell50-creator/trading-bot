"""
Causal reasoning (FB71.1): a chain of links, each with its own evidence level, timing, reverse-causality check, a
confounder control, counterexamples and the mechanism's documented basis.

Evidence levels of a link (never merged into one confidence):
  DOCUMENTED MECHANISM   explained in a method or sector note or established history; no measurement of FB71's own
  MEASURED RELATIONSHIP  computed by a registered measurement below (with its sample, period and confounder)
  SPECULATIVE            a plausible causal story with no measurement and no documented basis in the vault
A measured link is an association. "Supports the mechanism" never means "proves the cause".

Each link's measurement and the probability FB71 gave beforehand that it would come out SUPPORTED are registered here and
committed to git before the code that measures them.

    python -m tools.fb71 causal
"""
from __future__ import annotations

import hashlib
import json

SUPPLIERS = ["Industrial Machinery & Supplies & Components", "Construction Machinery & Heavy Transportation Equipment", "Electrical Components & Equipment",
             "Heavy Electrical Equipment", "Semiconductor Materials & Equipment", "Agricultural & Farm Machinery", "Building Products", "Construction & Engineering"]

CHAINS = {
    "C1": {"name": "Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending",
           "links": [
               {"id": "C1-L1", "from": "interest rates", "to": "financing costs",
                "documented": "the 2022-2023 tightening cycle raised market rates; companies pay the new rate only as debt matures or floats (see [[Interest-rate changes reach every sector through a different channel]])",
                "measure": "S&P 500 non-financial companies' implied borrowing rate (interest expense / average total debt, aggregated over companies reporting both years) by fiscal year 2016-2025",
                "supported_if": "the fiscal-2024 implied rate exceeds fiscal 2021's by at least 0.5 percentage points and rises in more than one year after 2021 (gradual repricing)",
                "contradicted_if": "the implied rate in fiscal 2024 is not above fiscal 2021's", "p_supported": 0.90},
               {"id": "C1-L2", "from": "financing costs", "to": "corporate investment",
                "documented": "a higher cost of capital lowers the value of new projects (corporate finance)",
                "measure": "across S&P 500 non-financial companies with debt: Spearman correlation between the change in implied borrowing rate (fiscal 2021 -> 2023) and capex growth (fiscal 2021 -> 2024); partial correlation controlling for revenue growth over the same years",
                "supported_if": "both the correlation and the partial correlation at or below -0.10 with at least 150 companies",
                "contradicted_if": "the partial correlation at or above +0.10", "p_supported": 0.35},
               {"id": "C1-L3", "from": "corporate investment", "to": "supplier revenue",
                "documented": "one company's capex is a capital-goods maker's revenue (T4 for cloud spenders and chip makers)",
                "measure": "yearly growth of capex by S&P 500 non-financial companies outside the supplier sub-industries vs revenue growth of the capital-goods supplier sub-industries (constant composition, 2012-2025); same year and one-year lags both ways",
                "supported_if": "same-year correlation at least 0.5", "contradicted_if": "same-year correlation below 0", "p_supported": 0.60},
               {"id": "C1-L4", "from": "supplier revenue", "to": "employment",
                "documented": "lower orders lead to lower hiring and layoffs",
                "measure": "supplier revenue growth (as C1-L3) vs the change in the yearly average of US initial jobless claims (FRED ICSA), 2012-2025; also without 2020",
                "supported_if": "correlation at or below -0.5 both with and without 2020", "contradicted_if": "correlation above 0 without 2020", "p_supported": 0.40},
               {"id": "C1-L5", "from": "employment", "to": "consumer spending",
                "documented": "household income from work funds most consumer spending",
                "measure": "change in the yearly average of initial claims vs revenue growth of S&P 500 Consumer Discretionary and Consumer Staples companies (constant composition), 2012-2025; also without 2020",
                "supported_if": "correlation at or below -0.5 both with and without 2020", "contradicted_if": "correlation above 0 without 2020", "p_supported": 0.45},
           ]},
    "C2": {"name": "Technology -> lower production costs -> wider access -> more demand -> industry expansion -> profitability",
           "links": [
               {"id": "C2-L1", "from": "technological innovation", "to": "lower production costs", "documented": "learning curves: unit costs fall with cumulative output",
                "measure": "NOT MEASURABLE with the allowed sources (unit costs are not in 10-K XBRL)", "supported_if": "", "contradicted_if": "", "p_supported": None},
               {"id": "C2-L2", "from": "lower production costs", "to": "wider access and demand", "documented": "price elasticity of demand",
                "measure": "NOT MEASURABLE with the allowed sources (prices and volumes are not in 10-K XBRL)", "supported_if": "", "contradicted_if": "", "p_supported": None},
               {"id": "C2-L3", "from": "industry expansion", "to": "profitability (same period)",
                "documented": "operating leverage: fixed costs spread over more revenue",
                "measure": "across GICS sub-industries with at least 4 S&P 500 companies reporting both years: Spearman correlation between revenue growth fiscal 2019 -> 2024 (summed) and the change in aggregate operating margin over the same years",
                "supported_if": "correlation at least +0.20", "contradicted_if": "correlation at or below -0.10", "p_supported": 0.60},
               {"id": "C2-L4", "from": "industry expansion", "to": "profitability (the next period)",
                "documented": "entry and competition: high growth attracts capacity that later compresses margins",
                "measure": "the same sub-industries: revenue growth fiscal 2014 -> 2019 vs the change in aggregate operating margin fiscal 2019 -> 2024",
                "supported_if": "correlation at or below -0.10 (later compression)", "contradicted_if": "correlation at least +0.20 (growth begets lasting profitability)", "p_supported": 0.30},
           ]},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHAINS[cid], sort_keys=True).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ measurements
from statistics import mean

from . import evidence as E
from . import mechanisms as MT


def _yr(e):
    return int(e[:4])


def _by_year(c, f):
    out = {}
    for e in E.ends(c):
        v = E.val(c, e, f)
        if v is not None:
            out[_yr(e)] = v
    return out


def agg_growth(companies, f, years=range(2012, 2026)):
    data = [(c["cik"], _by_year(c, f)) for c in companies]
    g = {}
    for y in years:
        both = [(d[y], d[y - 1]) for _, d in data if y in d and y - 1 in d and d[y - 1]]
        if len(both) >= 3 and sum(b for _, b in both):
            g[y] = sum(a for a, _ in both) / sum(b for _, b in both) - 1
    return g


def implied_rate(c, y):
    ends = {_yr(e): e for e in E.ends(c)}
    if y not in ends or y - 1 not in ends:
        return None
    it, _, _ = E.interest(c, ends[y])
    d1, _ = E.total_debt(c, ends[y])
    d0, _ = E.total_debt(c, ends[y - 1])
    if not it or not d1 or not d0 or (d1 + d0) / 2 < 5e8:
        return None
    return it, (d1 + d0) / 2


def claims_change():
    by = {}
    for d, v in E.series("ICSA"):
        if v is not None:
            by.setdefault(int(d[:4]), []).append(v)
    avg = {y: mean(v) for y, v in by.items() if len(v) >= 40}
    return {y: avg[y] / avg[y - 1] - 1 for y in avg if y - 1 in avg}


def _pair(a: dict, b: dict, lag=0, drop=()):
    ys = [y for y in sorted(a) if y + lag in b and y not in drop and y + lag not in drop]
    return ys, [a[y] for y in ys], [b[y + lag] for y in ys]


def _corr(a, b, lag=0, drop=()):
    ys, x, y = _pair(a, b, lag, drop)
    return (MT.pearson(x, y) if len(ys) >= 5 else None), len(ys)


def _partial(a, b, z, drop=()):
    ys = [y for y in sorted(a) if y in b and y in z and y not in drop]
    x, y, w = [a[k] for k in ys], [b[k] for k in ys], [z[k] for k in ys]
    rxy, rxz, ryz = MT.pearson(x, y), MT.pearson(x, w), MT.pearson(y, w)
    den = ((1 - rxz ** 2) * (1 - ryz ** 2)) ** 0.5
    return (rxy - rxz * ryz) / den if den else None


def _timing(a, b):
    lead_ab, _ = _corr(a, b, 1)
    ys = sorted(set(a) & set(b))
    lead_ba, _ = _corr(b, a, 1)
    return {"A_leads_B_corr": lead_ab, "B_leads_A_corr": lead_ba,
            "reverse_causality_flag": lead_ba is not None and lead_ab is not None and lead_ba > lead_ab + 0.2}


def _counter(a, b, sign, thr=0.02):
    out = []
    for y in sorted(set(a) & set(b)):
        if abs(a[y]) >= thr and abs(b[y]) >= thr and (a[y] > 0) != ((b[y] > 0) if sign > 0 else (b[y] < 0)):
            out.append(f"{y}: {a[y]:+.1%} vs {b[y]:+.1%}")
    return out


def _r(x):
    return round(x, 4) if isinstance(x, float) else x


def link_c1_l1():
    rates = {}
    for y in range(2016, 2026):
        tot_i = tot_d = 0
        n = 0
        for c in E.companies():
            if not E.nonfinancial(c):
                continue
            r = implied_rate(c, y)
            if r:
                tot_i += r[0]
                tot_d += r[1]
                n += 1
        if n:
            rates[y] = {"implied_rate": tot_i / tot_d, "companies": n}
    r21, r24 = rates.get(2021, {}).get("implied_rate"), rates.get(2024, {}).get("implied_rate")
    ups = sum(1 for y in range(2022, 2026) if y in rates and y - 1 in rates and rates[y]["implied_rate"] > rates[y - 1]["implied_rate"])
    res = {"by_year": {y: {"implied_rate": _r(v["implied_rate"]), "companies": v["companies"]} for y, v in rates.items()}, "change_2021_2024_pp": _r((r24 - r21) * 100) if r21 and r24 else None,
           "years_rising_after_2021": ups}
    v = "SUPPORTED" if r21 and r24 and r24 - r21 >= 0.005 and ups > 1 else ("CONTRADICTED" if r21 and r24 and r24 <= r21 else "WEAK")
    return res, v


def _spearman(x, y):
    return MT.spearman(x, y)


def link_c1_l2():
    rows = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        a, b = implied_rate(c, 2021), implied_rate(c, 2023)
        cx, rv = _by_year(c, "capex"), _by_year(c, "revenue")
        if a and b and cx.get(2021) and cx.get(2024) and rv.get(2021) and rv.get(2024):
            rows.append((b[0] / b[1] - a[0] / a[1], cx[2024] / cx[2021] - 1, rv[2024] / rv[2021] - 1))
    if len(rows) < 30:
        return {"n": len(rows)}, "NOT MEASURABLE"
    dr, cg, rg = [r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows]
    rxy, rxz, ryz = _spearman(dr, cg), _spearman(dr, rg), _spearman(cg, rg)
    part = (rxy - rxz * ryz) / (((1 - rxz ** 2) * (1 - ryz ** 2)) ** 0.5)
    res = {"n": len(rows), "spearman": _r(rxy), "partial_given_revenue_growth": _r(part), "spearman_rate_change_vs_revenue_growth": _r(rxz),
           "spearman_capex_vs_revenue_growth": _r(ryz)}
    v = "SUPPORTED" if rxy <= -0.10 and part <= -0.10 and len(rows) >= 150 else ("CONTRADICTED" if part >= 0.10 else "WEAK")
    return res, v


def _supplier_split():
    sup = [c for c in E.companies() if c.get("sub_industry") in SUPPLIERS]
    oth = [c for c in E.companies() if E.nonfinancial(c) and c.get("sub_industry") not in SUPPLIERS]
    return sup, oth


def link_c1_l3():
    sup, oth = _supplier_split()
    capex, srev, orev = agg_growth(oth, "capex"), agg_growth(sup, "revenue"), agg_growth(oth, "revenue")
    r0, n = _corr(capex, srev)
    res = {"n_years": n, "same_year_corr": _r(r0), "partial_given_other_revenue_growth": _r(_partial(capex, srev, orev)), **{k: _r(v) for k, v in _timing(capex, srev).items()},
           "counterexamples": _counter(capex, srev, +1), "supplier_companies": len(sup), "capex_growth": {y: _r(v) for y, v in capex.items()},
           "supplier_revenue_growth": {y: _r(v) for y, v in srev.items()}}
    v = "SUPPORTED" if r0 is not None and r0 >= 0.5 else ("CONTRADICTED" if r0 is not None and r0 < 0 else "WEAK")
    return res, v


def link_c1_l4():
    sup, oth = _supplier_split()
    srev, orev, cl = agg_growth(sup, "revenue"), agg_growth(oth, "revenue"), claims_change()
    r_all, n = _corr(srev, cl)
    r_ex, n_ex = _corr(srev, cl, drop=(2020,))
    res = {"n_years": n, "corr": _r(r_all), "corr_without_2020": _r(r_ex), "partial_given_other_revenue_growth": _r(_partial(srev, cl, orev)),
           **{k: _r(v) for k, v in _timing(srev, cl).items()}, "counterexamples": _counter(srev, cl, -1), "claims_change": {y: _r(v) for y, v in cl.items() if y >= 2012}}
    v = "SUPPORTED" if r_all is not None and r_ex is not None and r_all <= -0.5 and r_ex <= -0.5 else ("CONTRADICTED" if r_ex is not None and r_ex > 0 else "WEAK")
    return res, v


def link_c1_l5():
    cons = [c for c in E.companies() if c.get("sector") in ("Consumer Discretionary", "Consumer Staples")]
    rest = [c for c in E.companies() if E.nonfinancial(c) and c.get("sector") not in ("Consumer Discretionary", "Consumer Staples")]
    crev, orev, cl = agg_growth(cons, "revenue"), agg_growth(rest, "revenue"), claims_change()
    r_all, n = _corr(cl, crev)
    r_ex, _ = _corr(cl, crev, drop=(2020,))
    res = {"n_years": n, "corr": _r(r_all), "corr_without_2020": _r(r_ex), "partial_given_other_revenue_growth": _r(_partial(cl, crev, orev)),
           **{k: _r(v) for k, v in _timing(cl, crev).items()}, "counterexamples": _counter(cl, crev, -1), "consumer_companies": len(cons)}
    v = "SUPPORTED" if r_all is not None and r_ex is not None and r_all <= -0.5 and r_ex <= -0.5 else ("CONTRADICTED" if r_ex is not None and r_ex > 0 else "WEAK")
    return res, v


def _subind(y0, y1, y2=None):
    groups = {}
    for c in E.companies():
        if not E.nonfinancial(c) or not c.get("sub_industry"):
            continue
        rv, oi = _by_year(c, "revenue"), _by_year(c, "operating_income")
        ys = [y0, y1] + ([y2] if y2 else [])
        if all(y in rv and y in oi and rv[y] for y in ys):
            groups.setdefault(c["sub_industry"], []).append((rv, oi))
    out = {}
    for s, g in groups.items():
        if len(g) >= 4:
            def m(y):
                return sum(oi[y] for _, oi in g) / sum(rv[y] for rv, _ in g)
            rec = {"companies": len(g), "growth_a": sum(rv[y1] for rv, _ in g) / sum(rv[y0] for rv, _ in g) - 1, "margin_change_a": m(y1) - m(y0)}
            if y2:
                rec["margin_change_b"] = m(y2) - m(y1)
            out[s] = rec
    return out


def link_c2_l3():
    s = _subind(2019, 2024)
    g, m = [v["growth_a"] for v in s.values()], [v["margin_change_a"] for v in s.values()]
    rho = _spearman(g, m)
    top = sorted(s.items(), key=lambda kv: -kv[1]["growth_a"])[:5]
    counter = [f"{k}: revenue {v['growth_a']:+.0%}, operating margin {v['margin_change_a'] * 100:+.1f} pp" for k, v in top if v["margin_change_a"] < 0]
    res = {"sub_industries": len(s), "spearman": _r(rho), "fastest_growing": [f"{k}: revenue {v['growth_a']:+.0%}, margin {v['margin_change_a'] * 100:+.1f} pp" for k, v in top],
           "counterexamples_among_fastest": counter}
    v = "SUPPORTED" if rho >= 0.2 else ("CONTRADICTED" if rho <= -0.1 else "WEAK")
    return res, v


def link_c2_l4():
    s = _subind(2014, 2019, 2024)
    g, m = [v["growth_a"] for v in s.values()], [v["margin_change_b"] for v in s.values()]
    rho = _spearman(g, m)
    top = sorted(s.items(), key=lambda kv: -kv[1]["growth_a"])[:5]
    res = {"sub_industries": len(s), "spearman": _r(rho),
           "fastest_growing_2014_2019": [f"{k}: revenue {v['growth_a']:+.0%} (2014-19), margin {v['margin_change_b'] * 100:+.1f} pp (2019-24)" for k, v in top]}
    v = "SUPPORTED" if rho <= -0.1 else ("CONTRADICTED" if rho >= 0.2 else "WEAK")
    return res, v


MEASURE = {"C1-L1": link_c1_l1, "C1-L2": link_c1_l2, "C1-L3": link_c1_l3, "C1-L4": link_c1_l4, "C1-L5": link_c1_l5, "C2-L3": link_c2_l3, "C2-L4": link_c2_l4}


def run(cid: str, registry=None) -> dict:
    ch = CHAINS[cid]
    if registry is not None and not any(e["type"] == "TEST_REGISTER" and e["key"] == cid and e["data"]["spec_hash"] == spec_hash(cid) for e in registry.events):
        registry.append("TEST_REGISTER", cid, {"spec_hash": spec_hash(cid), "spec": ch, "kind": "causal chain"})
    links = []
    for L in ch["links"]:
        if L["id"] in MEASURE:
            res, v = MEASURE[L["id"]]()
            level = "MEASURED RELATIONSHIP" if v in ("SUPPORTED", "WEAK", "CONTRADICTED") else "DOCUMENTED MECHANISM"
        else:
            res, v, level = {}, "NOT MEASURABLE", "DOCUMENTED MECHANISM" if L.get("documented") else "SPECULATIVE"
        links.append({"id": L["id"], "from": L["from"], "to": L["to"], "verdict": v, "level": level, "p_supported": L["p_supported"], "documented": L["documented"], "result": res})
    out = {"chain": cid, "name": ch["name"], "links": links, "spec_hash": spec_hash(cid),
           "weakest_link": next((l["id"] for l in links if l["verdict"] in ("CONTRADICTED", "WEAK", "NOT MEASURABLE")), None)}
    if registry is not None:
        registry.append("TEST_RESULT", cid, {"verdict": "; ".join(f"{l['id']} {l['verdict']}" for l in links), "result": {l["id"]: {"verdict": l["verdict"], "level": l["level"],
                                                                                                                                 "p_supported": l["p_supported"], **l["result"]} for l in links},
                                             "spec_hash": spec_hash(cid), "kind": "causal chain"})
    return out
