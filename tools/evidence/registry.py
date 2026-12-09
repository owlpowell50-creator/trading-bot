"""Pre-registration. A protocol is written to a hash-chained JSONL registry before its test runs; a result is
accepted only for a registered protocol whose data files still have the registered sha256.

The chain itself is tools/fb46/common.py's (chain_append, chain_read, chain_verify: every entry carries the previous
entry's hash; entries are never rewritten). This module adds what goes inside an entry and what is refused:

  protocol  {"kind": "protocol", "protocol_id", "content_hash", "spec", "data": [{"path", "sha256", "bytes"}],
             "code_commit", "code_dirty"}
  result    {"kind": "result", "protocol_id", "content_hash", "verdict", "evaluation", "data", "code_commit", "code_dirty"}

A protocol's id is the first 16 hex digits of the sha256 of its content (the spec and the data hashes; not the time,
not the commit), so the same protocol cannot be registered twice and a rewritten one no longer matches its id.

What a hash chain cannot see: a file rewritten from the first line with every hash recomputed and every id changed
to match. The outside witness for that is git: commit the registry after every registration, before the test runs.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import List, Optional

from tools.fb46 import common as _chain

from . import bar

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "state" / "evidence" / "registry.jsonl"
VERDICTS = ("pass", "rejected", "insufficient evidence")
REQUIRED = ("hypothesis", "bot", "benchmark", "metric", "criteria", "data", "cost_assumption", "trial_family", "known_biases")
_KEYS = ("seq", "recorded_at", "body", "prev", "hash")


class InvalidProtocol(ValueError):
    """The protocol is incomplete, its criteria are looser than the bar, or a data file is missing or not as stated."""


class DuplicateProtocol(ValueError):
    """A protocol with the same content is already registered."""


class UnregisteredProtocol(LookupError):
    """No protocol with this id is on the registry: register it before the test runs."""


class DataChanged(RuntimeError):
    """A data file no longer has the sha256 that was registered: the result is for different data."""


class ResultAlreadyRecorded(RuntimeError):
    """This protocol already has its result. A rerun is a new protocol (say what it amends in the spec)."""


class BrokenRegistry(RuntimeError):
    """The registry does not verify: nothing is added to it until that is explained."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def content_hash(spec: dict, data: List[dict]) -> str:
    return hashlib.sha256(_canon({"spec": spec, "data": [{"path": d["path"], "sha256": d["sha256"]} for d in data]}).encode()).hexdigest()


def code_commit(root: Optional[Path] = None) -> dict:
    """{"commit": HEAD or "unknown", "dirty": tracked files differ from it (None when unknown)}."""
    root = Path(root or ROOT)

    def git(*args):
        try:
            out = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.stdout.strip() if out.returncode == 0 else None
    top = git("rev-parse", "--show-toplevel")
    if top is None or Path(top).resolve() != root.resolve():
        return {"commit": "unknown", "dirty": None}
    head = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=no")
    return {"commit": head or "unknown", "dirty": None if status is None else bool(status)}


_git_state = code_commit            # register() and record_result() have a parameter of the same name


def _rows(path: Path) -> List[dict]:
    """The registry's entries; BrokenRegistry if it does not verify."""
    v = verify(path)
    if not v["ok"]:
        raise BrokenRegistry(f"{path}: record {v['first_broken']['record']}: {v['first_broken']['reason']}")
    return _chain.chain_read(Path(path))


def protocols(registry_path: Path = REGISTRY) -> List[dict]:
    return [r["body"] for r in _rows(registry_path) if r["body"].get("kind") == "protocol"]


def results(registry_path: Path = REGISTRY) -> List[dict]:
    return [r["body"] for r in _rows(registry_path) if r["body"].get("kind") == "result"]


def get_protocol(protocol_id: str, registry_path: Path = REGISTRY) -> dict:
    for p in protocols(registry_path):
        if p["protocol_id"] == protocol_id:
            return p
    raise UnregisteredProtocol(f"no registered protocol {protocol_id!r} in {registry_path}")


def family_trials(registry_path: Path, family: str) -> int:
    """Trials declared by every protocol registered so far in this trial family (the family's deflation count)."""
    return sum(int(p["spec"]["trial_family"]["trials"]) for p in protocols(registry_path)
               if p["spec"]["trial_family"]["name"] == family)


