"""
secdata.py - GitHub only: the SEC bulk archives -> every listed filer's classified facts (Actions cache, not committed:
public SEC data, derived, but ~100 MB).

  python -m tools.fb691 sec
    1. the filers FB40 matched to a listing (meta of data/factor/prices.npz, restored from the factor-prices cache)
    2. submissions.zip: names, former names, SIC, 8-K item 5.06, report dates, IPO prospectuses for those filers
    3. companyfacts.zip: for EVERY filer, the rebuilt first-filed lists must equal tools/factor_data.extract (counted
       and listed); for the matched filers: the classified facts, v1 / v2 / v2.1 lists, identity periods, operating
       dates, Phase 7 checks, and the same derived again AS KNOWN at each truncation-test cutoff
  -> data/fb691/sec.json.gz  (+ data/fb691/rawlite.jsonl.gz: the raw per-filer inputs, for later re-derivation)
"""
from __future__ import annotations

import gzip
import json
import re
import time
import zipfile
from datetime import timedelta
from pathlib import Path

import numpy as np

from tools import factor_data as FD
from tools.fb691 import CLASS_VERSION, VERSION
from tools.fb691 import build as B
from tools.fb691 import classify as CL
from tools.fb691 import facts as FX

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "fb691"
OUT = DIR / "sec.json.gz"
RAW = DIR / "rawlite.jsonl.gz"
SUB_ZIP = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
TRUNC_MONTHS = ["2018-06", "2020-12", "2021-06", "2021-12", "2022-06", "2022-12", "2023-06", "2024-06"]
SECTOR_CONCEPTS = {"bank": ["InterestAndDividendIncomeOperating", "NoninterestIncome"],
                   "insurance": ["PremiumsEarnedNet", "PremiumsEarnedNetPropertyAndCasualty", "PremiumsEarnedNetLife"],
                   "real estate": ["OperatingLeasesIncomeStatementLeaseRevenue", "RealEstateRevenueNet", "OperatingLeaseLeaseIncome"]}


def cutoffs() -> dict:
    return {m: (FD.month_end(m) - timedelta(days=1)).isoformat() for m in TRUNC_MONTHS}


def matched_ciks() -> set:
    P = np.load(FD.PRICES, allow_pickle=False)
    meta = json.loads(str(P["meta"]))
    return {str(v["cik"]) for v in meta.values()}


def load_identities(ciks: set, zpath: Path, log=print) -> dict:
    main, pages = {}, {}
    pat = re.compile(r"CIK(\d{10})(?:-submissions-\d+)?\.json$")
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            m = pat.search(info.filename)
            if not m or str(int(m.group(1))) not in ciks:
                continue
            doc = json.loads(z.read(info))
            c = str(int(m.group(1)))
            if "-submissions-" in info.filename:
                pages.setdefault(c, []).append(doc)
            else:
                main[c] = doc
    log(f"submissions: {len(main)} of {len(ciks)} matched filers, {sum(len(v) for v in pages.values())} older-filing pages",
        flush=True)
    return {c: CL.identity(doc, tuple(pages.get(c, ()))) for c, doc in main.items()}


EMPTY_IDENT = {"cik": 0, "name": "", "sic": "", "former_names": [], "filings": {}, "events_506": [], "process_forms": [],
               "ipo_prospectus": None}


def info_of(d: dict) -> dict:
    comb = d["comb"]
    if comb["kind"] == "continuous":
        return {"kind": "continuous", "periods": [{"from": "0000", "frm": None, "op": d["operating"]["op"]}]}
    if comb["kind"] == "shell":
        return {"kind": "shell", "periods": []}
    return {"kind": "combined", "periods": [{"from": comb["known_at"], "frm": d["first_registrant_month"], "op": d["operating"]["op"]}]}


def operating_before(rl: dict, comb: dict) -> bool:
    """The filer's own reports for periods before the closing show operating revenue: it was an operating company
    before it became a shell (a reverse merger of a former operating company: Cara Therapeutics -> Tvardi, 2025)."""
    if comb.get("kind") != "combined" or not comb.get("closing"):
        return False
    F = rl["ident"].get("filings") or {}
    for a, m in rl["acc"].items():
        if m[5]:
            rd = (F.get(a) or [None, None])[1] or m[6]
            if rd and rd < comb["closing"]:
                return True
    return False


