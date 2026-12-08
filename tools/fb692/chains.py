"""chains.py - GitHub: why FB69.1's point-in-time operating test keeps each filer out, and the verified predecessor
links (FB692-PROTOCOL-1). Network: www.sec.gov (cik-lookup-data.txt) and data.sec.gov (submissions, companyfacts),
both approved hosts; nothing licensed is fetched."""
from __future__ import annotations

import gzip
import json
import os
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from tools import factor_data as FD
from tools.fb691 import build as B
from tools.fb691 import classify as CL
from tools.fb691 import facts as FX
from tools.fb691 import secdata as SD
from tools.fb692 import names as NM
from tools.fb692 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "fb692"
UA = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"
PERIODIC = {"10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT"}
FOREIGN = {"20-F", "40-F", "20-F/A", "40-F/A"}


def _get(url: str, binary: bool = False):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
                time.sleep(0.12)
                return b if binary else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 + 3 * i)
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"unreachable: {url}")


_subs, _cfs = {}, {}


def submissions(cik: str) -> tuple:
    """(main document, older pages) from data.sec.gov."""
    if cik not in _subs:
        main = _get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json") or {}
        pages = []
        for f in ((main.get("filings") or {}).get("files") or []):
            p = _get(f"https://data.sec.gov/submissions/{f['name']}")
            if p:
                pages.append(p)
        _subs[cik] = (main, pages)
    return _subs[cik]


def companyfacts(cik: str) -> dict:
    if cik not in _cfs:
        _cfs[cik] = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json") or {}
    return _cfs[cik]


def filings(cik: str) -> list:
    main, pages = submissions(cik)
    rows = []
    for blk in [(main.get("filings") or {}).get("recent") or {}] + pages:
        for i, form in enumerate(blk.get("form") or []):
            rows.append({"form": form, "filed": (blk.get("filingDate") or [""])[i], "accession": (blk.get("accessionNumber") or [""])[i],
                         "report": (blk.get("reportDate") or [""] * (i + 1))[i]})
    return sorted(rows, key=lambda r: r["filed"])


def names_index(log=print) -> dict:
    """{first name token: {cik: [names]}} from EDGAR's cik-lookup-data.txt (every name a CIK has filed under)."""
    p = DATA / "cik-lookup-data.txt.gz"
    if not p.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        b = _get("https://www.sec.gov/Archives/edgar/cik-lookup-data.txt", binary=True)
        with gzip.open(p, "wb") as fh:
            fh.write(b)
    idx = {}
    with gzip.open(p, "rt", encoding="latin-1") as fh:
        for line in fh:
            parts = line.rstrip("\n").rstrip(":").rsplit(":", 1)
            if len(parts) != 2 or not parts[1].strip().isdigit():
                continue
            name, cik = parts[0], str(int(parts[1]))
            k = NM.key(name)
            if k:
                idx.setdefault(k, {}).setdefault(cik, []).append(name)
    log(f"name index: {sum(len(v) for v in idx.values())} (token, CIK) pairs", flush=True)
    return idx


def gap_filers(P, D: dict, log=print) -> dict:
    """Filers in v2-spac's universe in a month where v2.1 does not hold them, with the months."""
    filers = D["filers"]
    base = {"facts_v1": {c: filers[c]["v1"] for c in filers}, "info": {c: filers[c]["info"] for c in filers}}
    spac = B.build(P, dict(base, facts={c: filers[c]["v2"] for c in filers}), "v2-spac", log=lambda *a, **k: None)
    v21 = B.build(P, dict(base, facts={c: filers[c].get("v21") or filers[c]["v2"] for c in filers}), "v2.1", log=lambda *a, **k: None)
    out = {}
    for m, s in spac["selection"].items():
        u21 = set(v21["selection"].get(m, {}).get("U") or [])
        for c in set(s["U"]) - u21:
            out.setdefault(str(c), []).append(m)
    log(f"gap filers: {len(out)}, stock-months {sum(len(v) for v in out.values())}", flush=True)
    return {"filers": {c: sorted(v) for c, v in out.items()}, "selection_v21": v21["selection"], "tracks_v21": v21.get("tracks")}


