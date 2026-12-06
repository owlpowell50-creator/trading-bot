"""
trust.py - the trust label of one financial value, with its components (Phase 11; standard library only, so the CIO,
the risk officer, retrieval and the decision engines can call it in the bots' bare Python).

A value record is a dict: value, label (revenue / net_income / assets / shares ...), class (shell / accounting
predecessor / post-merger / valid continuous / unresolved), basis (8-K 5.06 / rename date (weaker) / None), form, filed,
end, concept_status (mapped / verified equivalent / unverified), share_check (consistent / unverified / inconsistent),
restated_later (bool). Missing fields count as unknown, never as fine.

Components, each "ok", a limitation, or a failure:
  availability  the value exists and was filed before the as-of date
  identity      who presented it: valid continuous / post-merger / accounting predecessor; unresolved; a shell
  evidence      the identity's basis: an 8-K 5.06, or the weaker EDGAR rename date
  timeliness    the period ended within 15 months of the as-of date
  form          an annual report (10-K family) or another form
  concept       the FB40 map, a verified equivalent, or an unverified concept
  validity      negative revenue or non-positive total assets are invalid; zero revenue is valid but defeats ratios
  shares        a count consistent with the diluted average, unverified, or inconsistent (one class of several)
  revision      restated later (the first-filed value is still what was known then)

Labels, first match wins: MISSING (no value, or not public yet) > INVALID (a shell's value used for the operating
company, an invalid number, an inconsistent share count) > UNRESOLVED (presenter or concept equivalence not established)
> VERIFIED WITH LIMITATIONS (usable, with a limitation) > VERIFIED.
"""
from __future__ import annotations

import gzip
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABELS = ("VERIFIED", "VERIFIED WITH LIMITATIONS", "UNRESOLVED", "INVALID", "MISSING")
ANNUAL = ("10-K", "10-K/A", "10-KT", "10-KT/A")
STALE_DAYS = 456


def label(rec: dict, as_of: str) -> dict:
    c, why = {}, []
    v = rec.get("value")
    if v is None:
        c["availability"] = "missing"
    elif not rec.get("filed") or rec["filed"] >= as_of[:10]:
        c["availability"] = "not public at the as-of date"
    else:
        c["availability"] = "ok"
    cls = rec.get("class")
    c["identity"] = ("ok" if cls in ("valid continuous", "post-merger", "accounting predecessor") else
                     "shell: describes another business" if cls == "shell" else
                     "unresolved presenter" if cls == "unresolved" else "unknown presenter")
    b = rec.get("basis")
    c["evidence"] = "ok" if b in (None, "8-K 5.06") else "weaker: " + b
    try:
        age = (date.fromisoformat(as_of[:10]) - date.fromisoformat(rec["end"][:10])).days if rec.get("end") else None
    except ValueError:
        age = None
    limit = STALE_DAYS + (366 if rec.get("comparative") else 0)      # a prior-year comparative is a year older by design
    c["timeliness"] = "ok" if age is not None and age <= limit else "stale: period ended over 15 months before" if age else "unknown"
    c["form"] = "ok" if rec.get("form") in ANNUAL else f"not an annual report ({rec.get('form')})"
    cs = rec.get("concept_status", "mapped")
    c["concept"] = "ok" if cs == "mapped" else "verified equivalent" if cs == "verified equivalent" else "unverified concept"
    lab = rec.get("label") or ""
    if v is not None and (lab.startswith("revenue") and v < 0 or lab == "assets" and v <= 0):
        c["validity"] = "invalid number"
    elif v == 0 and lab.startswith("revenue"):
        c["validity"] = "zero: ratios on it are undefined"
    else:
        c["validity"] = "ok"
    sc = rec.get("share_check")
    if lab.startswith("shares"):
        c["shares"] = "ok" if sc == "consistent" else "inconsistent with the diluted average" if sc == "inconsistent" else "unverified"
    c["revision"] = "restated later" if rec.get("restated_later") else "ok"
    info = {}                                    # filer-level facts reported beside the label, never folded into a score
    for k in ("continuity", "completeness", "independent_verification", "corporate_actions"):
        if rec.get(k) is not None:
            info[k] = rec[k]
    if c["availability"] != "ok":
        out = "MISSING"
    elif cls == "shell" or c["validity"] == "invalid number" or c.get("shares", "").startswith("inconsistent"):
        out = "INVALID"
    elif cls == "unresolved" or c["concept"] == "unverified concept" or c["identity"] == "unknown presenter":
        out = "UNRESOLVED"
    elif any(x != "ok" for x in c.values()):
        out = "VERIFIED WITH LIMITATIONS"
    else:
        out = "VERIFIED"
    why = [f"{k}: {x}" for k, x in c.items() if x != "ok"]
    return {"label": out, "components": c, "limitations": why, "filer": info, "as_of": as_of}


