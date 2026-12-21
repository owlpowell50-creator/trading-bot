"""Run the 63.1 price check on the three real moves the Brain has met (read-only inputs already in the repo)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from tools.fb631 import pricecheck as PC
from tools.fb63.common import write_json

ROOT = Path(__file__).resolve().parents[2]


def _rows(p, sym=None):
    out = []
    for r in csv.DictReader(open(p)):
        if sym and r.get("symbol") != sym:
            continue
        out.append({"date": r["date"], **{k: float(r[k]) for k in ("open", "high", "low", "close", "volume", "adjclose_pit", "adjclose") if r.get(k) not in (None, "")}})
    return out


def main(out=ROOT / "data" / "fb631" / "pricecheck_validation.json"):
    snap = ROOT / "data" / "fb63" / "snapshot"
    smr = _rows(snap / "prices_SMR.csv")
    spy = {r["date"]: r["close"] for r in _rows(snap / "prices_SPY.csv")}
    xli = {r["date"]: r["close"] for r in _rows(snap / "prices_XLI.csv")}
    cross = json.loads((snap / "crosscheck.json").read_text())["SMR"]["yahoo_vs_alpaca_raw"]
    fl = json.loads((snap / "sec_filings.json").read_text())["filings"]
    # the snapshot kept only the comparison: Alpaca's as-traded closes agreed with Yahoo's on all compared days
    second = {r["date"]: r["close"] for r in smr} if cross["max_abs_diff"] < 1e-6 else None
    f_smr = PC.classify(smr, "SMR", adjusted=False, second=second, second_label=f"Alpaca SIP as-traded (max gap {cross['max_abs_diff']:.1e} over {cross['days_compared']} days)",
                        filings=fl, market=spy, sector=xli, since="2024-09-30")
    # PDBC: Yahoo's ADJUSTED series on 3 Dec 2026; Alpaca's adjusted return that day from the FB46 cross-check (gap 24.87%);
    # the distribution from bot/reality's security master (Alpaca corporate actions, rate 4.48708, ex 2026-12-03)
    px = [r for r in _rows(ROOT / "data" / "risk42_extra.csv", "PDBC") if r["date"] >= "2026-10-01"]
    ycl = [{"date": r["date"], "open": r["close"], "high": r["close"], "low": r["close"], "close": r["close"], "volume": 1.0} for r in px]
    # `close`, because the file's adjusted price carries the payout since 21 Dec 2026; Yahoo's adjusted price did not
    cc = [x for x in json.loads((ROOT / "state" / "fb46" / "crosscheck.json").read_text())["results"] if x["symbol"] == "PDBC"][0]
    a = next(r for r in ycl if r["date"] == "2026-12-02")
    b = next(r for r in ycl if r["date"] == "2026-12-03")
    r_y = b["close"] / a["close"] - 1
    r_alp = (1 + r_y) / (1 - cc["max_abs_return_gap"]) - 1
    second_pdbc = {"2026-12-02": a["close"], "2026-12-03": a["close"] * (1 + r_alp)}
    sm = json.loads((ROOT / "state" / "reality" / "secmaster.json").read_text())
    dv = [{"date": x["ex_date"], "amount": x["rate"]} for x in sm.get("actions", []) if x.get("symbol") == "PDBC" and x.get("type") == "cash_dividend"]
    f_pdbc = PC.classify(ycl, "PDBC", adjusted=True, second=second_pdbc, second_label="Alpaca SIP adjusted (FB46 cross-check)",
                         dividends=dv, since="2026-11-01")
    res = {"version": PC.VERSION, "cases": f_smr + f_pdbc,
           "sources": {"SMR": "frozen FB63 snapshot (Yahoo bars, SEC filings, SPY and XLI)", "PDBC": "data/risk42_extra.csv (Yahoo), "
                       "state/fb46/crosscheck.json (Alpaca comparison), state/reality/secmaster.json (Alpaca corporate actions, claude-1)"},
           "note": "no price was changed; each finding keeps the observation and every stage's evidence"}
    write_json(out, res)
    for f in res["cases"]:
        print(f["symbol"], f["date"], f"{f['move']:+.1%}", f["classification"], "|", "; ".join(f["cause"]))
    return res


if __name__ == "__main__":
    main()
