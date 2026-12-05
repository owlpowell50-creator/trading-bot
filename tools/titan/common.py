"""Shared helpers for PROJECT TITAN: paths, the FB46 record envelope and hash-chained journals (reused, not copied)."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from tools.fb46.common import chain_append, chain_read, chain_verify, write_json  # noqa: F401  (re-exported)

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "titan"
NOTES = ROOT / "Company" / "Titan"
VERSION = "titan-1.0"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def jread(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return {} if default is None else default


def git(*args, root: Path = ROOT) -> str:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=60)
    return r.stdout.strip()


def last_commit_time(path: str) -> str | None:
    t = git("log", "-1", "--format=%cI", "--", path)
    return t or None


def age_days(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return round((datetime.now(timezone.utc) - t).total_seconds() / 86400, 2)
    except ValueError:
        return None


def r(x, d=4):
    return round(x, d) if isinstance(x, (int, float)) and x == x else None