def registered_trials(registry_path: Path = REGISTRY) -> int:
    """Trials declared by every protocol on this registry, all families."""
    return sum(int(p["spec"]["trial_family"]["trials"]) for p in protocols(registry_path))


def _check_spec(spec: dict) -> List[str]:
    if not isinstance(spec, dict):
        return ["the protocol must be a dict"]
    problems = [f"{k} is missing" for k in REQUIRED if k not in spec]
    for k in ("hypothesis", "benchmark", "metric", "cost_assumption"):
        if k in spec and not (isinstance(spec[k], str) and spec[k].strip()):
            problems.append(f"{k} must be a sentence, not {spec[k]!r}")
    if "bot" in spec and spec["bot"] not in bar.BOTS:
        problems.append(f"bot must be one of {bar.BOTS} (it selects the worst-fall limit), not {spec['bot']!r}")
    elif "bot" in spec and "criteria" in spec:
        problems += bar.check_criteria(spec["criteria"], spec["bot"])
    if "data" in spec and not (isinstance(spec["data"], list) and spec["data"]):
        problems.append("data must list at least one file")
    tf = spec.get("trial_family")
    if "trial_family" in spec and not (isinstance(tf, dict) and isinstance(tf.get("name"), str) and tf["name"].strip()
                                       and isinstance(tf.get("trials"), int) and not isinstance(tf.get("trials"), bool)
                                       and tf["trials"] >= 1):
        problems.append('trial_family must be {"name": ..., "trials": how many variants this protocol tries (1 or more)}')
    kb = spec.get("known_biases")
    if "known_biases" in spec and not (isinstance(kb, list) and kb and all(isinstance(x, str) and x.strip() for x in kb)):
        problems.append('known_biases must list at least one sentence (write "none identified" if that is the claim)')
    return problems


def _hash_data(entries: list, root: Path) -> List[dict]:
    out, problems = [], []
    for e in entries:
        rel, stated = (e.get("path"), e.get("sha256")) if isinstance(e, dict) else (e, None)
        if not isinstance(rel, str) or not rel:
            problems.append(f"data entry {e!r} has no path")
            continue
        p = Path(rel) if Path(rel).is_absolute() else root / rel
        if not p.is_file():
            problems.append(f"data file {rel} does not exist")
            continue
        got = sha256_file(p)
        if stated is not None and stated != got:
            problems.append(f"data file {rel} has sha256 {got}, not the stated {stated}")
            continue
        out.append({"path": rel, "sha256": got, "bytes": p.stat().st_size})
    if problems:
        raise InvalidProtocol("; ".join(problems))
    return out


def register(spec: dict, registry_path: Path = REGISTRY, root: Optional[Path] = None, code_commit: Optional[str] = None) -> dict:
    """Append a protocol to the registry and return its record (its id is record["protocol_id"]).
    spec: hypothesis, bot ("day-trader" | "long-term"), benchmark, metric, criteria (bar.default_criteria(bot), or
    stricter), data (paths under `root`, optionally {"path", "sha256"}), cost_assumption, trial_family {"name",
    "trials"}, known_biases (list); risk_review_facts (the declared inputs of the independent risk review) and any
    other field are kept as written. Refused: an incomplete protocol, criteria looser than the bar, a missing or
    mismatching data file (InvalidProtocol); the same content twice (DuplicateProtocol); a registry that does not
    verify (BrokenRegistry)."""
    root = Path(root or ROOT)
    registry_path = Path(registry_path)
    problems = _check_spec(spec)
    if problems:
        raise InvalidProtocol("; ".join(problems))
    try:
        spec = json.loads(_canon(spec))                                   # a plain, serialisable copy
    except (TypeError, ValueError) as e:
        raise InvalidProtocol(f"the protocol is not plain JSON: {e}")
    data = _hash_data(spec["data"], root)
    spec["data"] = [d["path"] for d in data]
    ch = content_hash(spec, data)
    for p in protocols(registry_path):
        if p["content_hash"] == ch:
            raise DuplicateProtocol(f"already registered as {p['protocol_id']}: a protocol is registered once")
    cc = {"commit": code_commit, "dirty": None} if code_commit is not None else _git_state(root)
    body = {"kind": "protocol", "protocol_id": ch[:16], "content_hash": ch, "spec": spec, "data": data,
            "code_commit": cc["commit"], "code_dirty": cc["dirty"]}
    _chain.chain_append(registry_path, body)
    return body


