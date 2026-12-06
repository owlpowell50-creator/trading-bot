"""
facts.py - FB40's first-filed lists rebuilt from raw SEC facts, with the accession and class of every value, and the
corrected lists (standard library + tools/factor_data.py, imported read-only).

A filer's inputs are kept as a "rawlite" record built once from its companyfacts and submissions documents:
  facts  every annual-form fact of FB40's concepts (every form for the share counts), in companyfacts order:
         [concept index, start, end, value, filed, accession, form]
  acc    every accession among the filer's us-gaap facts: [form, None, filed, has revenue, has assets, revenue > 0,
         latest period end, has a sector revenue line (bank interest income, insurance premiums, REIT lease income)]
  cand   annual facts of revenue-like concepts outside FLOW["revenue"] (the stale-concept check)
  ident  tools/fb691/classify.identity(submissions)
derive(rawlite, at) then gives, as known at `at` (None = all): the class of every value, FB40's v1 lists (identical to
factor_data.extract on the same document - checked for every filer in secdata.py), the corrected lists (usable classes
only), the date the filer became a known operating company, and the quality checks of Phase 7.
"""
from __future__ import annotations

import re
from datetime import date

from tools import factor_data as FD
from tools.fb691 import classify as CL

LABELS = list(FD.FLOW) + list(FD.INSTANT)
REV = set(FD.FLOW["revenue"])
# a sector's own revenue line, for the OPERATING TEST only (never a factor input; amendment 12): banks report interest
# income, insurers premiums, REITs lease income, often without any FB40 revenue concept for years
SECTOR_REV = {"InterestAndDividendIncomeOperating", "InterestAndFeeIncomeLoansAndLeases",                    # banks
              "PremiumsEarnedNet", "PremiumsEarnedNetPropertyAndCasualty", "PremiumsEarnedNetLife",           # insurers
              "OperatingLeaseLeaseIncome", "OperatingLeasesIncomeStatementLeaseRevenue", "RealEstateRevenueNet"}  # REITs
REV_LIKE = re.compile(r"Revenue|Sales")
NOT_TOTAL = re.compile(r"Cost|Deferred|Unbilled|Receivable|Tax|Expense|Allowance|Payable|Proceeds|Gain|Loss|Unearned|"
                       r"Liabilit|Discontinued|Percent|Number|Remaining|PerShare|IncreaseDecrease|Backlog|Obligation|"
                       r"Return|Discount|Interest|Reserve|Asset|Impairment|Commission|Royalt|Segment|Intersegment|"
                       r"Related|Affiliate|Other|Excise|Concentration|Recogni|Performance|Adjustment|Lease")
SHARE_LOW, SHARE_HIGH = 0.5, 2.0


# ------------------------------------------------------------------------------------------------ rawlite
def rawlite(cf: dict, ident: dict, full: bool = True) -> dict:
    """full=False keeps only the facts (enough to rebuild FB40's v1 lists: the parity check of filers FB40 cannot hold)."""
    facts = cf.get("facts") or {}
    g = facts.get("us-gaap") or {}
    out = {"facts": {}, "acc": {}, "cand": {}, "ident": ident, "entity": cf.get("entityName") or ""}
    for label, concepts in {**FD.FLOW, **FD.INSTANT}.items():
        rows = []
        for i, c in enumerate(concepts):
            for o in ((g.get(c) or {}).get("units") or {}).get("USD") or []:
                if o.get("form") in FD.ANNUAL:
                    rows.append([i, o.get("start"), o.get("end"), o.get("val"), o.get("filed"), o.get("accn"), o.get("form")])
        if rows:
            out["facts"][label] = rows
    for label, tax, c in FD.SHARES:
        rows = [[0, o.get("start"), o.get("end"), o.get("val"), o.get("filed"), o.get("accn"), o.get("form")]
                for o in (((facts.get(tax) or {}).get(c) or {}).get("units") or {}).get("shares") or []]
        if rows:
            out["facts"][label] = rows
    if not full:
        return out
    acc = out["acc"]
    for c, d in g.items():
        rv, asr, srv = c in REV, c == "Assets", c in SECTOR_REV
        cand = REV_LIKE.search(c) and not rv and not NOT_TOTAL.search(c)
        for unit, obs in (d.get("units") or {}).items():
            for o in obs:
                a = o.get("accn")
                if not a:
                    continue
                m = acc.get(a)
                if m is None:
                    m = acc[a] = [o.get("form"), None, o.get("filed"), 0, 0, 0, "", 0]
                e = o.get("end") or ""
                if e > m[6]:
                    m[6] = e
                if rv and o.get("val") is not None:
                    m[3] = 1
                    if o["val"] > 0:
                        m[5] = 1
                if asr and o.get("val") is not None:
                    m[4] = 1
                if srv and o.get("val") is not None:
                    m[7] = 1
                if cand and unit == "USD" and o.get("form") in FD.ANNUAL and o.get("start") and o.get("val") is not None:
                    try:
                        dur = (date.fromisoformat(o["end"]) - date.fromisoformat(o["start"])).days
                    except (TypeError, ValueError):
                        continue
                    if 330 <= dur <= 400:
                        out["cand"].setdefault(c, []).append([o["end"], o["val"], o.get("filed"), a, o.get("form")])
    return out


