"""
report.py - the affected-company registry, the data-quality report (Phase 7) and their summaries.

A registry entry is a SUPPORTED defect only when FB40 actually read a shell's value or the shell's trading in a formation
month in which the filer was in the universe (from the stock-month audit); a former shell FB40 never read is listed as
"exposure only". Every entry keeps the original and the correct source records (accession, value, filing date, class).
"""
from __future__ import annotations

from collections import Counter

SHELLISH = {"shell", "unresolved"}
SECTORS = [("bank", lambda s: 6020 <= s <= 6199), ("insurance", lambda s: 6311 <= s <= 6411),
           ("real estate (REIT)", lambda s: s == 6798), ("utility", lambda s: 4900 <= s <= 4991),
           ("biotech / pharma", lambda s: s in (2834, 2835, 2836, 8731))]


def sector_of(sic) -> str:
    try:
        s = int(sic or 0)
    except ValueError:
        return "other"
    for name, f in SECTORS:
        if f(s):
            return name
    return "other"


def symbols_of(meta: dict) -> dict:
    out = {}
    for sym, m in meta.items():
        out.setdefault(str(m["cik"]), []).append(sym)
    return out


def registry(filers: dict, stock_months: list, meta: dict) -> dict:
    syms = symbols_of(meta)
    by_cik = {}
    for r in stock_months:
        by_cik.setdefault(str(r["cik"]), []).append(r)
    entries = []
    for c, f in sorted(filers.items(), key=lambda kv: int(kv[0])):
        comb = f["comb"]
        if comb["kind"] == "continuous":
            continue
        frm = f.get("frm")
        rows = sorted(by_cik.get(c, []), key=lambda r: r["month"])
        used, prices, vol = {}, [], []
        for r in rows:
            if not r.get("v1f"):
                continue                                       # not in the v1 universe that month
            if r.get("identity_period", "").startswith("operating company before"):
                pass                                           # its own trading and reports, before the change was public
            elif frm is None or r["month"] < frm:
                prices.append(r["month"])                      # in the universe on the shell's trading
            elif r["v1f"]["inputs"].get("vol12") and _months_between(frm, r["month"]) < 12:
                vol.append(r["month"])                         # volatility window reached back into the shell's trading
            for k, x in (r.get("records_v1") or {}).items():
                if k == "shares" or x.get("class") not in SHELLISH:
                    continue
                key = (k, x["end"])
                u = used.setdefault(key, {"label": k, "fiscal_year_end": x["end"], "original": {k2: x.get(k2) for k2 in
                                          ("value", "accession", "filed", "concept", "class")}, "months": [], "correct_then": {}})
                u["months"].append(r["month"])
                v2 = (r.get("records_v2") or {}).get(k)
                u["correct_then"][r["month"]] = ({k2: v2.get(k2) for k2 in ("value", "accession", "filed", "concept")}
                                                 if v2 and v2["end"] == x["end"] else
                                                 {"status": "UNRESOLVED", "why": "no registrant presentation of that year public yet"})
        # the correct record of each affected year, as finally presented (first filed among usable classes)
        corr = []
        for (k, end), u in sorted(used.items()):
            lab = "revenue" if k == "revenue_prior_year" else k
            p = ((f.get("p2") or {}).get(lab) or {}).get(end)
            val = next((x[1] for x in _lists_of(f["v2"]).get(lab, []) if x[0] == end), None)
            corr.append({"label": k, "fiscal_year_end": end, "value": val, "accession": p[0] if p else None,
                         "filed": p[3] if p else None, "concept": p[1] if p else None,
                         "status": "presented by the registrant" if p else "UNRESOLVED: never presented by the registrant"})
        names_before = [n["name"] for n in (f["ident"].get("former_names") or []) if comb.get("closing") and (n.get("to") or "") <= comb["closing"][:10] + "~"]
        acc_pred = _first_predecessor(f)
        defect = bool(used or prices or vol)
        months = sorted({m for u in used.values() for m in u["months"]} | set(prices) | set(vol))
        entries.append({
            "cik": int(c), "company": f.get("entity") or f["ident"].get("name"), "symbols": sorted(syms.get(c, [])),
            "canonical_identity": {"cik": int(c), "current_name": f["ident"].get("name"), "sic": f["ident"].get("sic"),
                                   "former_names": f["ident"].get("former_names")},
            "kind": comb["kind"] + (" (an operating company before it became a shell)" if (f.get("info") or {}).get("operating_before") else ""),
            "evidence": comb.get("basis"), "merger_date": comb.get("closing"),
            "merger_public": comb.get("known_at"), "merger_accession": comb.get("accession"), "notes": comb.get("notes"),
            "reporting_predecessor": names_before or ([f["ident"].get("name")] if comb["kind"] == "shell" else []),
            "accounting_predecessor": acc_pred,
            "periods_affected": sorted({u["fiscal_year_end"] for u in used.values()}),
            "metrics_affected": sorted({u["label"] for u in used.values()}),
            "original_source_records": [{"label": u["label"], "fiscal_year_end": u["fiscal_year_end"], **u["original"],
                                         "fb40_months_read": u["months"]} for _, u in sorted(used.items())],
            "correct_source_records": corr,
            "correct_at_the_time": {f"{u['label']} {u['fiscal_year_end']}": u["correct_then"] for _, u in sorted(used.items())},
            "universe_months_on_shell_trading": prices, "months_with_volatility_from_shell_trading": vol,
            "fb40_months_affected": months, "supported_defect": defect,
            "classification": "SUPPORTED DEFECT: FB40 read the shell's data" if defect else "EXPOSURE ONLY: FB40 never read the shell's data",
            "validation_status": "CLASSIFIED (rule and EDGAR evidence); independent re-derivation pending",
            "class_counts": f.get("class_counts"), "first_registrant_month": frm, "operating": f.get("operating")})
    k = Counter(e["classification"].split(":")[0] for e in entries)
    return {"class_version": filers and next(iter(filers.values()))["comb"]["version"], "filers_classified": len(filers),
            "former_shells": len(entries), "supported_defects": k.get("SUPPORTED DEFECT", 0), "exposure_only": k.get("EXPOSURE ONLY", 0),
            "by_kind": dict(Counter(e["kind"] for e in entries)), "by_evidence": dict(Counter(e["evidence"] for e in entries)),
            "fields": ["company", "canonical_identity", "merger_date", "reporting_predecessor", "accounting_predecessor",
                       "periods_affected", "metrics_affected", "original_source_records", "correct_source_records",
                       "validation_status"],
            "entries": entries}


