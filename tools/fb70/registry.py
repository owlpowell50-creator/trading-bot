"""registry.py - FB70's market memory: one hash-chained, append-only file (state/fb70/registry.jsonl).

  protocol        FB70-PROTOCOL-1 and the hash of the code that computes results, BEFORE the first real scan
  amendment       any later change of a rule, with its reason and whether results had been seen
  idea            a research candidate (version 1); a later version of the same idea is a new entry ('idea' with
                  version n+1), never an edit
  status          a status change of an idea (PROPOSED -> GATHER EVIDENCE / TO BOT 2 / READY FOR BOT 3 / REJECTED /
                  SUPERSEDED), with the evidence behind it
  result          the outcome of a test (cross-market relationship, independent verification, demonstration)
  observation     a later observation about an idea (what happened after; never a re-scoring of the past)

Memory rule (Phase 8): an idea has a fingerprint (detector, company, the fiscal year of its newest input). The same
fingerprint is never registered twice. A REJECTED idea's company and detector can come back only with materially
new evidence: a newer annual report than the one it was rejected on.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from tools.fb46.common import chain_append, chain_read, chain_verify
from tools.fb70 import VERSION
from tools.fb70 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "state" / "fb70" / "registry.jsonl"
RESULT_CODE = ["__init__.py", "protocol.py", "evidence.py", "panel.py", "artifacts.py", "detectors.py", "crossmarket.py",
               "prioritize.py", "generate.py", "causal.py", "scan.py", "events.py"]
STATUSES = ["PROPOSED", "GATHER EVIDENCE", "TO BOT 2", "READY FOR BOT 3", "REJECTED", "SUPERSEDED"]


def code_hashes() -> dict:
    d = ROOT / "tools" / "fb70"
    return {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in RESULT_CODE if (d / f).exists()}


def protocol_hash() -> str:
    return hashlib.sha256(json.dumps(PR.as_dict(), sort_keys=True, default=str).encode()).hexdigest()


def entries(path: Path = REGISTRY) -> list:
    return chain_read(path)


def _append(body: dict, path: Path = REGISTRY) -> dict:
    return chain_append(path, body)


def register_protocol(note: str = "", path: Path = REGISTRY) -> dict:
    if any(e["body"].get("kind") == "protocol" for e in entries(path)):
        raise SystemExit("FB70-PROTOCOL-1 is already registered: a change is an amendment")
    return _append({"kind": "protocol", "id": PR.PROTOCOL_ID, "version": VERSION, "protocol": PR.as_dict(),
                    "protocol_sha256": protocol_hash(), "code": code_hashes(), "note": note}, path)


def amend(what: str, why: str, results_seen: bool, path: Path = REGISTRY) -> dict:
    return _append({"kind": "amendment", "what": what, "why": why, "results_seen": results_seen,
                    "protocol_sha256": protocol_hash(), "code": code_hashes()}, path)


def record(kind: str, body: dict, path: Path = REGISTRY) -> dict:
    assert kind in ("result", "observation", "run"), kind
    return _append(dict(body, kind=kind), path)


def fingerprint(idea: dict) -> str:
    fy = idea.get("newest_input_fiscal_year") or ""
    key = [idea.get("detector"), str(idea.get("subject_id")), fy, idea.get("relationship_id")]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()[:16]


def ideas(path: Path = REGISTRY) -> dict:
    """{idea_id: latest version (with its status history)}"""
    out = {}
    for e in entries(path):
        b = e["body"]
        if b.get("kind") == "idea":
            prev = out.get(b["idea_id"])
            out[b["idea_id"]] = dict(b, history=(prev or {}).get("history", []) + [{"status": b.get("status"), "seq": e["seq"],
                                                                                       "at": e["recorded_at"]}])
        elif b.get("kind") == "status" and b.get("idea_id") in out:
            x = out[b["idea_id"]]
            x["status"] = b["status"]
            x["history"].append({"status": b["status"], "seq": e["seq"], "at": e["recorded_at"], "why": b.get("why")})
    return out


def admit(idea: dict, known: dict) -> tuple:
    """(True, None) if the idea may be registered; (False, reason) for a duplicate or a rediscovery of a rejected idea
    without materially new evidence."""
    fp = fingerprint(idea)
    for x in known.values():
        if x.get("fingerprint") == fp:
            return False, f"duplicate of {x['idea_id']} (same detector, subject and newest annual report)"
    for x in known.values():
        if x.get("status") == "REJECTED" and x.get("detector") == idea.get("detector") and \
                str(x.get("subject_id")) == str(idea.get("subject_id")) and \
                (idea.get("newest_input_fiscal_year") or "") <= (x.get("newest_input_fiscal_year") or ""):
            return False, f"rediscovery of rejected {x['idea_id']} without a newer annual report"
    return True, None


def register_idea(idea: dict, known: dict, path: Path = REGISTRY) -> tuple:
    ok, why = admit(idea, known)
    if not ok:
        return None, why
    idea = dict(idea, kind="idea", version=1, fingerprint=fingerprint(idea), status=idea.get("status") or "PROPOSED")
    e = _append(idea, path)
    known[idea["idea_id"]] = dict(idea, history=[{"status": idea["status"], "seq": e["seq"], "at": e["recorded_at"]}])
    return e, None


def set_status(idea_id: str, status: str, why: str, evidence: list = None, path: Path = REGISTRY) -> dict:
    assert status in STATUSES, status
    return _append({"kind": "status", "idea_id": idea_id, "status": status, "why": why, "evidence": evidence or []}, path)


def next_id(known: dict, prefix: str = "D70") -> str:
    n = 1 + max([int(k.split("-")[1]) for k in known if k.startswith(prefix + "-")] or [0])
    return f"{prefix}-{n:04d}"


def check(path: Path = REGISTRY) -> dict:
    ok, why = chain_verify(path)
    E = entries(path)
    prot = [e for e in E if e["body"].get("kind") == "protocol"]
    last_code = None
    for e in E:
        if e["body"].get("kind") in ("protocol", "amendment"):
            last_code = e["body"].get("code")
    first_run = next((e["seq"] for e in E if e["body"].get("kind") in ("run", "idea", "result")), None)
    return {"chain_ok": ok, "chain": why, "entries": len(E), "registered": bool(prot),
            "protocol_before_results": bool(prot) and (first_run is None or prot[0]["seq"] < first_run),
            "code_matches_last_registration": last_code == code_hashes() if last_code else False,
            "protocol_matches": bool(prot) and (protocol_hash() == ([e["body"].get("protocol_sha256") for e in E
                                                                      if e["body"].get("kind") in ("protocol", "amendment")] or [None])[-1])}