def from_pit_store(doc: dict) -> dict:
    """A rawlite record from a PROJECT REALITY point-in-time file (state/reality/pit/CIK*.json): its records carry the
    same fields as companyfacts (concept, period, value, filed, accession, form) and its filing list the report dates."""
    cf = {"facts": {}, "entityName": doc.get("entity")}
    for r in doc.get("records") or []:
        tax, c = r["concept"].split(":", 1)
        unit = r.get("unit") or "USD"
        cf["facts"].setdefault(tax, {}).setdefault(c, {"units": {}})["units"].setdefault(unit, []).append(
            {"start": r.get("period_start"), "end": r.get("period_end"), "val": r.get("value"), "filed": r.get("filed"),
             "accn": r.get("accession"), "form": r.get("form"), "fy": r.get("fy"), "fp": r.get("fp")})
    F = doc.get("filings") or {}
    rows = sorted(F.items(), key=lambda kv: kv[1].get("accepted_raw") or "", reverse=True)
    sub = {"cik": doc.get("cik"), "name": doc.get("entity"), "sic": doc.get("sic"), "formerNames": doc.get("formerNames") or [],
           "filings": {"recent": {"accessionNumber": [a for a, _ in rows], "form": [f.get("form") for _, f in rows],
                                  "filingDate": [f.get("filed") for _, f in rows], "reportDate": [f.get("report_date") for _, f in rows],
                                  "acceptanceDateTime": [f.get("accepted_raw") for _, f in rows], "items": [f.get("items") for _, f in rows]}}}
    return rawlite(cf, CL.identity(sub))


# ------------------------------------------------------------------------------------------------ lists
def _lists(rl: dict, keep=None) -> tuple:
    """factor_data.extract's lists from the rawlite facts that pass keep(row, label); with their provenance
    {label: {end: [accession, concept, form, filed]}}. keep=None gives exactly extract(cf)."""
    out, prov = {}, {}
    F = rl["facts"]
    for label, concepts in {**FD.FLOW, **FD.INSTANT}.items():
        rows = F.get(label) or []
        flow = label in FD.FLOW
        merged, src = {}, {}
        for i, c in enumerate(concepts):
            units = [{"start": r[1], "end": r[2], "val": r[3], "filed": r[4], "form": r[6], "accn": r[5]}
                     for r in rows if r[0] == i and (keep is None or keep(r, label))]
            if not units:
                continue
            for end, v in FD._first_filed(units, flow).items():   # noqa: SLF001 - the frozen selection itself
                cur = merged.get(end)
                if cur is None or v[2] < cur[2]:
                    merged[end] = list(v)
                    src[end] = (c, units)
        if merged:
            out[label] = sorted(merged.values())
            prov[label] = {end: _prov(units, end, merged[end], flow, c) for end, (c, units) in src.items()}
    for label, _, c in FD.SHARES:
        by_end, pv = {}, {}
        for r in F.get(label) or []:
            if keep is not None and not keep(r, label):
                continue
            end, filed, val = r[2], r[4], r[3]
            if not end or not filed or not val or val <= 0:
                continue
            if c == "WeightedAverageNumberOfDilutedSharesOutstanding":
                st = r[1]
                if not st:
                    continue
                try:
                    if not 80 <= (date.fromisoformat(end) - date.fromisoformat(st)).days <= 400:
                        continue
                except ValueError:
                    continue
            cur = by_end.get(end)
            if cur is None or filed < cur[2]:
                by_end[end] = [end, float(val), filed]
                pv[end] = [r[5], c, r[6], filed]
        if by_end:
            out[label] = sorted(by_end.values())
            prov[label] = pv
    return out, prov


