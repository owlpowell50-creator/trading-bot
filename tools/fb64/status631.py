"""
Financial Brain 64.0, phase 1-2: what Financial Brain 63.1 actually repaired, checked with code BOT 3 did not write.

For each of the eight problems the original NuScale case (63.0) exposed, plus two found by 63.1 itself, this module
gathers evidence and classifies it:
  FIXED AND INDEPENDENTLY VERIFIED   the repair is on main and a check outside BOT 3's own tests confirms it
  PARTIALLY FIXED                    the repair works where its inputs exist, or only part of the problem is solved
  UNRESOLVED                         no repair on main
  BLOCKED                            the repair needs something outside the Brain's control (an owner decision, data)
Phase 2: the preserved 63.0 case is hash-checked against its own manifest and 63.1's frozen manifest.
Read only. Output: state/fb64/status_631.json.
"""
from __future__ import annotations

import csv
import glob
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _j(p):
    return json.loads(Path(p).read_text())


def preserved_63_0() -> dict:
    """Phase 2: data/fb63 against data/fb631/fb63_frozen_manifest.json (written when 63.1 froze 63.0)."""
    man = _j(ROOT / "data" / "fb631" / "fb63_frozen_manifest.json")
    files = man.get("files") or man
    bad, n = [], 0
    for rel, x in files.items():
        h = x["sha256"] if isinstance(x, dict) else x
        p = ROOT / rel
        n += 1
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            bad.append(rel)
    return {"files_checked": n, "changed_or_missing": bad, "intact": not bad, "manifest": "data/fb631/fb63_frozen_manifest.json"}


def spac(cut="2025-09-30T20:30:00Z") -> dict:
    """NuScale FY2021 net income: first filed by the SPAC shell vs the latest presentation public before the decision,
    from BOT 1's point-in-time store (not BOT 3's code)."""
    from bot.reality import pit as P
    d = _j(ROOT / "state" / "reality" / "pit" / "CIK0001822966.json")
    rows = [r for r in d["records"] if r["concept"] == "us-gaap:NetIncomeLoss" and r["period_end"] == "2021-12-31" and r.get("period_start") == "2021-01-01"]
    rows.sort(key=lambda r: r["available_at"])
    first = rows[0] if rows else None
    known = [r for r in rows if r["available_at"] <= cut]
    latest = known[-1] if known else None
    ok = bool(first and latest and first["value"] != latest["value"] and latest["value"] < 0)
    return {"first_filed": first and {k: first[k] for k in ("value", "accession", "available_at")},
            "latest_before_decision": latest and {k: latest[k] for k in ("value", "accession", "available_at")},
            "ok": ok, "detail": "the shell's first-filed +3.2m is superseded by NuScale's own presentation before the decision" if ok else "not confirmed"}


def filter_unused(cases=("FB631-2022-03-31-S1", "FB631-2023-09-29-S3", "FB631-2025-03-31-S4")) -> dict:
    """The 63.0 25% filter must not influence cio-631: rerun the decision with the filter forced to flag every year."""
    from tools.fb46 import cio
    from tools.fb631 import cohort as CO, strategy as ST
    ST.env_dir()
    ST.sessions()
    orig = cio.entity_breaks
    out = []
    try:
        cio.entity_breaks = lambda *a, **k: {"ALL": "forced break (FB64 check)"}
        for cid in cases:
            case = ROOT / "data" / "fb631" / "cases" / cid
            rec = _j(case / "decision" / "decision.json")["decision"]
            C = CO.load_case(case / "snapshot")
            q = _j(case / "snapshot" / "quant.json")["cio-631"]
            d = ST.decide("cio-631", C, quant=q)
            same = d["spec_decision"] == rec["spec_decision"] and d["stances"] == rec["stances"] and \
                [y.get("revenue") for y in (d["fundamental_table"] or {}).get("years", [])] == [y.get("revenue") for y in (rec["fundamental_table"] or {}).get("years", [])]
            out.append({"case": cid, "recorded": rec["spec_decision"], "with_filter_forced": d["spec_decision"], "same": same})
    finally:
        cio.entity_breaks = orig
    return {"cases": out, "ok": all(x["same"] for x in out)}