def check_data(protocol: dict, root: Optional[Path] = None) -> List[str]:
    """Data files of a registered protocol that no longer match: [] when every sha256 is as registered."""
    root = Path(root or ROOT)
    changed = []
    for d in protocol["data"]:
        p = Path(d["path"]) if Path(d["path"]).is_absolute() else root / d["path"]
        if not p.is_file():
            changed.append(f"{d['path']} is gone")
        elif sha256_file(p) != d["sha256"]:
            changed.append(f"{d['path']} changed since registration")
    return changed


def record_result(protocol_id: str, result: dict, registry_path: Path = REGISTRY, root: Optional[Path] = None,
                  code_commit: Optional[str] = None) -> dict:
    """Append the result of a registered protocol (result["verdict"] is one of VERDICTS; the whole dict is kept).
    Refused: an unknown protocol (UnregisteredProtocol), data files that changed (DataChanged), a second result
    (ResultAlreadyRecorded), a registry that does not verify (BrokenRegistry)."""
    root = Path(root or ROOT)
    registry_path = Path(registry_path)
    if not isinstance(result, dict) or result.get("verdict") not in VERDICTS:
        raise ValueError(f"a result is a dict whose verdict is one of {VERDICTS}")
    protocol = get_protocol(protocol_id, registry_path)
    if any(r["protocol_id"] == protocol_id for r in results(registry_path)):
        raise ResultAlreadyRecorded(f"{protocol_id} already has a result; a rerun is a new protocol")
    changed = check_data(protocol, root)
    if changed:
        raise DataChanged("; ".join(changed))
    try:
        evaluation = json.loads(_canon(result))
    except (TypeError, ValueError) as e:
        raise ValueError(f"the result is not plain JSON: {e}")
    cc = {"commit": code_commit, "dirty": None} if code_commit is not None else _git_state(root)
    body = {"kind": "result", "protocol_id": protocol_id, "content_hash": protocol["content_hash"], "verdict": result["verdict"],
            "evaluation": evaluation, "data": protocol["data"], "code_commit": cc["commit"], "code_dirty": cc["dirty"]}
    _chain.chain_append(registry_path, body)
    return body


def verify(registry_path: Path = REGISTRY) -> dict:
    """Recompute the chain: {"ok", "records", "first_broken": None | {"record": line number, "reason"}}.
    Order of checks: every line is JSON with the chain's fields; the chain itself (tools.fb46.common.chain_verify);
    every protocol's id still equals the hash of its content; every result points at an earlier protocol."""
    registry_path = Path(registry_path)
    if not registry_path.exists():
        return {"ok": True, "records": 0, "first_broken": None, "note": "no registry yet"}

    def broken(n, why, count):
        return {"ok": False, "records": count, "first_broken": {"record": n, "reason": why}}
    lines = [x for x in registry_path.read_text().splitlines() if x.strip()]
    rows = []
    for n, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except ValueError:
            return broken(n, "not JSON", len(lines))
        if not isinstance(row, dict) or any(k not in row for k in _KEYS) or not isinstance(row["body"], dict):
            return broken(n, "not a registry entry", len(lines))
        rows.append(row)
    ok, msg = _chain.chain_verify(registry_path)
    if not ok:
        m = re.match(r"entry (\d+): (.*)", msg)
        return broken(int(m.group(1)) if m else 1, m.group(2) if m else msg, len(rows))
    seen = {}
    for n, row in enumerate(rows, 1):
        b = row["body"]
        if b.get("kind") == "protocol":
            try:
                ch = content_hash(b["spec"], b["data"])
            except (KeyError, TypeError, ValueError):
                return broken(n, "protocol without spec or data", len(rows))
            if b.get("content_hash") != ch or b.get("protocol_id") != ch[:16]:
                return broken(n, "the protocol's content no longer matches its id", len(rows))
            seen[b["protocol_id"]] = ch
        elif b.get("kind") == "result":
            if seen.get(b.get("protocol_id")) != b.get("content_hash") or b.get("verdict") not in VERDICTS:
                return broken(n, "a result without an earlier registered protocol, or with an unknown verdict", len(rows))
        else:
            return broken(n, "unknown kind of entry", len(rows))
    return {"ok": True, "records": len(rows), "first_broken": None}