def _prov(units, end, v, flow, concept):
    for o in units:          # the observation factor_data._first_filed kept: the first, in order, with that end and date
        if o.get("form") not in FD.ANNUAL or o.get("end") != end or o.get("filed") != v[2] or o.get("val") is None:
            continue
        st = o.get("start")
        if flow:
            try:
                if not st or not 330 <= (date.fromisoformat(end) - date.fromisoformat(st)).days <= 400:
                    continue
            except ValueError:
                continue
        elif st:
            continue
        if float(o["val"]) == v[1]:
            return [o.get("accn"), concept, o.get("form"), v[2]]
    return [None, concept, None, v[2]]


# ------------------------------------------------------------------------------------------------ derive
def derive(rl: dict, at: str = None, verified: dict = None, share_check: bool = False) -> dict:
    """Everything FB69.1 needs about one filer, as known at `at` (ISO date; None = the whole record).

    verified: "auto" (v2.1) = the revenue-like concepts verified, as known at `at`, as this filer's own total revenue;
    share_check: drop cover / balance-sheet share counts inconsistent with the diluted average (v2.1)."""
    ident = rl["ident"]
    comb = CL.combination(ident, at)
    acc = rl["acc"]
    cut = at[:10] if at else None
    vis = (lambda r: (r[4] or "") < cut) if cut else (lambda r: True)
    maxend = {a: m[6] for a, m in acc.items()}
    posrev = {a: bool(m[5]) for a, m in acc.items()}
    fc = {}

    def fclass(a):
        if a not in fc:
            fc[a] = CL.filing_class(a, comb, ident, maxend, posrev)
        return fc[a]

    def cls(r, label):
        return CL.fact_class(r[2] or "", fclass(r[5]), comb, cover_shares=label == "shares_dei")

    v1, p1 = _lists(rl, keep=(lambda r, label: vis(r)) if cut else None)
    v2, p2 = _lists(rl, keep=lambda r, label: vis(r) and cls(r, label) in CL.USABLE)
    # the class of every value v1 selected
    v1_cls = {label: {end: cls([None, None, end, None, p[3], p[0], p[2]], label) for end, p in pv.items()}
              for label, pv in p1.items()}
    counts = {}
    for label, rows in rl["facts"].items():
        for r in rows:
            if vis(r):
                k = cls(r, label)
                counts.setdefault(label, {}).setdefault(k, 0)
                counts[label][k] += 1
    # operating status: revenue and total assets public in the filer's own (usable) reports, or an IPO prospectus
    usable_acc = [(m[2], m[3] or (m[7] if len(m) > 7 else 0), m[4]) for a, m in acc.items()
                  if m[2] and (not cut or m[2] < cut) and fclass(a) in ("continuous", "registrant")]
    fr = min((f for f, h, _ in usable_acc if h), default=None)
    fa = min((f for f, _, h in usable_acc if h), default=None)
    facts_op = max(fr, fa) if fr and fa else None
    ipo = ident.get("ipo_prospectus")
    ipo = ipo[:10] if ipo and (not cut or ipo[:10] < cut) else None
    if comb["kind"] == "continuous":
        # revenue AND total assets public in the filer's own reports (FB40's operating test, as known then). An IPO
        # prospectus is NOT enough: the shortcut min(facts, prospectus) admitted a filer only because its revenue facts
        # existed LATER - the look-ahead the truncation test found (amendment 4); the prospectus date stays as information
        op = facts_op
    elif comb["kind"] == "combined":
        op = max(comb["known_at"][:10], facts_op) if facts_op else None
    else:
        op = None
    out = {"comb": comb, "v1": v1, "p1": p1, "v1_class": v1_cls, "v2": v2, "p2": p2, "class_counts": counts,
           "operating": {"first_revenue_fact": fr, "first_assets_fact": fa, "facts": facts_op, "ipo_prospectus": ipo, "op": op},
           "first_registrant_month": CL.first_registrant_month(comb)}
    # ---- Phase 7A: revenue-like concepts outside the map, verified against the mapped revenue where both exist
    out["stale"] = stale_concepts(rl, v1, cut)
    if verified == "auto":
        verified = {"revenue": [x for x in out["stale"] if x.get("evidence_public")]}
    entries = (verified or {}).get("revenue") or []
    bounds = sorted({x["contradiction_public"] for x in entries if x.get("contradiction_public")})
    windows = [("0000", [x for x in entries])] + [(b, [x for x in entries if not x.get("contradiction_public") or x["contradiction_public"] > b])
                                                 for b in bounds]
    per, flags = [], []
    for frm, act in windows:          # a concept counts from its evidence until a contradiction was public (amendment 7)
        lists, prov = fill_verified(rl, v2, p2, {"revenue": act}, vis, cls) if act else (v2, p2)
        lists, prov, zs = unshadow_zero(rl, lists, prov, vis, cls)
        if frm == "0000":
            out["zero_shadows"] = zs
        if share_check:
            lists, fl, st = check_shares(lists, prov)
            if frm == "0000":
                flags, out["share_stats"] = fl, st
        per.append([frm, lists])
        if frm == "0000":
            out["p21"] = prov
    if share_check or entries:
        out["v21"] = per[0][1] if len(per) == 1 else per
        out["share_flags"] = flags
    return out


