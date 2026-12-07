"""run.py - the FB69.2 run (GitHub): classify every filer FB69.1's point-in-time test keeps out, verify predecessor
links, build FB40 v2.2 beside v2.1 with FB69.1's own build, the truncation test, the changes, the independent re-check,
and the coverage extract. Writes state/fb692/*.json (derived, public SEC data only; licensed bars stay in the cache)."""
from __future__ import annotations

import gzip
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from tools import factor_data as FD
from tools.fb691 import build as B
from tools.fb691 import pipeline as PL
from tools.fb691 import secdata as SD
from tools.fb692 import chains as CH
from tools.fb692 import coverage as CV
from tools.fb692 import independent as IN
from tools.fb692 import merge as MG
from tools.fb692 import protocol as PR
from tools.fb692 import registry as R

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb692"


def write(name, obj):
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / name).write_text(json.dumps(obj, indent=1, default=str) + "\n")


def data_version() -> dict:
    import hashlib
    out = {}
    for p in (FD.PRICES, SD.OUT):
        p = Path(p)
        if p.exists():
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for b in iter(lambda: fh.read(1 << 20), b""):
                    h.update(b)
            out[str(p.relative_to(ROOT))] = {"sha256": h.hexdigest(), "bytes": p.stat().st_size}
    return out


def main(log=print, coverage_zip: Path = None) -> dict:
    t0 = time.time()
    c = R.check()
    if not (c["chain_ok"] and c["registered"] and c["code_matches_last_registration"] and c["protocol_matches"] and c["imported_code_unchanged"]):
        raise SystemExit(f"registry check failed: {c}")
    P = np.load(FD.PRICES, allow_pickle=False)
    with gzip.open(SD.OUT, "rt") as fh:
        D = json.load(fh)
    dv = data_version()
    ch = CH.run(P, D, log)
    chains = {g["cik"]: g["predecessor"] for g in ch["gaps"] if g.get("class") == "VERIFIED SUCCESSOR" and g.get("predecessor") in ch["predecessors"]}
    log(f"verified successor links merged: {len(chains)}", flush=True)
    base = B.build(P, MG.data_for(D, {}, {}), "v2.1", log=lambda *a, **k: None)
    repro = all(set(base["selection"][m]["U"]) == set(ch["selection_v21"][m]["U"]) for m in base["selection"])
    v22 = B.build(P, MG.data_for(D, chains, ch["predecessors"]), "v2.1", log=lambda *a, **k: None)
    log(f"v2.1 rebuilt identically: {repro}; v2.2 built ({time.time() - t0:.0f}s)", flush=True)
    trunc = {}
    for m in PR.TRUNC_MONTHS:
        r = B.build(PL.truncated_prices(P, m), MG.data_for(D, chains, ch["predecessors"], m), "v2.1", log=lambda *a, **k: None, only={m})
        a, b = r["selection"][m], v22["selection"][m]
        same = set(a["U"]) == set(b["U"]) and all(set(a["top"][k]) == set(b["top"][k]) for k in b["top"])
        trunc[m] = {"identical": same, "universe_diff": sorted(set(a["U"]) ^ set(b["U"]))[:10]}
        log(f"truncation {m}: {'identical' if same else 'DIFFERENT'}", flush=True)
    chg = MG.changes(base["selection"], v22["selection"], set(chains))
    own = PL.changes(base, v22, set(chains))
    tracks = {"v2.1": PL.track_summary(base["tracks"]), "v2.2": PL.track_summary(v22["tracks"])}
    ind = IN.recheck(ch["gaps"])
    log(f"independent re-check: {ind['agree']}/{ind['n']} agree", flush=True)
    R.record("result", {"what": "FB69.2 identity continuity run", "classes": ch["counts"], "stock_months": ch["stock_months"],
                        "merged": len(chains), "truncation_identical": all(v["identical"] for v in trunc.values()),
                        "v21_reproduced": repro, "independent": {"n": ind["n"], "agree": ind["agree"]}, "data": dv})
    gen = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write("identity.json", {"generated": gen, "protocol": PR.PROTOCOL_ID, "data_version": dv, "classes": ch["counts"],
                            "stock_months": ch["stock_months"], "gaps": ch["gaps"], "chains": chains,
                            "predecessor_summary": {pc: {"entity": p["rec"].get("entity"), "kind": p["rec"]["comb"]["kind"],
                                                         "first_revenue_fact": p["rec"]["operating"].get("first_revenue_fact")}
                                                    for pc, p in ch["predecessors"].items()}})
    write("v22.json", {"generated": gen, "v21_reproduced": repro, "truncation": trunc,
                       "truncation_all_identical": all(v["identical"] for v in trunc.values()), "tracks": tracks,
                       "changes_v21_to_v22": chg, "changes_detail": own, "merged_successors": chains})
    with gzip.open(STATE / "v22_selection.json.gz", "wt") as fh:
        json.dump({"generated": gen, "selection": v22["selection"]}, fh)
    write("independent.json", dict(ind, generated=gen))
    if coverage_zip and Path(coverage_zip).exists():
        ciks = {str(int(v["cik"])) for v in json.loads(str(P["meta"])).values()}
        cov = CV.run(ciks, Path(coverage_zip), log)
        write("coverage.json", dict(cov, generated=gen))
        R.record("result", {"what": "FB69.2 coverage extract", "filers": cov["filers"],
                            "concepts": {k: v["filers_any"] for k, v in cov["concepts"].items()}})
    log(f"done ({time.time() - t0:.0f}s)", flush=True)
    return {"classes": ch["counts"], "merged": len(chains), "truncation": trunc, "independent": f"{ind['agree']}/{ind['n']}"}