def profile(filer: dict, verification: dict = None) -> dict:
    """Filer-level components (Phase 11) from a state/fb691 filer record: identity continuity, period completeness
    (fiscal years with both net income and revenue, between the first and the last), independent verification."""
    comb = filer.get("comb") or {}
    lists = filer.get("v2")
    lists = lists[-1][1] if isinstance(lists, list) else (lists or {})
    ni = sorted({e[:4] for e, _, _ in lists.get("net_income") or []})
    rv = {e[:4] for e, _, _ in lists.get("revenue") or []}
    span = list(range(int(ni[0]), int(ni[-1]) + 1)) if ni else []
    have = [y for y in span if str(y) in ni and str(y) in rv]
    v = None
    if verification:
        case = next((c for c in verification.get("cases", []) if str(c.get("cik")) == str(filer.get("cik"))), None)
        v = None if case is None else ("passed" if case.get("pass") else "failed")
    return {"continuity": "continuous" if comb.get("kind") == "continuous" else
            f"identity changed at {comb.get('closing')} ({comb.get('basis')})" if comb.get("kind") == "combined" else "a shell",
            "completeness": f"{len(have)} of {len(span)} fiscal years with net income and revenue" if span else "no annual data",
            "independent_verification": v or "not sampled",
            "corporate_actions": "market value uses the split factor of the bars at the share count's date (FB40)"}


def record_of(x: dict, label_: str, basis=None) -> dict:
    """A trust record from one audit 'records_v1' / 'records_v2' entry."""
    cs = "verified equivalent" if "(verified equivalent)" in (x.get("concept") or "") else "mapped"
    return {"value": x.get("value"), "label": label_, "class": x.get("class") or "valid continuous", "basis": basis,
            "form": "10-K", "filed": x.get("filed"), "end": x.get("end"), "concept_status": cs,
            "comparative": label_ == "revenue_prior_year"}


def cmd_trust(argv: list):
    """trust CIK [YYYY-MM]: the label of every value FB40 read for that filer in that month, before and after the repair."""
    if not argv:
        print("usage: python -m tools.fb691 trust CIK [YYYY-MM]")
        return
    cik = int(argv[0])
    p = ROOT / "state" / "fb691" / "audit.json.gz"
    if not p.exists():
        print("no audit yet (run the FB69.1 workflow)")
        return
    with gzip.open(p, "rt") as fh:
        rows = [r for r in json.load(fh)["rows"] if r["cik"] == cik]
    if not rows:
        print(f"CIK {cik} is not among the audited filers (former shells and controls)")
        return
    rows.sort(key=lambda r: r["month"])
    r = next((x for x in rows if x["month"] == argv[1]), None) if len(argv) > 1 else rows[-1]
    if r is None:
        print(f"no audited month {argv[1]} for CIK {cik}; months: {rows[0]['month']}..{rows[-1]['month']}")
        return
    as_of = r["month"] + "-28"
    for side in ("records_v1", "records_v2"):
        print(f"{r['month']} CIK {cik} - {'FB40 as frozen (v1)' if side == 'records_v1' else 'after the FB69.1 repair (v2)'}")
        for k, x in (r.get(side) or {}).items():
            t = label(record_of(x, k, x.get("basis")), as_of)
            print(f"  {k:20s} {str(x.get('value')):>16s} {x.get('accession') or '':22s} {t['label']:26s} {'; '.join(t['limitations'])[:90]}")


def summary(audit_rows: list) -> dict:
    """Labels of every value FB40 read in the audited stock-months, as frozen and after the repair."""
    out = {}
    for side in ("records_v1", "records_v2"):
        n = {k: 0 for k in LABELS}
        for r in audit_rows:
            in_u = r.get("v1f" if side == "records_v1" else "v2")
            if not in_u:
                continue
            for k, x in (r.get(side) or {}).items():
                if k == "shares":
                    continue
                n[label(record_of(x, k, x.get("basis")), r["month"] + "-28")["label"]] += 1
        out["v1 (as frozen)" if side == "records_v1" else "v2 (repaired)"] = n
    return out
