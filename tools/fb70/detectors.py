"""detectors.py - the anomaly detectors of FB70-PROTOCOL-1 as pure functions of a panel (panel.build_panel). An
anomaly is a QUESTION: it carries the observation, the verified inputs behind it and the alternative explanations
that must be ruled out; it never carries a direction to trade."""
from __future__ import annotations

import statistics

from tools.fb70 import artifacts as AR
from tools.fb70 import evidence as EV
from tools.fb70 import protocol as PR

PRICE_SOURCE = "FB40 monthly bars (Alpaca SIP, split-adjusted, total-return index; licensed: derived figures only)"
YEARS_NEEDED = {"A01": 2, "A02": 1, "A03": 1, "A04": 2, "A05": 1, "A06": 1, "A07": 1, "A09": 1, "A18": 2,
                "A08": 1, "A19": 0, "A20": 0, "A21": 1}


def _pct(vals: list, v: float) -> float:
    if not vals:
        return None
    return sum(1 for x in vals if x < v) / len(vals)


def _fact_items(x: dict, labels: list) -> list:
    out = []
    for lab in labels:
        for k, r in sorted(((x.get("inputs") or {}).get(lab) or {}).items()):
            out.append(EV.item("VERIFIED FINANCIAL FACT", f"{lab} for the fiscal year ended {r['end']}",
                               source=f"SEC EDGAR 10-K {r.get('accession') or '(accession not recorded)'} ({r.get('concept') or lab})",
                               available_at=r["filed"], value=r["value"], end=r["end"]))
    return out


def _price_item(x: dict, month_end: str) -> dict:
    r = (x.get("metrics") or {}).get("ret12")
    if r is None:
        return EV.item("MISSING EVIDENCE", f"12-month total return of {x.get('symbol')}: not available")
    return EV.item("VERIFIED MARKET OBSERVATION", f"12-month total return of {x.get('symbol')} to {month_end}",
                   source=PRICE_SOURCE, available_at=month_end, value=round(r, 4), same_day_ok=True)


def _anomaly(det, x, panel, observation, magnitude, labels, extra=None, price=True):
    me = panel["month_end"]
    ev = _fact_items(x, labels) + ([_price_item(x, me)] if price else [])
    a = {"detector": det, "detector_name": PR.DETECTORS[det]["name"], "cik": x["cik"], "symbol": x.get("symbol"),
         "name": x.get("name"), "sic": x.get("sic"), "industry_sic2": x.get("industry"), "month": panel["month"], "cutoff": panel["cutoff"],
         "observation": observation, "magnitude": round(float(magnitude), 4), "metrics": _round(x.get("metrics") or {}),
         "fiscal_years": x.get("fye"), "evidence": ev, "alternatives": AR.alternatives(det, x, panel["cutoff"]),
         "identity": x.get("identity")}
    if extra:
        a.update(extra)
    return a


def _round(m: dict) -> dict:
    def r(v):
        if isinstance(v, float):
            return round(v, 4)
        if isinstance(v, list):
            return [r(z) for z in v]
        return v
    return {k: r(v) for k, v in m.items()}


