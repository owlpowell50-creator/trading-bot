"""
FB68 research snapshots from SEC EDGAR (public-domain US government data), fetched in GitHub (the chat workspace cannot
reach sec.gov). For each company in data/fb68/SEC_REQUEST.json: companyfacts reduced to annual 10-K facts filed since 2010
(us-gaap and dei; every unit), and the submissions summary (name, SIC, tickers, former names, fiscal year end and the
10-K, 10-Q and 8-K filing list with EDGAR acceptance times). The selection rule for each group is written in the request
file and in each company's meta file. Nothing here trades or touches BOT 1's stores.

  python -m tools.fb68.secfetch            # in GitHub (Actions -> FB68 SEC research snapshots)
"""
from __future__ import annotations

import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "fb68" / "sec"
REQ = ROOT / "data" / "fb68" / "SEC_REQUEST.json"
FORMS = ("10-K", "10-K/A", "10-KT", "10-KT/A")


def reduce_facts(cf: dict, since: str = "2010-01-01") -> dict:
    out = {"cik": cf.get("cik"), "entityName": cf.get("entityName"), "facts": {}}
    kept = dropped = 0
    for tax in ("us-gaap", "dei", "srt"):
        for concept, body in (cf.get("facts") or {}).get(tax, {}).items():
            units = {}
            for u, rows in (body.get("units") or {}).items():
                rs = [r for r in rows if (r.get("form") in FORMS or tax == "dei") and (r.get("filed") or "") >= since]
                for r in rs:
                    r.pop("frame", None)
                kept += len(rs)
                dropped += len(rows) - len(rs)
                if rs:
                    units[u] = rs
            if units:
                out["facts"].setdefault(tax, {})[concept] = {"label": body.get("label"), "units": units}
    out["kept"], out["dropped_not_annual_or_before_2010"] = kept, dropped
    return out


def reduce_submissions(sub: dict) -> dict:
    r = (sub.get("filings") or {}).get("recent") or {}
    keys = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument"]
    n = len(r.get("accessionNumber", []))
    fl = [{k: r.get(k, [None] * n)[i] for k in keys} for i in range(n)]
    fl = [f for f in fl if f["form"] in FORMS + ("10-Q", "10-Q/A", "8-K", "8-K/A", "NT 10-K", "NT 10-Q", "S-4", "S-4/A", "425", "DEFM14A", "8-K12B", "15-12B", "25-NSE")]
    return {"cik": int(sub.get("cik") or 0), "name": sub.get("name"), "sic": sub.get("sic"), "sicDescription": sub.get("sicDescription"),
            "tickers": sub.get("tickers"), "exchanges": sub.get("exchanges"), "formerNames": sub.get("formerNames"), "fiscalYearEnd": sub.get("fiscalYearEnd"),
            "entityType": sub.get("entityType"), "category": sub.get("category"), "filings": fl,
            "note": "the 'recent' block of the submissions file (about the last 1,000 filings)"}


def main() -> int:
    from tools.fb63 import fetch as FX
    req = json.loads(REQ.read_text())
    DIR.mkdir(parents=True, exist_ok=True)
    done, failed = [], []
    for grp in req["groups"]:
        for c in grp["companies"]:
            cik = int(c["cik"])
            p = DIR / f"CIK{cik:010d}.json.gz"
            if p.exists() and not req.get("refresh"):
                continue
            try:
                cf = FX.sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
                sub = FX.submissions(cik)
                red = reduce_facts(cf)
                with gzip.open(p, "wt") as fh:
                    json.dump(red, fh, separators=(",", ":"))
                s = reduce_submissions(sub)
                with gzip.open(DIR / f"CIK{cik:010d}.submissions.json.gz", "wt") as fh:
                    json.dump(s, fh, separators=(",", ":"))
                meta = {"cik": cik, "ticker": c["ticker"], "name": s["name"], "sic": s["sic"], "sicDescription": s["sicDescription"],
                        "group": grp["group"], "selection_rule": grp["rule"], "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "source": f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json and submissions/CIK{cik:010d}.json",
                        "facts_kept": red["kept"], "licence": "SEC EDGAR data: US government work, public domain"}
                p.with_name(p.name.replace(".json.gz", ".meta.json")).write_text(json.dumps(meta, indent=1) + "\n")
                done.append(c["ticker"])
                print(f"{c['ticker']}: {s['name']} SIC {s['sic']}: {red['kept']} facts", flush=True)
            except Exception as e:  # noqa: BLE001
                failed.append({"ticker": c["ticker"], "cik": cik, "error": f"{type(e).__name__}: {str(e)[:160]}"})
                print(f"{c['ticker']}: FAILED {e}", flush=True)
    (DIR / "FETCH_LOG.json").write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "fetched": done, "failed": failed}, indent=1) + "\n")
    return 1 if failed and not done else 0


if __name__ == "__main__":
    sys.exit(main())