def periods(rl: dict, full: dict) -> tuple:
    """(facts, info, number of periods) for the build. One period for most filers. A filer whose identity changed has
    one period per identity, each derived as known just before the next change: (a) a filer that operated before it
    became a shell keeps that operating history as a period from the start (amendment 6: its old trading and reports
    are its own until the change is public); (b) a filer with two or more shell-status changes has a period per closing."""
    info = info_of(full)
    if full["comb"]["kind"] != "combined":
        return full["v2"], info, None
    bounds = sorted({CL.combination(rl["ident"], at=e["accepted"] + "~")["known_at"] for e in rl["ident"]["events_506"]})
    if not bounds:
        bounds = [full["comb"]["known_at"]]                 # rename-date evidence: one change
    pre = operating_before(rl, full["comb"])
    if len(bounds) < 2 and not pre:
        return full["v2"], info, None
    out_f, out_p = [], []
    if pre:
        d0 = FX.derive(rl, at=bounds[0])                    # as known just before the first change
        out_f.append(["0000", d0["v2"]])
        out_p.append({"from": "0000", "frm": None, "op": d0["operating"]["op"], "then": d0["comb"]["kind"]})
    for i, b in enumerate(bounds):
        d = FX.derive(rl, at=bounds[i + 1]) if i + 1 < len(bounds) else full
        out_f.append([b, d["v2"]])
        out_p.append({"from": b, "frm": d["first_registrant_month"], "op": d["operating"]["op"]})
    return out_f, {"kind": "combined", "periods": out_p, "operating_before": pre}, len(out_p)


def _cut(lists: dict, cut: str) -> dict:
    out = {k: [r for r in v if r[2] < cut] for k, v in (lists or {}).items()}
    return {k: v for k, v in out.items() if v}


def compact_ident(ident: dict, accessions: set) -> dict:
    F = ident.get("filings") or {}
    return {"name": ident.get("name"), "sic": ident.get("sic"), "former_names": ident.get("former_names"),
            "events_506": ident.get("events_506"), "ipo_prospectus": ident.get("ipo_prospectus"),
            "process_forms": {"n": len(ident.get("process_forms") or []), "first": (ident.get("process_forms") or [None])[0],
                              "last": (ident.get("process_forms") or [None])[-1]},
            "report_dates": {a: F[a] for a in accessions if a in F}}


def cmd_sec(log=print):
    t0 = time.time()
    DIR.mkdir(parents=True, exist_ok=True)
    ciks = matched_ciks()
    log(f"matched filers (prices meta): {len(ciks)}", flush=True)
    spath = DIR / "submissions.zip"
    FD._download(SUB_ZIP, spath)                                                         # noqa: SLF001
    log(f"submissions.zip {spath.stat().st_size / 1e9:.2f} GB ({time.time() - t0:.0f}s)", flush=True)
    idents = load_identities(ciks, spath, log)
    spath.unlink()
    zpath = DIR / "companyfacts.zip"
    FD._download(FD.SEC_ZIP, zpath)                                                      # noqa: SLF001
    log(f"companyfacts.zip {zpath.stat().st_size / 1e9:.2f} GB ({time.time() - t0:.0f}s)", flush=True)

    def docs():
        with zipfile.ZipFile(zpath) as z:
            for info in z.infolist():
                if info.filename.endswith(".json"):
                    try:
                        yield json.loads(z.read(info)), info.filename
                    except Exception:  # noqa: BLE001
                        continue
    with gzip.open(RAW, "wt") as raw_out:
        res = process(ciks, idents, docs(), raw_out, log, t0)
    zpath.unlink()
    with gzip.open(OUT, "wt") as fh:
        json.dump(res, fh)
    log(f"saved {OUT} {OUT.stat().st_size / 1e6:.0f} MB ({time.time() - t0:.0f}s)", flush=True)
    if res["parity_with_factor_data_extract"]["mismatch"]:
        raise SystemExit(f"rebuilt lists differ from factor_data.extract: {res['parity_with_factor_data_extract']['examples'][:5]}")


def per_filer(c: str, rl: dict, ident: dict, cuts: dict) -> tuple:
    """One matched filer: the full record for the build, and the same derived again as known at each cutoff."""
    full = FX.derive(rl, verified="auto", share_check=True)
    facts_v2, info_, n_periods = periods(rl, full)
    acc = {p[0] for pv in list(full["p1"].values()) + list(full["p2"].values()) for p in pv.values() if p[0]}
    if full["comb"].get("accession"):
        acc.add(full["comb"]["accession"])
    rec = {"entity": rl.get("entity"), "ident": compact_ident(ident, acc), "comb": full["comb"],
           "operating": full["operating"], "frm": full["first_registrant_month"], "info": info_,
           "v1": full["v1"], "p1": full["p1"], "v1_class": full["v1_class"],
           "v2": facts_v2, "p2": full["p2"], "class_counts": full["class_counts"],
           "stale": full["stale"], "v21": facts_v2 if n_periods else full.get("v21"), "p21": full.get("p21"),
           "share_flags": full.get("share_flags"), "share_stats": full.get("share_stats"), "zero_shadows": full.get("zero_shadows"),
           "periods": n_periods}
    tr = {}
    for m, cut in cuts.items():                   # the same filer AS KNOWN at each truncation cutoff
        d = FX.derive(rl, at=cut, verified="auto", share_check=True)
        t = {"info": info_of(d)}
        base = B.facts_at(facts_v2, cut) if n_periods else full["v2"]
        if d["v2"] != _cut(base, cut):
            t["v2"] = d["v2"]
        if not n_periods:
            asof = B.facts_at(d.get("v21"), cut) if d.get("v21") is not None else {}
            if asof != _cut(B.facts_at(full.get("v21"), cut), cut):
                t["v21"] = asof
        tr[m] = t
    return rec, tr