def stale_concepts(rl: dict, v1: dict, cut: str = None) -> list:
    """Revenue-like concepts outside FLOW["revenue"] that carry a fiscal year's revenue EARLIER than the mapped concepts
    (or where the mapped ones have none): the stale-concept case. Each is checked against the mapped revenue in the years
    both report: equal -> verified from the day both figures were public; different -> contradicted from that day."""
    mapped = {e: (v, f) for e, v, f in v1.get("revenue") or [] if not cut or f < cut}
    out = []
    for c, rows in (rl.get("cand") or {}).items():
        rows = [r for r in rows if not cut or (r[2] or "") < cut]
        if not rows:
            continue
        first = {}
        for r in rows:
            if r[0] not in first or (r[2] or "") < first[r[0]]:
                first[r[0]] = r[2]

        def mapped_filed(e):
            hits = [(abs(_d(e, m)), mv[1]) for m, mv in mapped.items() if abs(_d(e, m)) <= 20]
            return min(hits)[1] if hits else None
        fills = sorted(e for e, f in first.items() if mapped_filed(e) is None or mapped_filed(e) > f)
        if not fills:
            continue
        same, diff, when, against = [], [], [], []
        for e, (v, vf) in mapped.items():
            vals = [(float(r[1]), r[2]) for r in rows if abs(_d(e, r[0])) <= 3]
            if not vals:
                continue
            eq = [f for x, f in vals if abs(x - v) <= max(1.0, 1e-6 * abs(v))]
            if eq:
                same.append(e)
                when.append(max(min(eq), vf))      # both figures public: the equivalence is known from then
            else:
                diff.append(e)
                against.append(max(min(f for _, f in vals), vf))   # the contradiction is known from then
        ev = min(when) if when else None
        con = min(against) if against else None
        status = ("verified: equal to the mapped revenue in " + ", ".join(sorted(same)[-3:]) if same and not diff else
                  "rejected: differs from the mapped revenue in " + ", ".join(sorted(diff)[-3:]) if diff else
                  "unverified: no year reported under both concepts")
        if ev and con and ev < con:
            status = f"verified from {ev} until contradicted on {con} (" + status + ")"
        out.append({"concept": c, "fills": fills, "status": status, "overlap_equal": sorted(same),
                    "overlap_different": sorted(diff), "evidence_public": ev if ev and (not con or ev < con) else None,
                    "contradiction_public": con})
    return out


def fill_verified(rl, v2, p2, verified, vis, cls):
    """A verified equivalent joins FB40's first-filed merge as the lowest-priority revenue concept, available from its
    own filing or from the day the equivalence was public, whichever is later: for a fiscal year it supplies the value
    only when no mapped value was public by then (amendment 7: deciding that with mapped values filed LATER was a
    look-ahead)."""
    out = {k: [list(x) for x in v] for k, v in v2.items()}
    prov = {k: dict(v) for k, v in p2.items()}
    for label, entries in verified.items():
        for x in entries:
            c, ev = x["concept"], x["evidence_public"]
            rows = [r for r in (rl.get("cand") or {}).get(c, [])
                    if vis([None, None, r[0], r[1], r[2], r[3], r[4]]) and cls([None, None, r[0], r[1], r[2], r[3], r[4]], label) in CL.USABLE]
            first = {}
            for e, v, f, a, form in rows:
                if e not in first or f < first[e][2]:
                    first[e] = [e, float(v), f, a, form]
            for e, y in sorted(first.items()):
                u = max(y[2], ev)
                cur = out.get(label) or []
                near = [r for r in cur if abs(_d(e, r[0])) <= 20]
                if near and min(r[2] for r in near) <= u:
                    continue                                   # a mapped value was public first: first filed wins
                gone = {r[0] for r in near}
                out[label] = [r for r in cur if r[0] not in gone] + [[e, y[1], u]]
                prov[label] = {k: v for k, v in (prov.get(label) or {}).items() if k not in gone}
                prov[label][e] = [y[3], c + " (verified equivalent)", y[4], u]
        if label in out:
            out[label] = sorted(out[label])
    return out, prov


