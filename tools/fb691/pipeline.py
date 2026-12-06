"""
pipeline.py - GitHub: the FB40 rebuild of Financial Brain 69.1 from the Actions caches (derived outputs only).

  python -m tools.fb691 build
    1. reproduction  factor_data.build on the cached SEC extract and bars must give state/fb40_factors.json exactly, and
                     this package's v1 must give factor_data.build exactly (else nothing else is reported)
    2. fresh v1      the same rules on today's SEC data (data drift since the cache, counted)
    3. variants      v2-spac, v2, v2.1 with an audit of every former shell and a control sample
    4. truncation    v2's selection in 8 formation months recomputed from data cut at each cutoff (facts filed before
                     it, EDGAR evidence accepted before it, bars up to that month) must equal the full run's
    5. outputs       state/fb40_factors_v2.json (tracks), state/fb691/*.json (registry, changes, audit, quality, checks)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from tools import factor_data as FD
from tools.fb691 import CLASS_VERSION, VERSION
from tools.fb691 import build as B
from tools.fb691 import secdata as SD

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb691"
V2_OUT = ROOT / "state" / "fb40_factors_v2.json"
FROZEN = ROOT / "state" / "fb40_factors.json"
CONTROL_N, CONTROL_SEED = 25, 691


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


RESULT_CODE = ["__init__.py", "classify.py", "facts.py", "build.py", "secdata.py", "pipeline.py", "report.py", "verify.py",
               "trust.py", "evaluate.py"]


def code_hashes() -> dict:
    """SHA-256 of the code that produces FB69.1's results (notes and demos excluded), and of the frozen FB40 files."""
    fs = [ROOT / "tools" / "fb691" / f for f in RESULT_CODE] + [ROOT / "tools" / "factor_data.py", ROOT / "tools" / "fb40_factors.py"]
    return {str(f.relative_to(ROOT)): sha(f) if f.exists() else None for f in fs}


def _cut(lists: dict, cut: str) -> dict:
    return SD._cut(lists, cut)                                                           # noqa: SLF001


def used_records(f: dict, prov: dict, cutoff: str, me: date) -> dict:
    """The records factor_data.fundamentals / shares_at read for one filer at one formation date, with provenance."""
    out = {}
    ni = FD._latest(f.get("net_income"), cutoff)                                         # noqa: SLF001
    if ni is None or (me - date.fromisoformat(ni[0])).days > 487:
        return out
    fye = ni[0]
    pv = lambda k, r: {"end": r[0], "value": r[1], "filed": r[2], "accession": (prov.get(k) or {}).get(r[0], [None])[0],  # noqa: E731
                       "concept": (prov.get(k) or {}).get(r[0], [None, None])[1]}
    out["net_income"] = pv("net_income", ni)
    for k in ("revenue", "cogs", "gross_profit", "assets", "equity", "equity_total", "liabilities", "ocf", "capex"):
        r = FD._at(f.get(k), fye, cutoff)                                                # noqa: SLF001
        if r:
            out[k] = pv(k, r)
    r = FD._at(f.get("revenue"), (date.fromisoformat(fye) - timedelta(days=365)).isoformat(), cutoff)  # noqa: SLF001
    if r:
        out["revenue_prior_year"] = pv("revenue", r)
    for k in ("shares_dei", "shares_cs", "shares_wad"):
        r = FD._latest(f.get(k), cutoff)                                                 # noqa: SLF001
        if r and (me - date.fromisoformat(r[0])).days <= 456:
            out["shares"] = {**pv(k, r), "label": k}
            break
    return out


def truncated_prices(P, month: str) -> dict:
    M = [str(m) for m in P["months"]]
    k = M.index(month)
    out = {"symbols": P["symbols"], "months": P["months"], "meta": P["meta"]}
    for a in ("raw", "split", "all", "vol", "vwap"):
        x = np.array(P[a], np.float64, copy=True)
        x[:, k + 1:] = np.nan
        out[a] = x
    return out