def run(panel: dict, prev_panel: dict = None, stale_concepts: dict = None) -> dict:
    """{'anomalies': [...], 'blocked': {detector: {reason: count}}, 'counts': {...}}"""
    C = panel["companies"]
    panel.setdefault("month_end", _month_end(panel))
    ok = {c: x for c, x in C.items() if x.get("status") == "OK"}
    rets = [x["metrics"]["ret12"] for x in ok.values() if x["metrics"].get("ret12") is not None]
    med_ret = statistics.median(rets) if rets else None
    blocked = {}
    out = []

    def gate(det, x):
        why = AR.blocking(det, x, YEARS_NEEDED.get(det, 1))
        for w in why:
            key = w.split(":")[0]
            blocked.setdefault(det, {}).setdefault(key, 0)
            blocked[det][key] += 1
        return not why

    D = PR.DETECTORS
    for c, x in C.items():
        m = x.get("metrics") or {}
        # A01 revenue acceleration with weak stock performance
        if gate("A01", x):
            g = m["rev_growth"]
            r12 = m.get("ret12")
            if g[0] is not None and g[1] is not None and r12 is not None:
                p = _pct(rets, r12)
                if g[0] >= D["A01"]["growth_min"] and g[0] - g[1] >= D["A01"]["accel_min"] and p <= D["A01"]["ret_pct_max"]:
                    out.append(_anomaly("A01", x, panel, f"revenue growth accelerated from {g[1]:+.0%} to {g[0]:+.0%} while the "
                                        f"stock returned {r12:+.0%} over 12 months (percentile {p:.0%} of the universe)",
                                        g[0] - g[1], ["revenue"], {"ret_percentile": round(p, 3)}))
        # A02 free cash flow improving faster than earnings
        if gate("A02", x):
            f, A = m["fcf"], (x["values"]["assets"] or [None])[0]
            ni = x["values"]["net_income"]
            if None not in (f[0], f[1], ni[0], ni[1]) and A and A > 0:
                gap = ((f[0] - f[1]) - (ni[0] - ni[1])) / A
                if gap >= D["A02"]["gap_min"] and f[0] > 0:
                    out.append(_anomaly("A02", x, panel, f"free cash flow rose by {(f[0] - f[1]) / A:+.1%} of assets against net income's "
                                        f"{(ni[0] - ni[1]) / A:+.1%}", gap, ["ocf", "capex", "net_income", "assets"]))
        # A03 deteriorating earnings quality
        if gate("A03", x):
            ac = m["accruals"]
            ni, ocf = x["values"]["net_income"], x["values"]["ocf"]
            if None not in (ac[0], ac[1], ni[0], ni[1], ocf[0], ocf[1]):
                if ac[0] - ac[1] >= D["A03"]["rise_min"] and ac[0] >= D["A03"]["level_min"] and ni[0] > ni[1] and ocf[0] < ocf[1]:
                    out.append(_anomaly("A03", x, panel, f"accruals rose from {ac[1]:+.1%} to {ac[0]:+.1%} of assets: net income up, "
                                        f"operating cash flow down", ac[0] - ac[1], ["net_income", "ocf", "assets"]))
        # A04 unusual capex increase
        if gate("A04", x):
            cr = m["capex_to_revenue"]
            if None not in cr and (cr[1] + cr[2]) > 0:
                base = (cr[1] + cr[2]) / 2
                if cr[0] >= D["A04"]["ratio_min"] * base and cr[0] >= D["A04"]["level_min"]:
                    out.append(_anomaly("A04", x, panel, f"capex rose to {cr[0]:.1%} of revenue from an average of {base:.1%} in the two "
                                        f"years before", cr[0] / base, ["capex", "revenue"]))
        # A05 deleveraging without valuation improvement
        if gate("A05", x):
            lv, r12 = m["leverage"], m.get("ret12")
            if None not in lv and r12 is not None and med_ret is not None:
                if lv[1] - lv[0] >= D["A05"]["drop_min"] and r12 < med_ret:
                    out.append(_anomaly("A05", x, panel, f"total liabilities fell from {lv[1]:.0%} to {lv[0]:.0%} of assets while the "
                                        f"stock returned {r12:+.0%} (universe median {med_ret:+.0%})", lv[1] - lv[0],
                                        ["liabilities", "assets"]))
        # A06 significant dilution
        if gate("A06", x):
            dg = m.get("diluted_shares_growth")
            if dg is not None and dg >= D["A06"]["growth_min"]:
                out.append(_anomaly("A06", x, panel, f"diluted weighted-average shares rose {dg:+.0%} in a year (split-adjusted)",
                                    dg, ["shares_wad"]))
        # A07 unexpected margin change
        if gate("A07", x):
            gm, nm = m["gross_margin"], m["net_margin"]
            dg_ = gm[0] - gm[1] if None not in gm[:2] else None
            dn = nm[0] - nm[1] if None not in nm else None
            if (dg_ is not None and abs(dg_) >= D["A07"]["gross_min"]) or (dn is not None and abs(dn) >= D["A07"]["net_min"]):
                txt = []
                if dg_ is not None:
                    txt.append(f"gross margin {gm[1]:.1%} -> {gm[0]:.1%}")
                if dn is not None:
                    txt.append(f"net margin {nm[1]:.1%} -> {nm[0]:.1%}")
                out.append(_anomaly("A07", x, panel, "; ".join(txt), max(abs(dg_ or 0) / D["A07"]["gross_min"], abs(dn or 0) / D["A07"]["net_min"]),
                                    ["revenue", "gross_profit", "cogs", "net_income"], price=False))
        # A18 business model transition
        if gate("A18", x):
            gm = m["gross_margin"]
            g = m["rev_growth"]
            if None not in gm and g[0] is not None and g[0] > 0 and abs(gm[0] - gm[2]) >= D["A18"]["gross_min"]:
                out.append(_anomaly("A18", x, panel, f"gross margin moved from {gm[2]:.1%} to {gm[0]:.1%} over two years while revenue "
                                    f"grew {g[0]:+.0%} in the latest year", abs(gm[0] - gm[2]) / D["A18"]["gross_min"],
                                    ["revenue", "gross_profit", "cogs"], price=False))
        # amendment 3: detectors on FB69.2's coverage extract (only where the panel carries it)
        cv = x.get("cov") or {}
        if cv:
            g0 = (m.get("rev_growth") or [None])[0]
            if gate("A08", x) and g0 is not None:
                c0, c1, s0, s1 = cv.get("ccc_0"), cv.get("ccc_1"), cv.get("dso_0"), cv.get("dso_1")
                hit = None
                if None not in (c0, c1) and c0 - c1 >= D["A08"]["ccc_rise"] and g0 < D["A08"]["growth_max_ccc"]:
                    hit = (f"cash conversion went from {c1:.0f} to {c0:.0f} days while revenue grew {g0:+.0%}", (c0 - c1) / D["A08"]["ccc_rise"])
                elif None not in (s0, s1) and s0 - s1 >= D["A08"]["dso_rise"] and g0 < D["A08"]["growth_max_dso"]:
                    hit = (f"receivable days went from {s1:.0f} to {s0:.0f} while revenue grew {g0:+.0%}", (s0 - s1) / D["A08"]["dso_rise"])
                if hit:
                    out.append(_anomaly("A08", x, panel, hit[0], hit[1], ["revenue", "cogs", "cov:ar", "cov:inv", "cov:ap"], price=False))
            if gate("A19", x):
                sh, da = cv.get("debt_due_24m_share"), cv.get("debt_to_assets")
                if None not in (sh, da) and sh >= D["A19"]["due_share_min"] and da >= D["A19"]["debt_assets_min"]:
                    out.append(_anomaly("A19", x, panel, f"{sh:.0%} of long-term debt is due within 24 months; long-term debt is {da:.0%} of assets",
                                        sh / D["A19"]["due_share_min"], ["assets", "cov:ltd", "cov:due1", "cov:due2"]))
            if gate("A20", x):
                f0, sbc, sr = (m.get("fcf") or [None])[0], cv.get("sbc"), cv.get("sbc_to_revenue")
                if None not in (f0, sbc, sr) and 0 < f0 < sbc and sr >= D["A20"]["sbc_rev_min"]:
                    out.append(_anomaly("A20", x, panel, f"free cash flow {f0 / 1e6:,.0f} million is below stock compensation {sbc / 1e6:,.0f} million "
                                        f"({sr:.0%} of revenue)", sr / D["A20"]["sbc_rev_min"], ["ocf", "capex", "revenue", "cov:sbc"]))
            if gate("A21", x):
                br, dg = cv.get("buybacks_to_revenue"), m.get("diluted_shares_growth")
                if None not in (br, dg) and br >= D["A21"]["buyback_rev_min"] and dg >= D["A21"]["shares_growth_min"]:
                    out.append(_anomaly("A21", x, panel, f"buybacks were {br:.1%} of revenue, yet diluted shares rose {dg:+.1%}",
                                        br / D["A21"]["buyback_rev_min"], ["revenue", "shares_wad", "cov:buyback"]))
    # A09 company vs industry divergence
    by_ind = {}
    for c, x in ok.items():
        m = x["metrics"]
        if x.get("industry") and m["rev_growth"][0] is not None and m.get("ret12") is not None:
            by_ind.setdefault(x["industry"], []).append(x)
    ind_stats = {}
    for ind, xs in by_ind.items():
        if len(xs) < D["A09"]["min_peers"]:
            continue
        mg = statistics.median(x["metrics"]["rev_growth"][0] for x in xs)
        mr = statistics.median(x["metrics"]["ret12"] for x in xs)
        ind_stats[ind] = {"peers": len(xs), "median_growth": round(mg, 4), "median_ret12": round(mr, 4)}
        for x in xs:
            if not gate("A09", x):
                continue
            g, r = x["metrics"]["rev_growth"][0], x["metrics"]["ret12"]
            gg, rg = g - mg, r - mr
            if (gg >= D["A09"]["growth_gap"] and rg <= -D["A09"]["ret_gap"]) or (gg <= -D["A09"]["growth_gap"] and rg >= D["A09"]["ret_gap"]):
                out.append(_anomaly("A09", x, panel, f"revenue growth {g:+.0%} vs industry median {mg:+.0%} (SIC {ind}, {len(xs)} peers), "
                                    f"12-month return {r:+.0%} vs {mr:+.0%}", abs(gg) + abs(rg), ["revenue"],
                                    {"industry": ind_stats[ind], "direction": "fundamentals ahead of price" if gg > 0 else "price ahead of fundamentals"}))
    # A17 industry-wide valuation compression (needs the panel 12 months before)
    ind_val = {}
    if prev_panel is not None:
        def ey_by(p):
            r = {}
            for x in p["companies"].values():
                m = x.get("metrics") or {}
                if x.get("status") == "OK" and m.get("earnings_yield") is not None and m["earnings_yield"] > 0 and x.get("industry") \
                        and m["rev_growth"][0] is not None:
                    r.setdefault(x["industry"], []).append((m["earnings_yield"], m["rev_growth"][0]))
            return r
        now_, before = ey_by(panel), ey_by(prev_panel)
        for ind in sorted(set(now_) & set(before)):
            a, b = now_[ind], before[ind]
            if len(a) < D["A17"]["min_peers"] or len(b) < D["A17"]["min_peers"]:
                continue
            ea, eb = statistics.median(e for e, _ in a), statistics.median(e for e, _ in b)
            ga, gb = statistics.median(g for _, g in a), statistics.median(g for _, g in b)
            ind_val[ind] = {"ey_now": round(ea, 4), "ey_before": round(eb, 4), "growth_now": round(ga, 4), "growth_before": round(gb, 4),
                            "peers_now": len(a), "peers_before": len(b)}
            if ea - eb >= D["A17"]["ey_rise_min"] and ga >= gb:
                out.append({"detector": "A17", "detector_name": D["A17"]["name"], "cik": None, "symbol": None,
                            "name": f"industry SIC {ind}", "industry_sic2": ind, "month": panel["month"], "cutoff": panel["cutoff"],
                            "observation": f"median earnings yield of SIC {ind} rose from {eb:.1%} to {ea:.1%} over 12 months while "
                                           f"median revenue growth went from {gb:+.0%} to {ga:+.0%}",
                            "magnitude": round(ea - eb, 4), "metrics": ind_val[ind], "evidence": [
                                EV.item("VERIFIED FINANCIAL FACT", f"median earnings yield and revenue growth of {len(a)} profitable SIC {ind} "
                                        f"companies in FB40's universe", source="SEC EDGAR 10-K first-filed values (FB69.1 v2.1) and "
                                        + PRICE_SOURCE, available_at=panel["cutoff"], value=ind_val[ind], same_day_ok=True)],
                            "alternatives": [{"kind": "composition change", "evidence": f"{len(b)} -> {len(a)} peers",
                                              "test": "repeat on the companies present both times"}], "identity": None})
    return {"anomalies": out, "blocked": blocked, "industry_stats": ind_stats, "industry_valuation": ind_val,
            "counts": {d: sum(1 for a in out if a["detector"] == d) for d in D},
            "companies": len(C), "usable": len(ok), "median_ret12": med_ret,
            "status_counts": {s: sum(1 for x in C.values() if x.get("status") == s) for s in ("OK", "STALE", "MISSING")}}


def _month_end(panel):
    from tools import factor_data as FD
    return FD.month_end(panel["month"]).isoformat()


def market(series: dict, month: str) -> list:
    """A11 / A12 on FRED monthly series {id: {month: value}}: the month's change against the previous 60 months'."""
    out = []
    for det, sid in (("A11", "BAA10Y"), ("A12", "DFII10")):
        s = series.get(sid) or {}
        ms = sorted(m for m in s if m <= month)
        if len(ms) < 62 or ms[-1] != month:
            out.append({"detector": det, "status": "INSUFFICIENT DATA", "series": sid, "months": len(ms)})
            continue
        ch = [s[ms[i]] - s[ms[i - 1]] for i in range(1, len(ms))]
        hist, last = ch[-61:-1], ch[-1]
        sd = statistics.pstdev(hist)
        z = last / sd if sd else 0.0
        rec = {"detector": det, "detector_name": PR.DETECTORS[det]["name"], "series": sid, "series_name": PR.FRED.get(sid),
               "month": month, "change_bp": round(last * 100, 1), "z": round(z, 2), "sd_bp": round(sd * 100, 1)}
        rec["fires"] = abs(z) >= PR.DETECTORS[det]["z_min"]
        out.append(rec)
    return out
