"""
Analogical reasoning (Phase 11): compare a current situation with an earlier one on measured features, say what is
similar, what differs, which mechanisms could transfer and which assumptions do not, and whether the comparison
yields a testable idea. An analogy generates ideas; it predicts nothing.
"""
from __future__ import annotations

from statistics import median

from . import evidence as E
from . import mechanisms as MT


def _sum(tickers, field, year):
    tot, ev = 0, []
    for t in tickers:
        c = E.company(t)
        if not c:
            continue
        e = next((x for x in E.ends(c) if x.startswith(str(year))), None)
        v = E.val(c, e, field) if e else None
        if v is not None:
            tot += v
            ev.append(E.item(c, e, field))
    return tot, ev


def _semis():
    return [c["ticker"] for c in E.companies() if c.get("sub_industry") == "Semiconductors"]


def features(years):
    sp, su = MT.SPENDERS, _semis()
    out, ev = {}, []
    for y in years:
        cap, e1 = _sum(sp, "capex", y)
        ocf, e2 = _sum(sp, "ocf", y)
        rev, _ = _sum(sp, "revenue", y)
        srev, e3 = _sum(su, "revenue", y)
        sinv, _ = _sum(su, "inventory", y)
        scost, _ = _sum(su, "cost_of_revenue", y)
        out[y] = {"spender_capex": cap, "capex_to_ocf": cap / ocf if ocf else None, "capex_to_revenue": cap / rev if rev else None,
                  "supplier_revenue": srev, "supplier_inventory_days": 365 * sinv / scost if scost else None}
        ev += (e1[:2] + e3[:1])
    return out, ev


def capex_cycles() -> dict:
    """The 2024-2025 data-centre build-out against the 2020-2021 surge that ended in the 2023 supplier downturn."""
    f, ev = features(range(2019, 2026))

    def g(y, k):
        """growth over companies reporting in both years (no composition drift)"""
        field, names = {"spender_capex": ("capex", MT.SPENDERS), "supplier_revenue": ("revenue", _semis())}[k]
        a = b = 0
        for t in names:
            c = E.company(t)
            if not c:
                raise ValueError(f"analogy: {t} is not in the panel")
            e0 = next((x for x in E.ends(c) if x.startswith(str(y - 1))), None)
            e1 = next((x for x in E.ends(c) if x.startswith(str(y))), None)
            v0, v1 = (E.val(c, e0, field) if e0 else None), (E.val(c, e1, field) if e1 else None)
            if v0 and v1:
                a, b = a + v0, b + v1
        return b / a - 1 if a else None
    now, then = 2025, 2021
    rows = {"spender capex growth": (g(now, "spender_capex"), g(then, "spender_capex")),
            "capex / operating cash flow": (f[now]["capex_to_ocf"], f[then]["capex_to_ocf"]),
            "capex / revenue": (f[now]["capex_to_revenue"], f[then]["capex_to_revenue"]),
            "supplier revenue growth": (g(now, "supplier_revenue"), g(then, "supplier_revenue")),
            "supplier inventory days": (f[now]["supplier_inventory_days"], f[then]["supplier_inventory_days"])}
    sim, diff = [], []
    for k, (a, b) in rows.items():
        if a is None or b is None:
            continue
        (sim if abs(a - b) <= 0.25 * max(abs(a), abs(b), 0.05) else diff).append(f"{k}: {a:.2f} now vs {b:.2f} in {then}")
    after = {"spender capex growth 2022": g(2022, "spender_capex"), "spender capex growth 2023": g(2023, "spender_capex"),
             "supplier revenue growth 2023": g(2023, "supplier_revenue")}
    return {"name": "Data-centre capex 2025 vs the 2021 surge", "now": now, "then": then, "features": f, "comparison": rows,
            "similar": sim, "different": diff, "what_happened_after_then": after,
            "mechanisms_that_may_transfer": ["supplier revenue moved with spender capex in the same year (registered test T4, correlation 0.78 over 13 years)",
                                             "when spender capex growth stalled (2023), supplier revenue fell"],
            "assumptions_that_do_not_transfer": ["2021 was a broad shortage with double ordering across autos, phones and PCs; 2025 is concentrated in a few buyers",
                                                 "spenders now fund a larger share of operating cash flow with capex, so a stall could come from cash limits, not only demand"],
            "supported_by_comparable_evidence": "partly: both periods are in the same filings with the same definitions; only one earlier cycle in XBRL",
            "testable_idea": "supplier revenue declines in the first fiscal year in which the five spenders' combined capex growth falls below 0 (one past case: 2023); test on dated capex guidance when it can be sourced",
            "caveat": "one earlier cycle is an anecdote, not a pattern; similarity is not a forecast", "evidence": [x for x in ev if x][:6]}


def energy_cycles() -> dict:
    """Energy producers' capex cuts after the 2015 and 2020 oil-price falls."""
    names = [c["ticker"] for c in E.companies() if c.get("sector") == "Energy"]

    def tot(y, f):
        return _sum(names, f, y)[0]
    rows = {}
    for base, cut in ((2014, 2016), (2019, 2021)):
        rows[f"{base}->{cut}"] = {"capex_change": tot(cut, "capex") / tot(base, "capex") - 1 if tot(base, "capex") else None,
                                  "ocf_change": tot(cut, "ocf") / tot(base, "ocf") - 1 if tot(base, "ocf") else None,
                                  "capex_to_ocf_after": tot(cut, "capex") / tot(cut, "ocf") if tot(cut, "ocf") else None,
                                  "buybacks_after": tot(cut + 1, "buybacks"), "dividends_after": tot(cut + 1, "dividends_paid")}
    a, b = rows["2014->2016"], rows["2019->2021"]
    return {"name": "Energy capex after the 2015 and 2020 oil-price falls", "comparison": rows,
            "similar": ["deep capex cuts in both"] if (a["capex_change"] or 0) < -0.2 and (b["capex_change"] or 0) < -0.2 else [],
            "different": [f"capex / operating cash flow after the cut: {a['capex_to_ocf_after']:.2f} (2016) vs {b['capex_to_ocf_after']:.2f} (2021)"] if a["capex_to_ocf_after"] and b["capex_to_ocf_after"] else [],
            "mechanisms_that_may_transfer": ["capex discipline after a price fall raises free cash flow when prices recover"],
            "assumptions_that_do_not_transfer": ["the 2020 fall was a demand shock that reversed within a year; 2015-2016 was a supply glut"],
            "testable_idea": "after an oil-price fall, producers whose capex / operating cash flow falls furthest raise buybacks and dividends most two years later",
            "caveat": "two episodes, today's survivors only (bankrupt shale producers are missing)", "universe": len(names)}
