"""The version registry: every strategy version with its frozen spec, and every event that happened to it.

One append-only, hash-chained file, state/gate/versions.jsonl (the same chain class as the learning journal,
bot/learn/core.Log). Nothing in it is ever rewritten; a correction is an amendment record.

  kind            id                          what
  version         name@vN                     the frozen spec: rules, parameters, universe, data period, evidence
                                              results, how to rebuild its daily track; spec_hash over all of it
  gate            GV-<hash>                   one gate evaluation: candidate vs the version live on paper, same days
  shadow_start    SH-name@vN                  the candidate starts running beside the live version, signals only
  shadow_day      SD-name@vN-YYYY-MM-DD       one shadow day: both versions' signals and returns after costs
  shadow_result   SR-name@vN                  the shadow verdict after the set period
  proposal        PR-name@vN                  filed on the owner's approval list (bot/approval_list.py)
  decision        DEC-0001 ...                promoted, rejected or rolled back, with the reason and the approval

Keys are "name@vN", the same as state/strategy_config.json ("core@v1", "orb-pair@v1"). A loop strategy keeps the
loop's own version number (tools/loop: v1 = the source's rule, v2+ = one critic patch each).

Read-only lookups for other modules: current(), spec(), versions(), stage(), history(). Nothing here trades.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from bot.learn.core import Log

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "state" / "gate" / "versions.jsonl"
CONFIG = ROOT / "state" / "strategy_config.json"
SOURCE = "tools/gate"
KEY = re.compile(r"^([a-z0-9][a-z0-9_.\-]*)@v(\d+)$")
BOTS = ("long-term", "day-trader")
# What a frozen spec must hold (Oliver, 14 Dec 2026: rules, parameters, universe, data period, evidence results).
SPEC_FIELDS = ("strategy", "bot", "rules", "params", "universe", "data_period", "evidence", "track")
STAGES = ("live", "registered", "gate_failed", "gate_passed", "shadow", "shadow_failed", "ready_for_approval",
          "proposed", "promoted", "approved_waiting_engineering", "rejected", "retired", "rolled_back")


def log(path: Optional[Path] = None) -> Log:
    return Log(Path(path) if path else LOG)


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def spec_hash(spec: dict) -> str:
    body = {k: v for k, v in spec.items() if k not in ("version", "registered_by", "spec_hash", "key", "recorded_at")}
    return hashlib.sha256(canon(body).encode()).hexdigest()


def split(key: str):
    m = KEY.match(key or "")
    if not m:
        raise ValueError(f"{key!r} is not a version key (name@vN)")
    return m.group(1), int(m.group(2))


def cash_key(bot: str) -> str:
    """The bot's cash / no-trade paper policy, used as the incumbent when no strategy version is live."""
    return f"cash-policy-{bot}@v0"


# ------------------------------------------------------------------------------------------------------ writing
def register(spec: dict, version: Optional[int] = None, path: Optional[Path] = None, by: str = SOURCE) -> dict:
    """Freeze a spec as the next version of its strategy (or the given number, used to keep the loop's numbering).
    An identical spec already registered is returned as it is (no second version, no second trial)."""
    missing = [f for f in SPEC_FIELDS if f not in spec]
    if missing:
        raise ValueError(f"a frozen spec needs {list(SPEC_FIELDS)}; missing {missing}")
    if spec["bot"] not in BOTS:
        raise ValueError(f"bot must be one of {BOTS}")
    name = spec["strategy"]
    if not KEY.match(f"{name}@v1"):
        raise ValueError(f"strategy name {name!r}: lower case letters, digits, '-', '_' or '.'")
    if not (isinstance(spec["data_period"], (list, tuple)) and len(spec["data_period"]) == 2):
        raise ValueError("data_period must be [first day, last day]")
    if not isinstance(spec["track"], dict) or "provider" not in spec["track"]:
        raise ValueError("track must name a provider (tools/gate/tracks.py)")
    L = log(path)
    h = spec_hash(spec)
    same = [v for v in versions(name, path=path) if v["spec_hash"] == h]
    if same:
        return L.get(same[0]["key"])
    have = [v["version"] for v in versions(name, path=path)]
    n = version if version is not None else (max(have) + 1 if have else 1)
    if n in have:
        raise ValueError(f"{name}@v{n} is already registered with a different spec; versions are immutable")
    body = copy.deepcopy(dict(spec, version=n, spec_hash=h, registered_by=by))
    rec, _ = L.append("version", f"{name}@v{n}", body, SOURCE)
    return rec


def event(kind: str, rid: str, data: dict, ref: Optional[str] = None, path: Optional[Path] = None) -> dict:
    rec, _ = log(path).append(kind, rid, data, SOURCE, ref=ref)
    return rec


def next_decision_id(path: Optional[Path] = None) -> str:
    n = sum(1 for r in log(path).load() if r["kind"] == "decision") + 1
    return f"DEC-{n:04d}"


# ------------------------------------------------------------------------------------------------------ reading
def records(kind: Optional[str] = None, ref: Optional[str] = None, path: Optional[Path] = None) -> List[dict]:
    return [r for r in log(path).load() if (kind is None or r["kind"] == kind) and (ref is None or r.get("ref") == ref)]