def cmd_rederive(log=print):
    """The per-filer derivation again from the cached raw inputs (data/fb691/rawlite.jsonl.gz), after a registered
    amendment: same SEC data, no download; the parity counts of the original pass are kept."""
    t0 = time.time()
    with gzip.open(OUT, "rt") as fh:
        old = json.load(fh)
    cuts = cutoffs()
    filers, trunc = {}, {m: {} for m in cuts}
    with gzip.open(RAW, "rt") as fh:
        for line in fh:
            x = json.loads(line)
            c = x.pop("cik")
            filers[c], tr = per_filer(c, x, x["ident"], cuts)
            for m, rec in tr.items():
                trunc[m][c] = rec
    kinds = {}
    for f in filers.values():
        kinds[f["comb"]["kind"]] = kinds.get(f["comb"]["kind"], 0) + 1
    res = {**old, "filers": filers, "trunc": trunc, "trunc_cutoffs": cuts, "kinds": kinds, "version": VERSION,
           "class_version": CLASS_VERSION, "rederived": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "rederived_from": "data/fb691/rawlite.jsonl.gz of the SEC pass generated " + str(old.get("generated"))}
    with gzip.open(OUT, "wt") as fh:
        json.dump(res, fh)
    log(f"rederived {len(filers)} filers {kinds} ({time.time() - t0:.0f}s)", flush=True)


def process(ciks: set, idents: dict, docs, raw_out=None, log=print, t0=None) -> dict:
    """The per-filer work of cmd_sec on an iterator of (companyfacts document, file name)."""
    t0 = t0 or time.time()
    cuts = cutoffs()
    parity = {"filers": 0, "with_annual_data": 0, "equal": 0, "mismatch": 0, "examples": []}
    sector = {"filers_with_annual_data": 0, "operating_by_fb40_map": 0,
              **{f"{k}_income_but_no_mapped_revenue": 0 for k in SECTOR_CONCEPTS}}
    filers, trunc = {}, {m: {} for m in cuts}
    for cf, fname in docs:
        c = str(int(cf.get("cik") or re.sub(r"\D", "", fname) or 0))
        parity["filers"] += 1
        ex = FD.extract(cf)
        ident = idents.get(c) or EMPTY_IDENT
        rl = FX.rawlite(cf, ident, full=c in ciks)
        v1, _ = FX._lists(rl)                                                            # noqa: SLF001
        if ex:
            parity["with_annual_data"] += 1
            sector["filers_with_annual_data"] += 1
            if FD.operating(ex):
                sector["operating_by_fb40_map"] += 1
            else:
                g = (cf.get("facts") or {}).get("us-gaap") or {}
                for k, cs in SECTOR_CONCEPTS.items():
                    if any(x in g for x in cs) and ex.get("assets"):
                        sector[f"{k}_income_but_no_mapped_revenue"] += 1
        if v1 == ex:
            parity["equal"] += 1
        else:
            parity["mismatch"] += 1
            if len(parity["examples"]) < 20:
                parity["examples"].append({"cik": c, "labels": sorted(k for k in set(v1) | set(ex) if v1.get(k) != ex.get(k))})
        if c not in ciks:
            continue
        if raw_out is not None:
            raw_out.write(json.dumps({"cik": c, **rl}) + "\n")
        filers[c], tr = per_filer(c, rl, ident, cuts)
        for m, rec in tr.items():
            trunc[m][c] = rec
        if parity["filers"] % 2000 == 0:
            log(f"  {parity['filers']} filers read, {len(filers)} matched ({time.time() - t0:.0f}s)", flush=True)
    kinds = {}
    for f in filers.values():
        kinds[f["comb"]["kind"]] = kinds.get(f["comb"]["kind"], 0) + 1
    log(f"SEC: {parity['filers']} filers, parity {parity['equal']} equal / {parity['mismatch']} mismatch; matched {len(filers)} "
        f"{kinds} ({time.time() - t0:.0f}s)", flush=True)
    return {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "version": VERSION, "class_version": CLASS_VERSION,
            "sources": {"companyfacts": FD.SEC_ZIP, "submissions": SUB_ZIP}, "parity_with_factor_data_extract": parity,
            "sector_coverage": sector, "matched_filers": len(ciks), "filers": filers, "trunc_cutoffs": cuts, "trunc": trunc,
            "kinds": kinds}