def unshadow_zero(rl: dict, lists: dict, prov: dict, vis, cls) -> tuple:
    """A revenue of 0 that FB40's merge picked (the earlier concept wins a tie) while another mapped revenue concept in
    the SAME filing reports a positive figure for the same year (Flowserve FY2016-2019, found by BOT 2's FB68): the zero
    is a shadow, an invalid observation, not the company's revenue. v2.1 uses the positive figure of that filing (same
    filing, same availability: nothing earlier or later enters); a 0 with no such twin stays 0 (a real zero)."""
    rows = [r for r in rl["facts"].get("revenue") or [] if vis(r) and cls(r, "revenue") in CL.USABLE]
    out = {k: [list(x) for x in v] for k, v in lists.items()}
    pv = {k: dict(v) for k, v in prov.items()}
    flags = []
    for i, (e, v, f) in enumerate(out.get("revenue") or []):
        if v != 0:
            continue
        acc = ((pv.get("revenue") or {}).get(e) or [None])[0]
        alts = []
        for r in rows:
            if r[2] != e or r[5] != acc or not r[3] or r[3] <= 0 or not r[1]:
                continue
            try:
                if 330 <= _d(r[1], r[2]) <= 400:
                    alts.append(r)
            except ValueError:
                continue
        if alts:
            b = min(alts, key=lambda r: r[0])                  # the earliest concept of the map that has the figure
            out["revenue"][i] = [e, float(b[3]), f]
            pv.setdefault("revenue", {})[e] = [acc, FD.FLOW["revenue"][b[0]] + " (zero shadow replaced)", b[6], f]
            flags.append([e, FD.FLOW["revenue"][b[0]], b[3], acc])
    return out, pv, flags


def check_shares(lists: dict, prov: dict) -> tuple:
    """Cover and balance-sheet share counts checked against the diluted weighted average of the latest period that ended
    up to 200 days before and was filed no later. A count below half the average is not used: the multi-class symptom
    (one class of several). A gap of about 1,000x either way is a scale mismatch (one of the two tagged in thousands):
    kept, labelled, and left to FB40's own turnover guard. A count above twice the average (issuance, or a mis-scaled
    average) is kept and labelled. A count with no average to compare is kept, unverified. Nothing is estimated."""
    wad = sorted(lists.get("shares_wad") or [])
    out = {k: [list(x) for x in v] for k, v in lists.items()}
    flags, stats = [], {"consistent": 0, "dropped: below half the diluted average": 0, "kept: 1,000x scale mismatch": 0,
                        "kept: above twice the diluted average": 0, "kept: no average to compare": 0}
    for label in ("shares_dei", "shares_cs"):
        keep = []
        for end, val, filed in lists.get(label) or []:
            ref = [w for w in wad if -10 <= _d(w[0], end) <= 200 and w[2] <= filed]   # period ended <=200 days before
            if not ref:
                keep.append([end, val, filed])
                stats["kept: no average to compare"] += 1
                continue
            w = max(ref, key=lambda x: x[0])
            ratio = val / w[1] if w[1] else None
            if ratio is None or SHARE_LOW <= ratio <= SHARE_HIGH:
                keep.append([end, val, filed])
                stats["consistent"] += 1
            elif 0.0005 <= ratio <= 0.002 or 500 <= ratio <= 2000:
                keep.append([end, val, filed])
                stats["kept: 1,000x scale mismatch"] += 1
                flags.append([label, end, val, w[1], round(ratio, 4), "kept: 1,000x scale mismatch"])
            elif ratio > SHARE_HIGH:
                keep.append([end, val, filed])
                stats["kept: above twice the diluted average"] += 1
                flags.append([label, end, val, w[1], round(ratio, 4), "kept: above twice the diluted average"])
            else:
                stats["dropped: below half the diluted average"] += 1
                flags.append([label, end, val, w[1], round(ratio, 4), "dropped: below half the diluted average (one class of several?)"])
        if keep:
            out[label] = keep
        else:
            out.pop(label, None)
    return out, flags, stats


def _d(a: str, b: str) -> int:
    """days from a to b"""
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