def changes(a: dict, b: dict, static: set) -> dict:
    """Holdings that entered / left each composite and the universe between two variants, month by month. In a month,
    a filer's change is 'own' when its own inputs differ between the variants (static) or it entered / left the
    universe; else 'displaced' (others' changes moved its percentile across the top-20% line)."""
    out = {"months": {}, "totals": {}}
    tot = {}
    for m in sorted(set(a["selection"]) & set(b["selection"])):
        sa, sb = a["selection"][m], b["selection"][m]
        moved = set(sa["U"]) ^ set(sb["U"])
        own_m = {int(c) for c in static} | moved
        row = {}
        for name in list(FD.COMPOSITES) + ["universe"]:
            A = set(sa["U"]) if name == "universe" else set(sa["top"][name])
            Bs = set(sb["U"]) if name == "universe" else set(sb["top"][name])
            ent, lef = sorted(Bs - A), sorted(A - Bs)
            t = tot.setdefault(name, {"entered": 0, "left": 0, "own": 0, "displaced": 0, "months_changed": 0})
            if ent or lef:
                own = sorted(c for c in ent + lef if c in own_m) if name != "universe" else sorted(lef)
                dis = sorted(c for c in ent + lef if c not in own_m) if name != "universe" else sorted(ent)
                row[name] = {"entered": ent, "left": lef, "own": own, "displaced": dis}
                t["entered"] += len(ent)
                t["left"] += len(lef)
                t["own"] += len(own)
                t["displaced"] += len(dis)
                t["months_changed"] += 1
        if row:
            out["months"][m] = row
    out["totals"] = tot
    return out


def track_summary(tracks: dict) -> dict:
    out = {}
    for k, v in tracks.items():
        x = np.array([q for q in v if q is not None])
        if len(x):
            out[k] = {"months": int(len(x)), "mean_pa": round(float(x.mean() * 12), 4), "vol_pa": round(float(x.std() * 12 ** 0.5), 4),
                      "growth_pa": round(float(np.prod(1 + x) ** (12 / len(x)) - 1), 4)}
    return out