def _annual(cf: dict) -> dict:
    """{label: {end: (value, filed)}}: FB40's first-filed annual values (tools/factor_data.extract, frozen)."""
    ex = FD.extract(cf)
    return {lab: {r[0]: (r[1], r[2]) for r in rows} for lab, rows in ex.items() if lab in PR.OVERLAP["labels"]}


def overlap(succ: dict, pred: dict, before: str) -> dict:
    """Compare the successor's own values for fiscal years ending before `before` with the predecessor's."""
    O = PR.OVERLAP
    rows, eq, bad = [], 0, 0
    for lab in O["labels"]:
        for end, (sv, sf) in sorted((succ.get(lab) or {}).items()):
            if end >= before:
                continue
            pv = None
            for e2, (v2, f2) in (pred.get(lab) or {}).items():
                if abs((date.fromisoformat(e2) - date.fromisoformat(end)).days) <= 20:
                    pv = (v2, f2)
                    break
            if pv is None or sv is None or pv[0] is None:
                continue
            d = abs(sv - pv[0]) / max(abs(pv[0]), 1.0)
            ok = d <= O["rel_tol"]
            eq += ok
            bad += d > O["contradict"]
            rows.append({"label": lab, "end": end, "successor": sv, "successor_filed": sf, "predecessor": pv[0],
                         "predecessor_filed": pv[1], "rel_diff": round(d, 6), "equal": ok})
    labs_eq = len({r["label"] for r in rows if r["equal"]})
    return {"verdict": verdict_of(labs_eq, bad), "labels_equal": labs_eq, "contradictions": bad, "rows": rows}


def verdict_of(labs_eq: int, bad: int) -> str:
    """FB692-PROTOCOL-1 OVERLAP rule (amendment 1)."""
    if labs_eq >= 3:
        return "VERIFIED SUCCESSOR"
    if labs_eq == 2:
        return "VERIFIED SUCCESSOR" if not bad else "UNRESOLVED"
    return "DIFFERENT REPORTING ENTITY" if bad else "NO OVERLAP"


def revenue_like(concept: str) -> bool:
    """A concept that states total or segment-free revenue (amendment 1: not pro forma, equity-method, deferred, ...)."""
    low = concept.lower()
    if not (low.endswith("revenue") or low.endswith("revenues") or "salesrevenue" in low):
        return False
    return not any(x.lower() in low for x in PR.REVENUE_CONCEPT_EXCLUDE)


