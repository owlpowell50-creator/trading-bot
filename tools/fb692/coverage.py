"""coverage.py - GitHub: first-filed annual values of the concepts FB40 does not carry (FB692-PROTOCOL-1 COVERAGE), for
every filer FB40's bars match, from EDGAR's companyfacts.zip (www.sec.gov, approved, free). No concept stands in for
another: each label keeps its own concept, a missing one stays missing, and a later amended value is kept beside the
first-filed one as a revision.

Per filer and concept: [[end, value, filed, accession, form]] of the FIRST filing for each fiscal-year end, and
revisions [[end, value, filed, accession]] where a later annual filing reported a different value (restatements)."""
from __future__ import annotations

import gzip
import json
import time
import zipfile
from datetime import date
from pathlib import Path

from tools import factor_data as FD
from tools.fb692 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "fb692"
OUT = DATA / "coverage.json.gz"
INSTANT = {"AssetsCurrent", "LiabilitiesCurrent", "AccountsReceivableNetCurrent", "InventoryNet", "AccountsPayableCurrent",
           "LongTermDebt", "LongTermDebtNoncurrent"} | {c for c in PR.COVERAGE["debt"] if c.startswith("LongTermDebtMaturities")}
UNIT = {"USD"}


def concepts() -> dict:
    out = {}
    for grp, d in PR.COVERAGE.items():
        if isinstance(d, dict):
            for c, meaning in d.items():
                out[c] = {"group": grp, "meaning": meaning}
    return out


def first_filed(node: dict, instant: bool) -> tuple:
    by, rev = {}, []
    for unit, obs in (node.get("units") or {}).items():
        if unit not in UNIT:
            continue
        for o in obs:
            if o.get("form") not in FD.ANNUAL or o.get("val") is None:
                continue
            end = o.get("end")
            if not end:
                continue
            if instant:
                if o.get("start"):
                    continue
            else:
                try:
                    d = (date.fromisoformat(end) - date.fromisoformat(o["start"])).days
                except (KeyError, ValueError):
                    continue
                if not 330 <= d <= 400:
                    continue
            rec = [end, float(o["val"]), o["filed"], o.get("accn"), o.get("form")]
            if end not in by or rec[2] < by[end][2]:
                if end in by:
                    rev.append(by[end])
                by[end] = rec
            else:
                rev.append(rec)
    firsts = sorted(by.values())
    revisions = sorted({(r[0], r[1], r[2], r[3]) for r in rev if r[0] in by and abs(r[1] - by[r[0]][1]) > 1e-6 * max(1.0, abs(by[r[0]][1]))})
    return firsts, [list(r) for r in revisions]


def run(ciks: set, zpath: Path, log=print) -> dict:
    t0 = time.time()
    C = concepts()
    per, n = {}, 0
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            if not info.filename.endswith(".json"):
                continue
            c = str(int(info.filename.split("CIK")[-1][:10])) if "CIK" in info.filename else None
            if c not in ciks:
                continue
            try:
                cf = json.loads(z.read(info))
            except Exception:  # noqa: BLE001
                continue
            g = (cf.get("facts") or {}).get("us-gaap") or {}
            row = {}
            for concept in C:
                if concept in g:
                    f, r = first_filed(g[concept], concept in INSTANT)
                    if f:
                        row[concept] = {"first": f, "revisions": r}
            per[c] = row
            n += 1
    DATA.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt") as fh:
        json.dump(per, fh)
    stats = summary(per, C)
    log(f"coverage: {n} filers ({time.time() - t0:.0f}s)", flush=True)
    return stats


def summary(per: dict, C: dict = None, recent: str = "2024-06-30") -> dict:
    C = C or concepts()
    out = {}
    for concept, meta in C.items():
        have = [r[concept] for r in per.values() if concept in r]
        latest = sum(1 for h in have if h["first"][-1][0] >= recent)
        years = [len(h["first"]) for h in have]
        revs = sum(len(h["revisions"]) for h in have)
        out[concept] = {"group": meta["group"], "meaning": meta["meaning"], "filers_any": len(have),
                        "filers_with_fiscal_year_ending_after_" + recent: latest,
                        "median_years": sorted(years)[len(years) // 2] if years else 0, "revisions_recorded": revs}
    return {"filers": len(per), "concepts": out, "rule": PR.COVERAGE["rule"]}


def metrics(row: dict, rev_lists: dict = None) -> dict:
    """Derived, documented measures for one filer's latest fiscal year (each needs every input from the SAME fiscal
    year; otherwise None): cash conversion (days), debt due within 24 months, stock compensation and buybacks
    against revenue, acquisition spending against revenue."""
    def last(c):
        f = (row.get(c) or {}).get("first") or []
        return f[-1] if f else None

    def at(c, end):
        for r in (row.get(c) or {}).get("first") or []:
            if abs((date.fromisoformat(r[0]) - date.fromisoformat(end)).days) <= 20:
                return r[1]
        return None
    rev = (rev_lists or {}).get("revenue") or []
    out = {}
    if rev:
        end, R = rev[-1][0], rev[-1][1]
        cogs = ((rev_lists or {}).get("cogs") or [[None, None]])[-1]
        ar, inv, ap = at("AccountsReceivableNetCurrent", end), at("InventoryNet", end), at("AccountsPayableCurrent", end)
        c_ = cogs[1] if cogs and cogs[0] and abs((date.fromisoformat(cogs[0]) - date.fromisoformat(end)).days) <= 20 else None
        if R and R > 0:
            out["dso_days"] = round(ar / R * 365, 1) if ar is not None else None
            out["sbc_to_revenue"] = round(at("ShareBasedCompensation", end) / R, 4) if at("ShareBasedCompensation", end) is not None else None
            out["buybacks_to_revenue"] = round(at("PaymentsForRepurchaseOfCommonStock", end) / R, 4) if at("PaymentsForRepurchaseOfCommonStock", end) is not None else None
            a = at("PaymentsToAcquireBusinessesNetOfCashAcquired", end)
            out["acquisitions_to_revenue"] = round(a / R, 4) if a is not None else None
            pf = at("BusinessAcquisitionsProFormaRevenue", end)
            out["pro_forma_revenue_gap"] = round(pf / R - 1, 4) if pf is not None else None
        if c_ and c_ > 0:
            out["dio_days"] = round(inv / c_ * 365, 1) if inv is not None else None
            out["dpo_days"] = round(ap / c_ * 365, 1) if ap is not None else None
        if None not in (out.get("dso_days"), out.get("dio_days"), out.get("dpo_days")):
            out["cash_conversion_days"] = round(out["dso_days"] + out["dio_days"] - out["dpo_days"], 1)
        out["fiscal_year_end"] = end
    ld = last("LongTermDebt")
    if ld:
        y1 = at("LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths", ld[0])
        y2 = at("LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo", ld[0])
        if y1 is not None and y2 is not None and ld[1] > 0:
            out["debt_due_24m_share"] = round((y1 + y2) / ld[1], 4)
            out["debt_as_of"] = ld[0]
    return out