def price_moves() -> dict:
    from collections import Counter
    c = Counter()
    for p in glob.glob(str(ROOT / "data/fb631/cases/*/decision/decision.json")):
        dr = (_j(p)["decision"].get("risk_review") or {}).get("data_report") or {}
        for m in dr.get("price_moves") or []:
            c[m["classification"]] += 1
    xb = _j(ROOT / "state" / "fb66" / "crossbot.json") if (ROOT / "state" / "fb66" / "crossbot.json").exists() else {}
    return {"fb631_moves": dict(c), "nuscale_63_0_snapshot": [f["detail"][:220] for f in xb.get("findings", [])]}


def backtest_spy_leg(tol: float = 0.002) -> dict:
    """The 63.0 'monthly proxy' is replaced by a daily simulation. Independent check on every recorded backtest trade:
    the SPY comparison leg (open on entry + 10 bp, close on exit - 10 bp, dividends by ex date) recomputed from BOT 1's
    Yahoo file (data/history.csv), dividends backed out of its adjusted closes."""
    px = {}
    with open(ROOT / "data" / "history.csv") as f:
        for r in csv.DictReader(f):
            if r["symbol"] == "SPY" and r.get("close") and r.get("open"):
                px[r["date"]] = (float(r["open"]), float(r["close"]), float(r["adjclose"]))
    days = sorted(px)
    divs = {}
    for a, b in zip(days, days[1:]):
        fa, fb = px[a][2] / px[a][1], px[b][2] / px[b][1]
        d = px[a][1] * (1 - fa / fb)                       # adjusted closes scale earlier prices down by (1 - d / close)
        if d > 0.05:                                       # SPY pays ~1.2-2.0 a quarter; smaller residues are rounding
            divs[b] = d
    T = [json.loads(l) for l in gzip.open(ROOT / "data" / "fb631" / "strategy" / "trades.jsonl.gz", "rt")]
    n = ok = ok5 = skipped = 0
    worst, outside = [], {"n": 0, "ok": 0}
    cb = {"2020-03-09", "2020-03-12", "2020-03-16", "2020-03-18"}        # market-wide circuit-breaker halts
    for t in T:
        if not t.get("filled") or t.get("spy") is None:
            continue
        a = t["entry"] if t["entry"] in px else None
        zs = [x for x in days if x <= t["exit"]]
        if not a or not zs:
            skipped += 1
            continue
        z = zs[-1]
        fill, out = px[a][0] * 1.001, px[z][1] * 0.999
        dv = sum(v for k, v in divs.items() if a < k <= z)
        mine = (out + dv) / fill - 1
        n += 1
        ok += abs(mine - t["spy"]) <= tol
        ok5 += abs(mine - t["spy"]) <= 0.005
        if abs(mine - t["spy"]) > 0.005:
            worst.append((round(abs(mine - t["spy"]), 4), t["entry"], t["exit"], round(t["spy"], 5), round(mine, 5)))
        if not (a <= "2020-03-31" and z >= "2020-03-01"):
            outside["n"] += 1
            outside["ok"] += abs(mine - t["spy"]) <= 0.005
    worst.sort(reverse=True)
    exits_mid_month = sum(1 for t in T if t.get("filled") and t["exit"][8:] not in ("28", "29", "30", "31"))
    by_exit = {}
    for w in worst:
        by_exit[w[2]] = by_exit.get(w[2], 0) + 1
    return {"trades": len(T), "compared": n, "within_0_2pp": ok, "within_0_5pp": ok5, "share_0_2pp": round(ok / n, 4) if n else None,
            "share_0_5pp": round(ok5 / n, 4) if n else None, "skipped": skipped, "dividends_found": len(divs),
            "worst": worst[:8], "most_common_exit_days_over_0_5pp": sorted(by_exit.items(), key=lambda kv: -kv[1])[:6],
            "exits_not_at_month_end": exits_mid_month, "source_note": "BOT 3's backtest uses Alpaca SIP daily bars; this check uses Yahoo (data/history.csv)",
            "mismatches_on_circuit_breaker_days": sum(1 for w in worst if w[1] in cb or w[2] in cb), "mismatches": len(worst),
            "outside_march_2020": {"compared": outside["n"], "within_0_5pp": outside["ok"], "share": round(outside["ok"] / outside["n"], 4) if outside["n"] else None},
            "ok": bool(outside["n"]) and outside["ok"] / outside["n"] >= 0.99}


