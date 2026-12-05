"""Independent audit: checks one system's outputs with data or rules it did not use itself.

Findings are appended to a hash-chained log (state/fb46/audit_log.jsonl) and never deleted; a later run that no
longer sees a problem records it as resolved instead of erasing it.
"""
from __future__ import annotations

import json
import re
from typing import Dict, List

from .common import OUT, STATE, chain_append, chain_read, now
from . import dataq as Q

STOP = {"inc", "corp", "corporation", "co", "company", "ltd", "plc", "group", "holdings", "the", "of", "and", "new", "class",
        "sa", "nv", "ag", "llc", "lp", "trust", "fund", "etf", "de", "del"}


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1}


def identity_audit(events: Dict[str, dict]) -> List[dict]:
    """A company entity whose name and ticker both fail to appear in the headline, summary or article tags is suspect."""
    out = []
    for e in events.values():
        text = " ".join([e.get("headline", ""), e.get("summary", "") or ""]).lower()
        tags = {str(s).upper() for a in e.get("articles", []) for s in (a.get("symbols") or [])}
        for ent in e.get("entities") or []:
            if not isinstance(ent, dict) or ent.get("kind") != "company":
                continue
            name_hit = bool(_tokens(ent.get("name", "")) & _tokens(text))
            tick = str(ent.get("ticker", "")).upper()
            tick_hit = bool(re.search(rf"\b{re.escape(tick.lower())}\b", text)) or tick in tags
            if not name_hit and not tick_hit:
                out.append({"event": e.get("id"), "headline": e.get("headline", "")[:120], "entity": f"{ent.get('name')} ({tick}, CIK {ent.get('cik')})",
                            "materiality": e.get("materiality"), "why": "neither the company name nor its ticker appears in the headline, summary or the provider's tags"})
            elif not name_hit and tick_hit and re.search(r"\b(tsxv|tsx|cse|asx|lse|aim)\b|early warning report", text):
                out.append({"event": e.get("id"), "headline": e.get("headline", "")[:120], "entity": f"{ent.get('name')} ({tick})",
                            "materiality": e.get("materiality"), "why": "ticker matches but the text points to a non-US listing"})
    return out


def findings(data_report: dict, cross: dict, jobs: dict) -> List[dict]:
    f = []
    for d in data_report.get("proxy_divergence", []):
        f.append({"key": f"pdiv-{d['fund']}-{d['date']}", "area": "market data", "severity": "high",
                  "finding": f"{d['fund']} {d['date']}: {d['fund_return']:+.1%} vs {d['proxy_return']:+.1%} for {d['proxy']}: {d['likely']}",
                  "owner": "claude-1 (bot/data.py, Yahoo)", "status": "mitigated in FB42 (proxy return used that day)"})
    for r in (cross or {}).get("results", []):
        if r["status"] == "FAIL":
            f.append({"key": f"cross-{r['symbol']}", "area": "market data", "severity": "medium",
                      "finding": f"{r['symbol']}: Yahoo and Alpaca daily returns differ by {r['max_abs_return_gap']:.2%} ({', '.join(r['days_over_tolerance'])})",
                      "owner": "claude-1", "status": "open"})
    for s in data_report.get("stale_symbols", []):
        f.append({"key": f"stale-{s}", "area": "market data", "severity": "low", "finding": f"{s} has no bar since {next(x['last'] for x in data_report['series'] if x['symbol'] == s)}",
                  "owner": "claude-1 (tools/benchmarks.py)", "status": "open"})
    for j in jobs.get("jobs", []):
        if j["status"] == "FAILED":
            f.append({"key": f"job-{j['file']}", "area": "operations", "severity": "high",
                      "finding": f"{j['name']} failed its last scheduled run ({j['last_run']}); {len(j['failures'])} failures in its last 10 runs",
                      "owner": j["owner"], "status": "open"})
    try:
        ev = json.loads((STATE / "news" / "events.json").read_text()).get("events", {})
        for x in identity_audit(ev):
            f.append({"key": f"id-{x['event']}", "area": "security identity", "severity": "high" if x["materiality"] == "HIGH" else "medium",
                      "finding": f"{x['headline']} → tagged {x['entity']}: {x['why']}", "owner": "claude-1 (bot/news)", "status": "open"})
        cal = json.loads((STATE / "news" / "calendar.json").read_text())
        if not [x for x in cal.get("fomc", []) if x.get("at", "") >= now()[:10]]:
            f.append({"key": "calendar-fomc", "area": "economic calendar", "severity": "medium",
                      "finding": "the FOMC calendar has no meeting after today", "owner": "claude-1 (bot/news)", "status": "open"})
    except Exception:  # noqa: BLE001
        pass
    return f


def record(fs: List[dict]) -> dict:
    """Append new findings; mark old ones no longer seen as resolved. Nothing is deleted."""
    log = OUT / "audit_log.jsonl"
    seen = {}
    for e in chain_read(log):
        b = e["body"]
        seen[b["key"]] = b
    new, resolved = 0, 0
    keys = {x["key"] for x in fs}
    for x in fs:
        if x["key"] not in seen or seen[x["key"]].get("status") == "resolved":
            chain_append(log, {**x, "event": "found", "at": now()})
            new += 1
    for k, b in seen.items():
        if k not in keys and b.get("status") != "resolved":
            chain_append(log, {**b, "event": "no longer seen", "status": "resolved", "at": now()})
            resolved += 1
    return {"new": new, "resolved": resolved, "open": len(fs)}