def _lists_of(v2):
    return v2[-1][1] if isinstance(v2, list) else v2


def _first_predecessor(f: dict) -> dict:
    """The first registrant filing that presented the operating company's pre-closing history (accounting predecessor)."""
    best = None
    closing = (f.get("comb") or {}).get("closing")
    if not closing:
        return {"status": "no closing (still a shell)"}
    for lab, pv in (f.get("p2") or {}).items():
        for end, p in pv.items():
            if end < closing and p[0] and (best is None or p[3] < best[3]):
                best = p
    if not best:
        return {"status": "no pre-closing year presented by the registrant in annual data"}
    rd = (f["ident"].get("report_dates") or {}).get(best[0])
    return {"first_presented_in": best[0], "form": best[2], "filed": best[3], "report_period": rd[1] if rd else None,
            "meaning": "the operating company whose history the registrant presents (named in that filing)"}


def _months_between(a: str, b: str) -> int:
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def quality(filers: dict, D: dict, res: dict) -> dict:
    """Phase 7: stale concepts, revenue states, share counts, sector applicability, over the filers FB40 can hold."""
    stale = []
    for c, f in filers.items():
        for x in f.get("stale") or []:
            stale.append({"cik": int(c), "company": f.get("entity"), **x})
    st = Counter(("verified, later contradicted" if x["status"].startswith("verified from") else x["status"].split(":")[0]) for x in stale)
    rev = Counter()
    for c, f in filers.items():
        L = _lists_of(f["v2"])
        r = L.get("revenue") or []
        ni = {e for e, _, _ in L.get("net_income") or []}
        rev["values"] += len(r)
        rev["zero"] += sum(1 for _, v, _ in r if v == 0)
        rev["negative (invalid)"] += sum(1 for _, v, _ in r if v < 0)
        rev["years with net income but no mapped revenue (missing)"] += sum(1 for e in ni if not any(abs(_dd(e, x[0])) <= 20 for x in r))
        if f["comb"]["kind"] == "shell":
            rev["filers that are shells (not applicable)"] += 1
        zs = f.get("zero_shadows") or []
        rev["zero shadowed by a positive figure in the same filing (invalid; repaired in v2.1)"] += len(zs)
        if zs:
            rev["filers with a zero shadow"] += 1
    shares = Counter()
    top = []
    for c, f in filers.items():
        for k, v in (f.get("share_stats") or {}).items():
            shares[k] += v
        d = [x for x in f.get("share_flags") or [] if x[5].startswith("dropped")]
        if d:
            top.append({"cik": int(c), "company": f.get("entity"), "dropped": len(d), "example": d[-1][:5]})
    sec = Counter(sector_of(f["ident"].get("sic")) for f in filers.values())
    gp = Counter()
    for f in filers.values():
        L = _lists_of(f["v2"])
        s = sector_of(f["ident"].get("sic"))
        if L.get("gross_profit") or (L.get("revenue") and L.get("cogs")):
            gp[s] += 1
    scored = {v: res[v]["diagnostics"]["scored"] for v in res}
    return {
        "A_stale_concepts": {"rule": "a revenue-like concept outside FLOW['revenue'] that carries fiscal years the mapped list "
                                      "lacks (while net income has them) is used only when it equals the mapped revenue in a "
                                      "year both report, from the day that evidence was public (v2.1); otherwise listed",
                             "counts": dict(st),
                             "cases": sorted(stale, key=lambda x: (not x["status"].startswith("verified"), x["status"].split(":")[0], x["cik"]))[:600]},
        "B_revenue_states": {"meaning": {"zero": "reported as 0 (a pre-revenue company); a growth rate from it is undefined, not "
                                                 "infinite", "negative (invalid)": "never a valid total revenue",
                                         "zero shadow (invalid)": "a 0 under one concept while the same filing reports the figure under another (Flowserve)",
                                         "missing": "no mapped revenue for a year the filer reported (see A)",
                                         "not applicable": "a shell has no operating revenue"},
                             "counts": dict(rev),
                             "zero_shadow_cases": sorted([{"cik": int(c), "company": f.get("entity"), "cases": f.get("zero_shadows")}
                                                          for c, f in filers.items() if f.get("zero_shadows")], key=lambda x: x["cik"])[:60]},
        "C_share_counts": {"rule": "a cover or balance-sheet count below half the latest diluted weighted average (filed no later) "
                                   "is not used (one class of several); a ~1,000x gap is a scale mismatch, kept and left to FB40's "
                                   "turnover guard; a count above twice the average is kept and labelled; no count is estimated",
                           "counts": dict(shares),
                           "most_dropped": sorted(top, key=lambda x: -x["dropped"])[:40]},
        "D_sectors": {"filers_by_sector": dict(sec), "with_gross_profit_or_cost_of_revenue": dict(gp),
                      "meaning": "gross profitability and accruals are not defined the same way for banks, insurers and REITs: "
                                 "FB40's F1/F2 leave them unscored (they stay in the universe); not changed here because it "
                                 "would change the factors' definitions, not repair data"},
        "sector_coverage_all_filers": D.get("sector_coverage"),
        "scored_per_year": scored,
    }


def _dd(a: str, b: str) -> int:
    from datetime import date
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
