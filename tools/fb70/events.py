"""events.py - the two detectors that need more than the annual panel:

  A14  supply-chain demand shift: a documented supplier -> customer link (PROJECT TITAN's network, each with its source)
       whose customer shows a capex jump (A04) or revenue acceleration (A01) in the latest scan
  A15  unexpected reaction to an earnings release: revenue against the company's OWN prior guidance (published with the
       previous release, so known before) and the next session's return against SPY (Alpaca daily bars, in GitHub).
       Only the companies PROJECT REALITY has releases for (state/reality/earnings_*.json) - coverage is reported.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools.fb70 import evidence as EV
from tools.fb70 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]


def documented_links() -> list:
    p = ROOT / "state" / "titan" / "network.json"
    return (json.loads(p.read_text()).get("documented") or []) if p.exists() else []


def supply_chain(anoms: list, panel: dict, links: list = None) -> list:
    links = documented_links() if links is None else links
    by_sym = {}
    for a in anoms:
        if a.get("symbol") and a["detector"] in ("A04", "A01"):
            by_sym.setdefault(a["symbol"], []).append(a)
    sym_to_cik = {x.get("symbol"): c for c, x in panel["companies"].items() if x.get("symbol")}
    out = []
    for d in links:
        if d.get("type") == "SUPPLIES_TO":
            sup, cus = d["from"], d["to"]
        elif d.get("type") == "CUSTOMER_OF":
            cus, sup = d["from"], d["to"]
        else:
            continue
        for a in by_sym.get(cus, []):
            sc = sym_to_cik.get(sup)
            ev = [EV.item("VERIFIED FINANCIAL FACT" if d.get("primary") else "PUBLISHED FORECAST",
                          f"{sup} supplies {cus}: {d.get('evidence')}", source=d.get("source"), available_at=d.get("source_date"),
                          limits=d.get("limits"))] + [x for x in a["evidence"] if x["class"] == "VERIFIED FINANCIAL FACT"]
            if sc is None:
                ev.append(EV.item("MISSING EVIDENCE", f"{sup} is not an SEC 10-K filer in FB40's universe: its own figures are not in hand"))
            out.append({"detector": "A14", "detector_name": PR.DETECTORS["A14"]["name"], "cik": sc, "symbol": sup if sc else None,
                        "name": sup if not sc else (panel["companies"][sc].get("name")), "industry_sic2": (panel["companies"].get(sc) or {}).get("industry"),
                        "subject_type": "company", "month": panel["month"], "cutoff": panel["cutoff"],
                        "observation": f"customer {cus} shows {a['detector_name']} ({a['observation']}); documented link: {sup} supplies {cus}",
                        "magnitude": a["magnitude"], "metrics": {"customer": cus, "customer_detector": a["detector"]},
                        "evidence": ev, "alternatives": [{"kind": "link strength unknown", "evidence": d.get("limits") or "share of the supplier's revenue not disclosed",
                                                          "test": "the supplier's customer-concentration disclosure (10-K)"}],
                        "identity": None, "link": d})
    return out


def earnings_reactions(daily: dict) -> dict:
    """{'events': [...], 'coverage': [...]} from REALITY's releases and daily returns {sym: {date: ret}}."""
    events, cover = [], []
    spy = daily.get("SPY") or {}
    for p in sorted((ROOT / "state" / "reality").glob("earnings_*.json")):
        doc = json.loads(p.read_text())
        sym = doc.get("symbol")
        rel = sorted(doc.get("releases") or [], key=lambda r: r["at"])
        cover.append({"symbol": sym, "releases": len(rel), "source": "SEC 8-K item 2.02 exhibits (PROJECT REALITY)"})
        r_ = daily.get(sym) or {}
        days = sorted(r_)
        for prev, cur in zip(rel, rel[1:]):
            g = prev.get("guidance") or {}
            if not g.get("mid") or cur.get("revenue") is None:
                continue
            d0 = cur["at"][:10]          # released after the close (21:xx UTC): the reaction is the next session
            nxt = next((d for d in days if d > d0), None)
            ev = {"symbol": sym, "release_at": cur["at"], "accession": cur.get("accession"), "revenue": cur["revenue"],
                  "guidance_from": prev.get("accession"), "guidance_published_at": prev["at"], "guidance_mid": g["mid"],
                  "guidance_low": g.get("low"), "guidance_high": g.get("high"),
                  "beat_vs_mid": round(cur["revenue"] / g["mid"] - 1, 4), "reaction_session": nxt}
            if nxt and nxt in spy:
                ev["next_session_return"] = round(r_[nxt], 4)
                ev["spy_return"] = round(spy[nxt], 4)
                ev["relative"] = round(r_[nxt] - spy[nxt], 4)
                gap = PR.DETECTORS["A15"]["gap_min"]
                ev["anomaly"] = bool((cur["revenue"] >= g["mid"] and ev["relative"] <= -gap) or
                                     (g.get("low") and cur["revenue"] < g["low"] and ev["relative"] >= gap))
            else:
                ev["anomaly"] = None
                ev["why"] = "no daily bar for the next session"
            events.append(ev)
    return {"events": events, "coverage": cover,
            "limit": "3 companies (PROJECT REALITY's releases); guidance is the company's own published range, not consensus"}