def classify_gap(c: str, rec: dict, months: list, idx: dict, P_first: dict, log=print) -> dict:
    """The class of one gap filer, with the evidence."""
    F = filings(c)
    per = [r for r in F if r["form"] in PERIODIC]
    first_periodic = per[0]["filed"] if per else None
    out = {"cik": c, "company": rec.get("entity"), "months_kept_out": len(months), "first_month": months[0], "last_month": months[-1],
           "first_periodic_report": first_periodic, "first_trading_month": P_first.get(c),
           "first_revenue_fact": (rec.get("operating") or {}).get("first_revenue_fact"),
           "succession_forms": [r for r in F if r["form"] in PR.CANDIDATE_RULES["succession_forms"]][:3],
           "foreign_forms_before": [r for r in F if r["form"] in FOREIGN and (not first_periodic or r["filed"] < first_periodic)][:3]}
    kind = (rec.get("comb") or {}).get("kind")
    if kind == "combined":
        out["class"] = "UNRESOLVED"
        out["why"] = "a former shell (FB69.1 identity periods apply); not in FB69.2's scope"
        return out
    if out["foreign_forms_before"]:
        out["class"] = "FOREIGN-FILER YEARS"
        out["why"] = f"filed {out['foreign_forms_before'][0]['form']} from {out['foreign_forms_before'][0]['filed']} before its first 10-K/10-Q"
        return out
    fr = out["first_revenue_fact"]
    if first_periodic and fr and first_periodic[:7] < (date.fromisoformat(fr[:10]) - timedelta(days=365)).isoformat()[:7]:
        cf = companyfacts(c)
        g = (cf.get("facts") or {}).get("us-gaap") or {}
        mapped = set(FD.FLOW["revenue"])
        early = []
        for concept, node in g.items():
            if not revenue_like(concept) or concept in mapped:
                continue
            for o in ((node.get("units") or {}).get("USD") or []):
                if o.get("form") in FD.ANNUAL and o.get("filed", "9999") < fr and o.get("start") and \
                        330 <= (date.fromisoformat(o["end"]) - date.fromisoformat(o["start"])).days <= 400 and (o.get("val") or 0) > 0:
                    early.append((o["filed"], concept, o["end"], o["val"], o.get("accn")))
        if early:
            e = min(early)
            out["class"] = "REVENUE CONCEPT OUTSIDE FB40'S MAP"
            out["why"] = f"annual {e[1]} {e[3]:,.0f} for {e[2]} filed {e[0]} ({e[4]}), before the first mapped revenue fact {fr}"
            out["evidence"] = [{"filed": x[0], "concept": x[1], "end": x[2], "value": x[3], "accession": x[4]} for x in sorted(early)[:5]]
            return out
        # amendment 1: reporting long before any revenue, under no concept at all -> pre-revenue company
        out["pre_revenue_candidate"] = True
    # predecessor candidates
    succ_names = [rec.get("entity") or ""] + [x.get("name") for x in ((submissions(c)[0].get("formerNames")) or [])]
    keys = {NM.key(n) for n in succ_names if NM.key(n)} | {t for n in succ_names for t in NM.tokens(n)
                                                             if len(t) >= 4 and t not in PR.GENERIC_TOKENS}
    cands = {}
    for k in keys:
        for pc, nms in (idx.get(k) or {}).items():
            if pc != c:
                cands[pc] = max(NM.similarity(a, b) for a in succ_names for b in nms)
    ranked = sorted(cands.items(), key=lambda x: -x[1])[: PR.CANDIDATE_RULES["max_candidates"]]
    succ_vals, checked = None, []
    for pc, sim in ranked:
        pf = [r for r in filings(pc) if r["form"] in PERIODIC]
        if not pf or not first_periodic or pf[0]["filed"] >= first_periodic:
            continue
        last = pf[-1]["filed"]
        lo = (date.fromisoformat(first_periodic) - timedelta(days=548)).isoformat()
        if last < lo:                              # amendment 1: no upper bound
            continue
        if succ_vals is None:
            succ_vals = _annual(companyfacts(c))
        ov = overlap(succ_vals, _annual(companyfacts(pc)), first_periodic)
        checked.append({"cik": pc, "name": (submissions(pc)[0].get("name")), "similarity": round(sim, 3),
                        "first_periodic": pf[0]["filed"], "last_periodic": last, **ov})
    out["candidates"] = checked
    ver = [x for x in checked if x["verdict"] == "VERIFIED SUCCESSOR"]
    if ver:
        best = sorted(ver, key=lambda x: (-x["labels_equal"], x["last_periodic"]))[-1] if len(ver) > 1 else ver[0]
        out["class"], out["predecessor"] = "VERIFIED SUCCESSOR", best["cik"]
        out["why"] = (f"{best['name']} (CIK {best['cik']}): {best['labels_equal']} labels equal to the successor's own comparatives, "
                      f"no contradiction")
        return out
    if any(x["verdict"] == "UNRESOLVED" for x in checked):
        x = next(x for x in checked if x["verdict"] == "UNRESOLVED")
        out["class"] = "UNRESOLVED"
        out["why"] = (f"{x['name']} (CIK {x['cik']}): 2 labels equal but another year differs by more than 5%: not enough to "
                      "merge or to reject")
        return out
    close = [x for x in checked if x["verdict"] == "DIFFERENT REPORTING ENTITY"
             and x["similarity"] >= PR.CANDIDATE_RULES["different_entity_min_similarity"]]
    if close:                                  # amendment 2: only a candidate whose name is close counts as a 'match'
        x = close[0]
        out["class"] = "DIFFERENT REPORTING ENTITY"
        out["why"] = f"{x['name']} (CIK {x['cik']}) matches by name and timing, but its figures differ from the successor's comparatives"
        return out
    ft = P_first.get(c)
    if ft and first_periodic and ft < (date.fromisoformat(first_periodic) - timedelta(days=730)).isoformat()[:7]:
        out["class"] = "EARLIER TRADING, NO PREDECESSOR"
        out["why"] = (f"the symbol traded from {ft}, more than 2 years before the filer's first report ({first_periodic}), and no "
                      "earlier registrant's figures match (a reused ticker, or an accounting acquirer that is not a 10-K filer)")
        return out
    if out.get("pre_revenue_candidate"):
        out["class"] = "PRE-REVENUE COMPANY"
        out["why"] = (f"periodic reports from {first_periodic}, first revenue fact {fr}, and no revenue concept of any kind "
                      "earlier: kept out by FB69.1's operating test by design")
        return out
    out["class"] = "NEW ISSUER" if first_periodic else "UNRESOLVED"
    out["why"] = "no earlier registrant matches by name, timing and figures" if first_periodic else "no periodic report found"
    return out


