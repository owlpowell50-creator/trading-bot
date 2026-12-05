"""
pitfund.py - point-in-time annual fundamentals for the CIO (Financial Brain 63.1).

The rule that replaces Financial Brain 63.0's first-filed values and the CIO's 25% "entity break" filter:

  For each fiscal year, use the LATEST presentation of the value that was public BEFORE the decision time
  (bot/reality/pit.py: one record per fact and filing; available one minute after EDGAR acceptance, after-hours
  filings from 06:00 the next business day, date-only records from the next session's open), taken only from
  10-K filings by the registrant itself. A value filed by a SPAC shell before its business combination is never used
  for the operating company (tools/fb631/continuity.py); a pre-combination year with no registrant presentation yet
  is UNRESOLVED and left out, with the reason recorded.

Why: investors at the decision time could see the restated or re-presented figures, so the latest pre-decision
presentation is what they knew; it needs no threshold, it never reads a filing made after the decision (records with
a later availability are invisible to as_of), and it keeps legitimate restatements instead of dropping the year.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from . import continuity as CT

LABELS = {  # same concepts and priority as tools/factor_data.py FLOW (the CIO's engine)
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue", "OilAndGasRevenue"],
    "gross_profit": ["GrossProfit"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
}
ANNUAL = ("10-K", "10-K/A", "10-KT", "10-KT/A")
VERSION = "fb631-pitfund-1"


def _days(a: Optional[str], b: Optional[str]) -> Optional[int]:
    try:
        return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days
    except (TypeError, ValueError):
        return None


def records(cf: dict, acc: dict, ingested_at: str, cal=None, clock: str = "utc") -> list:
    from bot.reality import pit as P
    concepts = {f"us-gaap:{c}" for cs in LABELS.values() for c in cs}
    return P.from_companyfacts(cf, acc, ingested_at, cal=cal, clock=clock, concepts=concepts)


def table(recs: list, decided_at: datetime, cont: dict, n_years: int = 5) -> dict:
    """The CIO's fundamental table as known at `decided_at`, with provenance and exclusions."""
    from bot.reality import pit as P
    t = decided_at.astimezone(timezone.utc).isoformat()
    known = P.known_at(recs, t)
    best: Dict[str, Dict[str, dict]] = {k: {} for k in LABELS}
    excluded: List[dict] = []
    for r in known:
        if r.get("form") not in ANNUAL or not r.get("period_start"):
            continue
        d = _days(r["period_start"], r["period_end"])
        if d is None or not 330 <= d <= 400:
            continue
        concept = r["concept"].split(":", 1)[1]
        for label, cs in LABELS.items():
            if concept not in cs:
                continue
            cls = CT.value_class(r.get("available_at"), r["period_end"], cont)
            if not CT.usable(cls):
                excluded.append({"label": label, "period_end": r["period_end"], "value": r["value"], "accession": r["accession"],
                                 "available_at": r["available_at"], "class": cls})
                continue
            cur = best[label].get(r["period_end"])
            rank = (r["available_at"], -cs.index(concept))
            if cur is None or rank > cur["_rank"]:
                best[label][r["period_end"]] = {**r, "_rank": rank, "class": cls}
    ends = sorted(best["revenue"])[-n_years:]
    rows, used = [], []
    for e in ends:
        row = {"fiscal_year_end": e}
        prov = {}
        for label in LABELS:
            r = best[label].get(e)
            row[label] = float(r["value"]) if r else None
            if r:
                prov[label] = {"value": float(r["value"]), "accession": r["accession"], "form": r["form"], "available_at": r["available_at"],
                               "revision": r.get("revision"), "first_reported": r.get("original_value"), "class": r["class"],
                               "concept": r["concept"]}
                used.append(r)
        row["filed"] = (prov.get("revenue") or {}).get("available_at", "")[:10] or None
        row["provenance"] = prov
        rows.append(row)
    shell_periods = sorted({x["period_end"] for x in excluded})
    unresolved = [p for p in shell_periods if p not in best["revenue"] and p not in best["net_income"]]
    leak = P.leak_check(t, used)
    restated = [{"fiscal_year_end": r["fiscal_year_end"], "label": k, "first_reported": v["first_reported"], "used": v["value"],
                 "accession": v["accession"]} for r in rows for k, v in r["provenance"].items()
                if v["first_reported"] is not None and float(v["first_reported"]) != v["value"]]
    return {"available": bool(rows), "as_of": t, "years": rows, "method": VERSION,
            "rule": "latest 10-K presentation public before the decision, registrant filings only (no SPAC shell values)",
            "excluded_shell_values": excluded, "unresolved_periods": unresolved, "revised_since_first_report": restated,
            "continuity": cont, "leak_check": leak}


def fundamentals(cf: dict, sub: dict, decided_at: datetime, ingested_at: str = "", cal=None, clock: str = "utc",
                 former_names: Optional[list] = None, current_name: str = "") -> dict:
    """One call for the CIO: EDGAR companyfacts + submissions -> the point-in-time table."""
    from bot.reality import pit as P
    acc = P.accession_times(sub)
    rows = [{"accessionNumber": a, "acceptanceDateTime": v["accepted_raw"], "form": v["form"], "items": v.get("items")} for a, v in acc.items()]
    cont = CT.classify(rows, former_names if former_names is not None else sub.get("formerNames") or [], current_name or sub.get("name") or "", decided_at)
    return table(records(cf, acc, ingested_at, cal, clock), decided_at, cont)