def cmd_build(log=print):
    t0 = time.time()
    STATE.mkdir(parents=True, exist_ok=True)
    P = np.load(FD.PRICES, allow_pickle=False)
    with gzip.open(FD.SEC_FILE, "rt") as fh:
        sec = json.load(fh)
    with gzip.open(SD.OUT, "rt") as fh:
        D = json.load(fh)
    filers = D["filers"]
    quiet = lambda *a, **k: None  # noqa: E731
    # ---- 1. reproduction
    frozen = json.loads(FROZEN.read_text())
    ref = FD.build(P, sec, log=quiet)
    mine = B.build(P, {"facts": sec["facts"]}, "v1", log=quiet)
    repro = {"frozen_file": _rel(FROZEN), "frozen_sha256": sha(FROZEN), "frozen_generated": frozen.get("generated"),
             "cached_sec_generated": sec.get("generated"),
             "factor_data_build_equals_frozen": ref["tracks"] == frozen["tracks"] and ref["months"] == frozen["months"],
             "fb691_v1_equals_factor_data_build": mine["tracks"] == ref["tracks"] and mine["diagnostics"]["scored"] == ref["diagnostics"]["scored"],
             "tracks_compared": list(frozen["tracks"])}
    if not repro["factor_data_build_equals_frozen"]:
        diff = {k: sum(1 for x, y in zip(ref["tracks"][k], frozen["tracks"].get(k, [])) if x != y) for k in ref["tracks"]}
        repro["months_differing_per_track"] = diff
    (STATE / "reproduction.json").write_text(json.dumps(repro, indent=1) + "\n")
    log("reproduction:", json.dumps({k: v for k, v in repro.items() if isinstance(v, bool)}), f"({time.time() - t0:.0f}s)", flush=True)
    if not repro["fb691_v1_equals_factor_data_build"]:
        raise SystemExit("this package's v1 does not reproduce factor_data.build: nothing else is reported")
    # ---- 2. fresh v1 and data drift
    meta_ciks = {str(v["cik"]) for v in json.loads(str(P["meta"])).values()}
    f_v1 = {c: filers[c]["v1"] for c in meta_ciks if c in filers}
    drift = {"filers_compared": 0, "filers_differing": 0, "labels_differing": {}, "records_added": 0, "records_changed": 0,
             "records_removed": 0, "examples": []}
    for c in meta_ciks:
        a, b = sec["facts"].get(c) or {}, f_v1.get(c) or {}
        drift["filers_compared"] += 1
        if a == b:
            continue
        drift["filers_differing"] += 1
        for k in set(a) | set(b):
            ra = {(r[0]): (r[1], r[2]) for r in a.get(k) or []}
            rb = {(r[0]): (r[1], r[2]) for r in b.get(k) or []}
            if ra != rb:
                drift["labels_differing"][k] = drift["labels_differing"].get(k, 0) + 1
                drift["records_added"] += len(set(rb) - set(ra))
                drift["records_removed"] += len(set(ra) - set(rb))
                drift["records_changed"] += sum(1 for e in set(ra) & set(rb) if ra[e] != rb[e])
                if len(drift["examples"]) < 15:
                    drift["examples"].append({"cik": c, "label": k, "added": sorted(set(rb) - set(ra))[:3],
                                              "removed": sorted(set(ra) - set(rb))[:3],
                                              "changed": sorted(e for e in set(ra) & set(rb) if ra[e] != rb[e])[:3]})
    # ---- 3. variants
    info = {c: filers[c]["info"] for c in filers}
    f_v2 = {c: filers[c]["v2"] for c in filers}
    f_v21 = {c: filers[c].get("v21") or filers[c]["v2"] for c in filers}
    former = {c for c in filers if filers[c]["comb"]["kind"] != "continuous"}
    # controls: filers with no shell history that FB40 actually held in its universe at least once (amendment 4: a
    # control never in the universe tests nothing); seeded draw, fixed before any corrected result is looked at
    pre = B.build(P, {"facts": f_v1}, "v1", log=quiet)
    held = {str(c) for m in pre["selection"].values() for c in m["U"]}
    rnd = random.Random(CONTROL_SEED)
    pool = sorted((c for c in filers if c not in former and c in held), key=int)
    controls = set(rnd.sample(pool, min(CONTROL_N, len(pool))))
    audit = former | controls
    res = {"v1f": B.build(P, {"facts": f_v1}, "v1", log=log, audit=audit)}
    for v, fx in (("v2-spac", f_v2), ("v2", f_v2), ("v2.1", f_v21)):
        res[v] = B.build(P, {"facts": fx, "facts_v1": f_v1, "info": info}, v, log=log, audit=audit)
        log(f"{v}: excluded {json.dumps(res[v]['diagnostics'].get('excluded'))} ({time.time() - t0:.0f}s)", flush=True)
    # ---- 4. truncation test (v2 and v2.1)
    trunc = {"months": {}, "rule": "selection at month m from data cut at its cutoff (facts filed before, EDGAR evidence "
                                    "accepted before, bars up to m) must equal the full run's selection at m"}
    for m, cut in D["trunc_cutoffs"].items():
        Pt = truncated_prices(P, m)
        T = D["trunc"][m]
        it = {c: T[c]["info"] for c in T}
        for v, fx in (("v2", f_v2), ("v2.1", f_v21)):
            ft = {}
            for c in filers:
                rec = T.get(c) or {}
                key = "v21" if v == "v2.1" else "v2"
                ft[c] = rec[key] if key in rec else _cut(B.facts_at(fx[c], cut), cut)
            r = B.build(Pt, {"facts": ft, "facts_v1": {c: _cut(x, cut) for c, x in f_v1.items()}, "info": it}, v, log=quiet, only={m})
            full, tr = res[v]["selection"][m], r["selection"][m]
            diffs = {name: {"full_only": sorted(set(full["top"][name]) - set(tr["top"][name])),
                            "truncated_only": sorted(set(tr["top"][name]) - set(full["top"][name]))} for name in FD.COMPOSITES}
            diffs["universe"] = {"full_only": sorted(set(full["U"]) - set(tr["U"])), "truncated_only": sorted(set(tr["U"]) - set(full["U"]))}
            n = sum(len(x["full_only"]) + len(x["truncated_only"]) for x in diffs.values())
            explained = []
            for c in diffs["universe"]["truncated_only"]:
                fc = filers.get(str(c)) or {}
                comb = fc.get("comb") or {}
                if comb.get("kind") == "combined" and (comb.get("known_at") or "")[:10] >= cut and not (fc.get("info") or {}).get("operating_before"):
                    explained.append({"cik": c, "entity": fc.get("entity"), "why": "a shell before its 8-K 5.06 that no SPAC name or SIC "
                                      "code showed at the time, with revenue and assets facts: the documented proxy"})
            trunc["months"].setdefault(m, {})[v] = {"cutoff": cut, "identical": n == 0, "differences": n, "detail": diffs,
                                                    "explained_by_shell_proxy": explained}
        log(f"truncation {m}: " + ", ".join(f"{v} {'identical' if x['identical'] else str(x['differences']) + ' differences'}"
                                            for v, x in trunc["months"][m].items()), flush=True)
    # ---- 5. outputs
    former_ = {c for c in filers if filers[c]["comb"]["kind"] != "continuous"}
    v21_diff = {c for c in filers if filers[c].get("v21") and filers[c]["v21"] != filers[c]["v2"]}
    ch = {"v1f -> v2-spac": changes(res["v1f"], res["v2-spac"], former_),
          "v2-spac -> v2": changes(res["v2-spac"], res["v2"], set()),
          "v2 -> v2.1": changes(res["v2"], res["v2.1"], v21_diff),
          "v1f -> v2": changes(res["v1f"], res["v2"], former_)}
    (STATE / "changes.json").write_text(json.dumps({"generated": D["generated"], "note": "CIKs; universe: 'own' = left (excluded), "
                                                    "'displaced' = entered (moved up when others left); composites: 'own' = the filer's own inputs "
                                                    "or universe membership changed, 'displaced' = moved by others' changes", **ch}) + "\n")
    # which filers the point-in-time operating test keeps out (v2-spac -> v2), and why: their own operating dates
    from collections import Counter
    left = Counter(c for m in ch["v2-spac -> v2"]["months"].values() for c in (m.get("universe") or {}).get("left", []))
    pit_out = []
    for c, n in left.most_common(60):
        f = filers.get(str(c)) or {}
        op = f.get("operating") or {}
        pit_out.append({"cik": c, "company": f.get("entity"), "months_out": n, "first_revenue_fact": op.get("first_revenue_fact"),
                        "first_assets_fact": op.get("first_assets_fact"), "ipo_prospectus": op.get("ipo_prospectus"),
                        "kind": (f.get("comb") or {}).get("kind")})
    by_year = Counter(((filers.get(str(c), {}).get("operating") or {}).get("first_revenue_fact") or "none")[:4] for c in left)
    pit_summary = {"filers_kept_out_at_least_once": len(left), "stock_months": sum(left.values()),
                   "filers_by_year_of_first_mapped_revenue_fact": dict(sorted(by_year.items())), "top": pit_out}
    rows = {v: {(r["month"], r["cik"]): r for r in res[v]["audit"]} for v in res}
    months_of = {}
    for v in rows:
        for m, c_ in rows[v]:
            months_of.setdefault(c_, set()).add(m)
    stock_months = []
    for c in sorted(audit, key=int):
        for m in sorted(months_of.get(int(c), ())):
            me = FD.month_end(m)
            cut = (me - timedelta(days=1)).isoformat()
            rec = {"cik": int(c), "month": m, "control": c in controls}
            for v in ("v1f", "v2-spac", "v2", "v2.1"):
                r = rows[v].get((m, int(c)))
                rec[v] = None if r is None else {"symbol": r["symbol"], "inputs": r["inputs"], "scores": r["scores"]}
            fc = filers[c]
            rec["records_v1"] = used_records(fc["v1"], fc["p1"], cut, me)
            rec["records_v2"] = used_records(B.facts_at(fc["v2"], cut), fc["p2"], cut, me)
            comb = fc["comb"]
            per = B.period_at(fc["info"], cut) or {}
            before = per.get("from") == "0000" and comb["kind"] == "combined"   # the operating history before the change
            rec["identity_period"] = "operating company before its shell-status change" if before else comb["kind"]
            for k, x in rec["records_v1"].items():
                lab = "revenue" if k == "revenue_prior_year" else x.get("label", k) if k == "shares" else k
                x["class"] = "valid continuous" if before else (fc["v1_class"].get(lab) or {}).get(x["end"])
                x["basis"] = comb.get("basis")
            for k, x in rec["records_v2"].items():
                x["class"] = ("valid continuous" if comb["kind"] == "continuous" or before else
                              "accounting predecessor" if x["end"] < (comb.get("closing") or "") else "post-merger")
                x["basis"] = comb.get("basis")
            stock_months.append(rec)
    with gzip.open(STATE / "audit.json.gz", "wt") as fh:
        json.dump({"generated": D["generated"], "class_version": CLASS_VERSION, "rows": stock_months,
                   "note": "per stock-month of every former shell and a seeded control sample: inputs and composite percentiles "
                           "in each variant, and the SEC records (accession, value, class) v1 and v2 read; price-derived inputs "
                           "only as present/absent (licensed bars)"}, fh)
    from tools.fb691 import report as RP
    registry = RP.registry(filers, stock_months, json.loads(str(P["meta"])))
    (STATE / "registry.json").write_text(json.dumps(registry, indent=1) + "\n")
    quality = RP.quality(filers, D, res)
    from tools.fb691 import trust as TR
    quality["trust_labels_of_values_fb40_read"] = TR.summary(stock_months)
    (STATE / "quality.json").write_text(json.dumps(quality, indent=1) + "\n")
    checks = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "version": VERSION, "class_version": CLASS_VERSION,
              "code_sha256": code_hashes(), "sec_generated": D["generated"], "reproduction": repro,
              "parity_with_factor_data_extract": D["parity_with_factor_data_extract"], "data_drift_vs_cache": drift,
              "truncation": trunc, "kinds": D.get("kinds"), "controls": sorted(controls, key=int),
              "point_in_time_operating_exclusions": pit_summary}
    (STATE / "checks.json").write_text(json.dumps(checks, indent=1) + "\n")
    summ = {v: track_summary(res[v]["tracks"]) for v in res}
    out = {"generated": date.today().isoformat(), "protocol": "FB40-PROTOCOL-A1 rules with the FB69.1 data repair",
           "variant": "v2", "variant_meaning": B.__doc__.split("Inputs (data)")[0].strip(), "months": res["v2"]["months"],
           "tracks": res["v2"]["tracks"], "diagnostics": res["v2"]["diagnostics"],
           "variants": {v: {"tracks": res[v]["tracks"], "diagnostics": {k: x for k, x in res[v]["diagnostics"].items() if k != "turnover"},
                            "turnover": res[v]["diagnostics"]["turnover"]} for v in ("v1f", "v2-spac", "v2.1")},
           "summary": summ, "matching": json.loads(str(P["stats"])), "sec_generated": D["generated"],
           "cached_sec_generated": sec.get("generated"), "class_version": CLASS_VERSION, "reproduction": repro,
           "note": "derived monthly portfolio returns only; no prices. v1f = the frozen FB40 rules on the same fresh SEC data"}
    V2_OUT.write_text(json.dumps(out, indent=1) + "\n")
    for v, s in summ.items():
        log(v, json.dumps({k: (x["growth_pa"], x["vol_pa"]) for k, x in s.items()}), flush=True)
    log(f"done ({time.time() - t0:.0f}s)", flush=True)