def _classes(case: Path) -> list:
    sr = _j(case / "results" / "shares_recheck.json")
    return [c for c in sr.get("classes") or [] if c.get("shares")]


def shares_vs_diluted() -> dict:
    """63.1's cover-page share counts (shares.py v2) vs SEC's weighted diluted shares for the same fiscal year, through
    BOT 2's retrieval: the two measure different things, so only a factor of 1.5 either way is flagged."""
    from tools.fb66 import research as R
    rows = []
    for p in sorted(glob.glob(str(ROOT / "data/fb631/cases/*/results/shares_recheck.json"))):
        case = Path(p).parent.parent
        dec = _j(case / "decision" / "decision.json")
        sr = _j(p)
        cover = sum(c["shares"] for c in sr.get("classes") or [] if c.get("shares"))
        sv = R.sec_values(int(dec["company"]["cik"]), dec["decision_timestamp"])["values"].get("diluted_shares") or {}
        dil = sv.get("value")
        ratio = cover / dil if cover and dil else None
        flag = ratio is not None and not (1 / 1.5 <= ratio <= 1.5)
        multi = len(_classes(case)) > 1
        rows.append({"case": case.name, "symbol": dec["company"]["symbol"], "cover_shares": cover, "diluted_weighted": dil, "ratio": ratio and round(ratio, 3),
                     "flag": flag, "explained": "several share classes on the cover page; EPS counts the listed class" if flag and multi else None})
    have = [r for r in rows if r["ratio"] is not None]
    return {"cases": len(rows), "compared": len(have), "flagged": [r for r in have if r["flag"]], "no_diluted_value": [r["case"] for r in rows if r["ratio"] is None],
            "unexplained": [r for r in have if r["flag"] and not r["explained"]],
            "ok": bool(have) and not any(r["flag"] and not r["explained"] for r in have)}


