"""GitHub Actions stage: build data/mergerarb/deals.jsonl from EDGAR (public data). See deals.py for the rules."""
from __future__ import annotations

import gzip
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

from . import deals as DL
from . import parse as P
from . import sec as S

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "mergerarb"
YEARS = (2008, 2025)


def log(*a):
    print(*a, flush=True)


def header(cik: int, acc: str):
    key = S.CACHE / "doc" / f"{acc}_hdr.txt.gz"
    t = S._gz_read(key)
    if t is None:
        raw = S.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}-index-headers.html",
                    max_bytes=60_000)
        t = P.html_to_text(raw.decode("utf-8", "replace")) if raw else ""
        S._gz_write(key, t)
    return DL.parse_header(t)


def run(smoke: bool = False) -> int:
    t_start = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    quarters = [(2019, 1)] if smoke else [(y, q) for y in range(YEARS[0], YEARS[1] + 1) for q in (1, 2, 3, 4)]
    rows = []
    for y, q in quarters:
        r = S.quarter_index(y, q)
        rows += r
        log(f"index {y}Q{q}: {len(r)} deal-form filings")
    eps = DL.episodes(rows)
    ciks = sorted(eps)
    if smoke:
        ciks = ciks[:80]
    log(f"{len(rows)} deal-form filings, {len(ciks)} companies, {sum(len(eps[c]) for c in ciks)} episodes")
    data_end = date.today().isoformat()
    deals, failed = [], []

    def one(cik):
        sub = S.submissions(cik)
        if not sub:
            return [], f"{cik}: no submissions file"
        out = []
        for ep in eps[cik]:
            try:
                out.append(DL.build_deal(ep, sub, S.document, data_end, fetch_header=header, acquirer_sub=S.submissions))
            except Exception as e:  # noqa: BLE001 - one bad filing must not stop the dataset; it is listed
                out.append(None)
                return out, f"{cik} {ep[0]['date']}: {type(e).__name__}: {e}"
        return out, None

    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(one, c): c for c in ciks}
        for fu in as_completed(futs):
            got, err = fu.result()
            deals += [d for d in got if d]
            if err:
                failed.append(err)
            done += 1
            if done % 200 == 0:
                log(f"{done}/{len(ciks)} companies, {len(deals)} records, {len(failed)} failures, {time.time() - t_start:.0f}s")
    deals.sort(key=lambda d: (d["first_filing"]["date"], d["target_cik"]))
    DL.merge_resolicitations(deals)
    name = "deals_smoke" if smoke else "deals"
    with open(OUT / f"{name}.jsonl", "w") as fh:
        for d in deals:
            fh.write(json.dumps(d, sort_keys=True) + "\n")
    if smoke:   # parser debugging: the start of each target filing whose terms or symbol did not parse
        dd = OUT / "debug"
        dd.mkdir(exist_ok=True)
        for d in deals:
            if d["role"] == "target" and (not d["terms"]["type"] or not d["target_ticker"]):
                hits = list((S.CACHE / "doc").glob(f"{d['terms_source']}_*.txt.gz"))
                if hits:
                    (dd / f"{d['terms_source']}.txt").write_text(S._gz_read(hits[0])[:30_000])
    summ = DL.summary(deals)
    summ.update({"built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_end": data_end,
                 "quarters": f"{quarters[0][0]}Q{quarters[0][1]}-{quarters[-1][0]}Q{quarters[-1][1]}",
                 "deal_forms": list(S.DEAL_FORMS), "failures": len(failed), "failure_examples": failed[:20],
                 "source": "SEC EDGAR form indexes, submissions files and filing documents (public US government data)",
                 "seconds": round(time.time() - t_start)})
    (OUT / f"{name}_summary.json").write_text(json.dumps(summ, indent=1, sort_keys=True))
    # a few public filing extracts for the parser tests (first 60k characters, deterministic choice)
    if not smoke:
        sd = OUT / "samples"
        sd.mkdir(exist_ok=True)
        rnd = random.Random(7)
        pick = [d for d in deals if not d["excluded"]]
        rnd.shuffle(pick)
        kept = []
        for d in pick:
            if len(kept) >= 16:
                break
            acc = d["terms_source"]
            hits = list((S.CACHE / "doc").glob(f"{acc}_*.txt.gz"))
            if not hits:
                continue
            txt = S._gz_read(hits[0])[:60_000]
            with gzip.open(sd / f"{acc}.txt.gz", "wt") as fh:
                fh.write(txt)
            kept.append({"accession": acc, "deal_id": d["deal_id"], "type": d["terms"]["type"], "cash": d["terms"]["cash"],
                         "ratio": d["terms"]["ratio"]})
        (sd / "INDEX.json").write_text(json.dumps(kept, indent=1))
    log(json.dumps(summ, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(run("smoke" in sys.argv))