def versions(strategy: Optional[str] = None, path: Optional[Path] = None) -> List[dict]:
    out = [dict(r["data"], key=r["id"], recorded_at=r["recorded_at"]) for r in records("version", path=path)]
    if strategy:
        out = [v for v in out if v["strategy"] == strategy]
    return sorted(out, key=lambda v: (v["strategy"], v["version"]))


def spec(key: str, path: Optional[Path] = None) -> Optional[dict]:
    r = log(path).get(key)
    return dict(r["data"], key=key) if r and r["kind"] == "version" else None


def strategies(path: Optional[Path] = None) -> List[str]:
    return sorted({v["strategy"] for v in versions(path=path)})


def live_keys(bot: str, cfg_path: Optional[Path] = None) -> List[str]:
    """What the bot runs on paper now, from state/strategy_config.json (the one switch both bots read)."""
    try:
        cfg = json.loads(Path(cfg_path or CONFIG).read_text())
        c = cfg["bots"][bot]
    except Exception:  # noqa: BLE001 - an unreadable switch means the bots fail safe to cash / no-trade
        return []
    return list(c.get("active") or []) if c.get("mode") == "paper" else []


def current(strategy: str, cfg_path: Optional[Path] = None) -> Optional[str]:
    """The version of this strategy that is live on paper now, or None."""
    for b in BOTS:
        for k in live_keys(b, cfg_path):
            if KEY.match(k) and split(k)[0] == strategy:
                return k
    return None


def incumbent(bot: str, strategy: str, cfg_path: Optional[Path] = None) -> str:
    """What a candidate for `bot` must beat: the same strategy's live version if it has one, else the bot's one live
    strategy, else (nothing live, or several live together) the bot's cash / no-trade policy."""
    c = current(strategy, cfg_path)
    if c:
        return c
    live = [k for k in live_keys(bot, cfg_path) if KEY.match(k)]
    if len(live) == 1:
        return live[0]
    return cash_key(bot)


def is_live(key: str, cfg_path: Optional[Path] = None) -> bool:
    """Live on paper now: named active in the switch, or the cash policy of a bot that has nothing active."""
    for b in BOTS:
        live = live_keys(b, cfg_path)
        if key in live or (key == cash_key(b) and not live):
            return True
    return False


def stage(key: str, path: Optional[Path] = None, cfg_path: Optional[Path] = None) -> str:
    """The version's stage, folded from its events in order (the newest event wins)."""
    st = "registered" if spec(key, path) else None
    if st is None:
        return "unknown"
    for r in log(path).load():
        d = r["data"]
        if r["kind"] == "gate" and d.get("candidate") == key:
            st = "gate_passed" if d["passed"] else "gate_failed"
        elif r["kind"] == "shadow_start" and d.get("candidate") == key:
            st = "shadow"
        elif r["kind"] == "shadow_result" and d.get("candidate") == key:
            st = "ready_for_approval" if d["passed"] else "shadow_failed"
        elif r["kind"] == "proposal" and d.get("candidate") == key and d.get("status") == "pending":
            st = "proposed"
        elif r["kind"] == "decision":
            if d.get("key") == key:
                st = d["outcome"]
            elif d.get("replaced") == key and d.get("outcome") in ("promoted", "rolled_back"):
                st = "retired"
    if st in ("registered", "retired", "rolled_back") and is_live(key, cfg_path):
        st = "live"
    return st


def history(strategy: str, path: Optional[Path] = None, cfg_path: Optional[Path] = None) -> List[dict]:
    """Every version of a strategy, oldest first, with its stage and every event about it (why it was promoted or
    rejected included)."""
    out = []
    for v in versions(strategy, path=path):
        k = v["key"]
        ev = [dict(r["data"], id=r["id"], kind=r["kind"], at=r["recorded_at"]) for r in log(path).load()
              if r["kind"] not in ("version", "shadow_day")
              and k in (r["data"].get("candidate"), r["data"].get("key"), r["data"].get("replaced"), r["data"].get("incumbent"))]
        days = sum(1 for r in records("shadow_day", path=path) if r["data"].get("candidate") == k)
        out.append({"key": k, "version": v["version"], "spec": v, "stage": stage(k, path, cfg_path), "events": ev,
                    "shadow_days": days})
    return out


def verify(path: Optional[Path] = None) -> dict:
    L = log(path)
    ok, probs = L.verify()
    for r in L.load():
        if r["kind"] == "version":
            if spec_hash(r["data"]) != r["data"].get("spec_hash"):
                ok = False
                probs.append(f"{r['id']}: frozen spec does not match its spec_hash")
            miss = [f for f in SPEC_FIELDS if f not in r["data"]]
            if miss:
                ok = False
                probs.append(f"{r['id']}: spec lacks {miss}")
        if r["kind"] == "decision" and r["data"].get("outcome") == "promoted" and not r["data"].get("approval"):
            ok = False
            probs.append(f"{r['id']}: a promotion without the owner's approval reference")
    return {"ok": ok, "records": len(L.load()), "problems": probs}