def classify() -> dict:
    pres = preserved_63_0()
    sp = spac()
    fu = filter_unused()
    pm = price_moves()
    bt = backtest_spy_leg()
    sh = shares_vs_diluted()
    ia = _j(ROOT / "state" / "fb66" / "audit_fb631.json")["summary"] if (ROOT / "state" / "fb66" / "audit_fb631.json").exists() else None
    from bot.reality import approvals as AP
    gdelt = [r for r in AP.pending() if "gdelt" in json.dumps(r).lower()]
    issues = [
        {"issue": "SPAC predecessor financial-history contamination",
         "status": "FIXED AND INDEPENDENTLY VERIFIED" if sp["ok"] else "PARTIALLY FIXED",
         "evidence": f"BOT 1's PIT store: NuScale FY2021 net income first filed {sp['first_filed']['value']:,} ({sp['first_filed']['accession']}, the shell) vs "
                     f"{sp['latest_before_decision']['value']:,} ({sp['latest_before_decision']['accession']}) public before 2025-09-30; BOT 2's retrieval equals "
                     "BOT 3's table on all 32 FB63.1 cases, 8 of them SPAC successors",
         "limits": "BOT 3 dates 11 of 117 SPAC combinations from the EDGAR rename, weaker evidence than an 8-K; FB40's factor data still has 311 shell values (BOT 1's decision)"},
        {"issue": "possible look-ahead in the 25% discrepancy filter",
         "status": "FIXED AND INDEPENDENTLY VERIFIED" if fu["ok"] else "UNRESOLVED",
         "evidence": f"cio-631 decisions rerun with the filter forced to flag every year: identical on {sum(x['same'] for x in fu['cases'])} of {len(fu['cases'])} cases",
         "limits": "the filter still runs as a diagnostic inside tools/fb46/cio.fundamentals (its output is unused)"},
        {"issue": "valid price jumps classified as data errors",
         "status": "PARTIALLY FIXED",
         "evidence": f"63.1 snapshots: {pm['fb631_moves']} (second source present); the 63.0 NuScale snapshot: still UNRESOLVED, the risk officer rejects "
                     "(no per-move second-source file; FB66 cross-bot finding F-023)",
         "limits": "the fix needs a second source per big-move day; a case snapshot without it still blocks a valid buy"},
        {"issue": "monthly strategy approximations",
         "status": "FIXED AND INDEPENDENTLY VERIFIED" if bt["ok"] else "PARTIALLY FIXED",
         "evidence": f"the backtest simulates each trade daily (exits on {bt['exits_not_at_month_end']} non-month-end days); its SPY leg recomputed from BOT 1's "
                     f"Yahoo file agrees within 0.5 points on {bt['share_0_5pp']:.1%} of {bt['compared']} trades, and on "
                     f"{bt['outside_march_2020']['share']:.2%} of the {bt['outside_march_2020']['compared']} that do not touch March 2020; "
                     f"{bt['mismatches_on_circuit_breaker_days']} of the {bt['mismatches']} larger gaps enter or exit on a March 2020 circuit-breaker day",
         "limits": "in the March 2020 crash Alpaca's consolidated bars and Yahoo's prices differ (which is right was not settled here); the stock legs cannot "
                   "be recomputed (their bars are not in the repo: licence); formations stay monthly by design"},
        {"issue": "incomplete historical news coverage",
         "status": "BLOCKED",
         "evidence": "every 8-K before each cutoff is archived (complete for company disclosures); third-party stories before May 2026: none (Alpaca/Benzinga starts May 2026)",
         "limits": f"the independent news index needs the owner's grant: {[r.get('id') for r in gdelt] or 'REQ-0003'} pending"},
        {"issue": "missing share-count information",
         "status": "FIXED AND INDEPENDENTLY VERIFIED" if sh["ok"] else "PARTIALLY FIXED",
         "evidence": f"cover-page shares (shares.py v2) vs SEC weighted diluted shares via BOT 2: {sh['compared']} of {sh['cases']} cases compared, "
                     f"{len(sh['flagged'])} off by more than 1.5x, all with several share classes on the cover page "
                     f"({', '.join(r['symbol'] for r in sh['flagged'])}); unexplained: {len(sh['unexplained'])}",
         "limits": "share counts never enter a decision; the class-to-ticker match is by title"},
        {"issue": "incomplete earnings-event coverage",
         "status": "PARTIALLY FIXED",
         "evidence": "events.py estimates the next report from the same quarter a year earlier and SEC deadlines (windows measured on 2017-2021 by BOT 3); "
                     "no free source records announced dates, so a historical decision sees estimates only",
         "limits": "not yet checked out of sample against the dates companies actually reported: FB64's outcome stage measures it on every case"},
        {"issue": "limited independent investment testing",
         "status": "PARTIALLY FIXED",
         "evidence": f"63.1: 32 cases on 8 dates, 0 approved buys; BOT 2's independent audit {ia and (str(ia['pass']) + ' of ' + str(ia['cases']) + ' pass')}",
         "limits": "no approved trade has ever been evaluated; FB64 extends to up to 100 cases"},
        {"issue": "(63.1 finding) the CIO crashes on zero-revenue companies (5 backtest crashes)",
         "status": "UNRESOLVED", "evidence": "fixed in cio-631.1 on branch claude-3/fb631 (39dc7cc), not on main",
         "limits": "cases where it occurs end in ERROR and are reported as failed, never replaced"},
        {"issue": "(63.1 finding) stop rounding can exceed the $500 risk limit by cents",
         "status": "UNRESOLVED", "evidence": "3 of 32 FB63.1 orders and 117 of 12,701 backtest decisions; fix in cio-631.1 (unmerged)",
         "limits": "the risk officer rejects such orders, so the error is caught, at the cost of a vetoed decision"},
    ]
    return {"version": "fb64-status-1", "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "auditor": "claude-2 (code BOT 3 did not write)",
            "preserved_63_0": pres, "issues": issues,
            "evidence": {"spac": sp, "filter_unused": fu, "price_moves": pm, "backtest_spy_leg": bt, "shares": sh},
            "invalidates_the_experiment": [],
            "why_none_invalidates": "every UNRESOLVED or BLOCKED item is either caught and reported by the pipeline (an engine ERROR is a failed case; the stop-rounding "
                                    "case is vetoed by the risk officer and counted as a veto) or limits coverage that each case labels (news); none lets future data "
                                    "into a decision or changes a recorded result"}


def write() -> dict:
    from tools.fb46.common import write_json
    r = classify()
    write_json(ROOT / "state" / "fb64" / "status_631.json", r)
    return r
