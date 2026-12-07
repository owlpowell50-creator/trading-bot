"""registry.py - FB69.2's hash-chained registry (state/fb692/registry.jsonl): the protocol and the code hashes before
any result, amendments with reasons, and every result and review request."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from tools.fb46.common import chain_append, chain_read, chain_verify
from tools.fb692 import VERSION
from tools.fb692 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "state" / "fb692" / "registry.jsonl"
RESULT_CODE = ["__init__.py", "protocol.py", "names.py", "chains.py", "merge.py", "coverage.py", "independent.py", "run.py"]
FROZEN = {"tools/factor_data.py": None}


def code_hashes() -> dict:
    d = ROOT / "tools" / "fb692"
    return {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in RESULT_CODE if (d / f).exists()}


def protocol_hash() -> str:
    return hashlib.sha256(json.dumps(PR.as_dict(), sort_keys=True).encode()).hexdigest()


def frozen_hashes() -> dict:
    out = {}
    for p in ["tools/factor_data.py"] + sorted(str(x.relative_to(ROOT)) for x in (ROOT / "tools" / "fb691").glob("*.py")):
        out[p] = hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
    return out


def entries(path: Path = REGISTRY) -> list:
    return chain_read(path)


def register_protocol(note: str = "", path: Path = REGISTRY) -> dict:
    if any(e["body"].get("kind") == "protocol" for e in entries(path)):
        raise SystemExit("already registered: a change is an amendment")
    return chain_append(path, {"kind": "protocol", "id": PR.PROTOCOL_ID, "version": VERSION, "protocol": PR.as_dict(),
                               "protocol_sha256": protocol_hash(), "code": code_hashes(), "imported_unchanged": frozen_hashes(),
                               "note": note})


def amend(what: str, why: str, results_seen: bool, path: Path = REGISTRY) -> dict:
    return chain_append(path, {"kind": "amendment", "what": what, "why": why, "results_seen": results_seen,
                               "protocol_sha256": protocol_hash(), "code": code_hashes()})


def record(kind: str, body: dict, path: Path = REGISTRY) -> dict:
    return chain_append(path, dict(body, kind=kind))


def check(path: Path = REGISTRY) -> dict:
    ok, why = chain_verify(path)
    E = entries(path)
    prot = [e for e in E if e["body"].get("kind") == "protocol"]
    reg = [e["body"] for e in E if e["body"].get("kind") in ("protocol", "amendment")]
    first_res = next((e["seq"] for e in E if e["body"].get("kind") == "result"), None)
    imp = prot[0]["body"].get("imported_unchanged") if prot else None
    return {"chain_ok": ok, "chain": why, "entries": len(E), "registered": bool(prot),
            "protocol_before_results": bool(prot) and (first_res is None or prot[0]["seq"] < first_res),
            "code_matches_last_registration": bool(reg) and reg[-1].get("code") == code_hashes(),
            "protocol_matches": bool(reg) and reg[-1].get("protocol_sha256") == protocol_hash(),
            "imported_code_unchanged": bool(imp) and all(frozen_hashes().get(k) == v for k, v in imp.items())}