def predecessor_record(pc: str) -> tuple:
    """FB69.1's own per-filer derivation (imported, unchanged) for a predecessor fetched from data.sec.gov."""
    main, pages = submissions(pc)
    ident = CL.identity(main, tuple(pages))
    rl = FX.rawlite(companyfacts(pc), ident, full=True)
    return SD.per_filer(pc, rl, ident, SD.cutoffs())


def run(P, D: dict, log=print) -> dict:
    import numpy as np
    t0 = time.time()
    gaps = gap_filers(P, D, log)
    syms = [str(s) for s in P["symbols"]]
    M = [str(m) for m in P["months"]]
    meta = json.loads(str(P["meta"]))
    raw = np.array(P["raw"])
    first = {}
    for j, s in enumerate(syms):
        if s in meta:
            k = np.where(np.isfinite(raw[j]))[0]
            if len(k):
                c = str(meta[s]["cik"])
                first[c] = min(first.get(c, "9999"), M[k[0]])
    idx = names_index(log)
    out, preds = [], {}
    for i, (c, months) in enumerate(sorted(gaps["filers"].items(), key=lambda x: -len(x[1]))):
        try:
            r = classify_gap(c, D["filers"].get(c) or {}, months, idx, first, log)
        except Exception as e:  # noqa: BLE001
            r = {"cik": c, "class": "UNRESOLVED", "why": f"fetch failed: {str(e)[:160]}", "months_kept_out": len(months)}
        out.append(r)
        if r.get("class") == "VERIFIED SUCCESSOR":
            rec, tr = predecessor_record(r["predecessor"])
            if (rec.get("comb") or {}).get("kind") == "continuous":
                preds[r["predecessor"]] = {"rec": rec, "trunc": tr}
            else:
                r["class"], r["why"] = "UNRESOLVED", r["why"] + "; but the predecessor is itself a former shell (not merged)"
        if i % 25 == 0:
            log(f"  {i + 1}/{len(gaps['filers'])} classified ({time.time() - t0:.0f}s)", flush=True)
    counts = Counter(r["class"] for r in out)
    months_by = Counter()
    for r in out:
        months_by[r["class"]] += r.get("months_kept_out") or 0
    log(f"classes: {dict(counts)}; stock-months {dict(months_by)}", flush=True)
    DATA.mkdir(parents=True, exist_ok=True)
    with gzip.open(DATA / "predecessors.json.gz", "wt") as fh:
        json.dump(preds, fh)
    return {"gaps": out, "counts": dict(counts), "stock_months": dict(months_by), "predecessors": preds,
            "selection_v21": gaps["selection_v21"], "seconds": round(time.time() - t0)}
