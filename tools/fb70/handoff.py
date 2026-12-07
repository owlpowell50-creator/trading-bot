"""handoff.py - contract FD-70 (Phase 10): what BOT 1 hands to BOT 2 and BOT 3, versioned and machine-readable.

BOT 1 owns raw source integrity, market data validity, corporate actions, economic events, cross-market measurements,
anomaly discovery and the evidence packages. BOT 2 owns reasoning, synthesis and debate; BOT 3 owns formal strategies,
backtests, validation and risk. Nothing here edits another bot's files: BOT 2 and BOT 3 read state/fb70 and answer
through the coordination channel (Company/_coordination) or Git."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from tools.fb70 import VERSION
from tools.fb70 import registry as R

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb70"
REQUIRED = ["idea_id", "discovery_timestamp", "company_or_market", "observation", "available_source_evidence",
            "hypothesized_explanation", "economic_mechanism", "why_the_market_might_misprice_it",
            "reasons_the_hypothesis_could_be_wrong", "historical_data_required", "expected_time_horizon",
            "potential_strategy_family", "source_freshness", "point_in_time_eligibility", "priority", "owner", "status"]
FAMILY_REQUIRED = ["idea_id", "detector", "definition", "proposed_test", "constraints", "status", "owner"]


def validate(idea: dict) -> list:
    req = FAMILY_REQUIRED if idea.get("subject_type") == "family" else REQUIRED
    out = [f"missing {k}" for k in req if idea.get(k) in (None, "", [])]
    if idea.get("status") not in R.STATUSES:
        out.append(f"status {idea.get('status')!r} is not one of {R.STATUSES}")
    if idea.get("subject_type") != "family":
        pit = idea.get("point_in_time_eligibility") or {}
        if not pit.get("ok"):
            out.append("not point-in-time eligible")
        if "buy" in str(idea.get("recommendation", "")).lower() or "sell" in str(idea.get("recommendation", "")).lower():
            out.append("carries a trade recommendation")
    return out


def build() -> dict:
    ideas = R.ideas()
    bad = {k: validate(v) for k, v in ideas.items()}
    bad = {k: v for k, v in bad.items() if v}
    to2 = sorted(k for k, v in ideas.items() if v.get("status") == "TO BOT 2")
    to3 = sorted(k for k, v in ideas.items() if v.get("status") == "READY FOR BOT 3")
    gather = sorted(k for k, v in ideas.items() if v.get("status") == "GATHER EVIDENCE")
    doc = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "contract": {"id": "FD-70", "version": VERSION, "producer": "BOT 1 (claude-1), tools/fb70",
                        "consumers": {"BOT 2 (claude-2)": "ideas with status TO BOT 2: reasoning, alternatives, debate; answer with a "
                                                          "verdict per idea (keep / reject / needs data) through coordination",
                                      "BOT 3 (claude-3)": "ideas with status READY FOR BOT 3 (detector families): formal test design and "
                                                          "backtest under its own registration; BOT 1 supplies point-in-time occurrences"},
                        "registry": "state/fb70/registry.jsonl (hash-chained; an idea's later version or status is a new entry)",
                        "files": {"state/fb70/candidates.json": "this run's registered candidates with every field and evidence item",
                                  "state/fb70/families.json": "detector families with point-in-time occurrence counts",
                                  "state/fb70/causal.json": "causal relationship records (C1-C7) with test evidence and status",
                                  "state/fb70/crossmarket.json": "cross-market test results (X1-X8), regimes, Holm-adjusted",
                                  "state/fb70/scan.json": "the scan: anomalies, counts per month, truncation test, coverage gaps",
                                  "state/fb70/demos.json": "five demonstrations with independent re-checks"},
                        "required_fields": REQUIRED, "family_required_fields": FAMILY_REQUIRED, "statuses": R.STATUSES,
                        "evidence_classes": __import__("tools.fb70.evidence", fromlist=["x"]).CLASSES,
                        "rules": ["no idea carries a buy or sell recommendation",
                                  "every VERIFIED item has a source and an availability time before the idea's cutoff",
                                  "a REJECTED idea returns only with a newer annual report",
                                  "BOT 3 must not test on FB64 cohort C dates; FB70 never reads cohort C or cohort B outcomes",
                                  "values come from FB69.1 v2.1 (shell-free, first filed); FD-691 applies"],
                        "depends_on": "FD-691 (state/fb691/handoff.json)"},
           "to_bot2": to2, "ready_for_bot3": to3, "gather_evidence": gather, "contract_violations": bad,
           "ideas": len(ideas)}
    (STATE / "handoff.json").write_text(json.dumps(doc, indent=1) + "\n")
    return doc
