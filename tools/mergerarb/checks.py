"""The merger-arbitrage tool's safety checks (python -m tools.mergerarb verify; also run by the tests).

  1. no order, broker-write, strategy-switch, kill-switch or off-switch code in tools/mergerarb
  2. the per-deal limits sit inside the locked limits (bot.risk_lock), which verify() still finds intact
  3. nothing committed under data/mergerarb is a price series (exchange data stays in the Actions cache)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "mergerarb"
DATA = ROOT / "data" / "mergerarb"
FORBIDDEN = [r"/v2/orders", r"submit_order", r"place_order", r"cancel_order", r"\"POST\"", r"'POST'", r"\"DELETE\"",
             r"halt\.json", r"off_switch", r"strategy_config\s+set", r"live_trading_confirmed\s*[:=]\s*true",
             r"kill\.json"]
PRICE_KEYS = {"close", "open", "high", "low", "c", "o", "h", "l", "vwap", "adjclose"}


def problems() -> List[str]:
    out = []
    for f in sorted(TOOL.glob("*.py")):
        if f.name == "checks.py":
            continue
        t = f.read_text()
        for rx in FORBIDDEN:
            if re.search(rx, t):
                out.append(f"{f.relative_to(ROOT)}: forbidden pattern {rx}")
    from bot import risk_lock as RL
    from . import rules as R
    out += [f"risk_lock: {p}" for p in RL.verify()]
    if R.CAP_PER_DEAL > float(RL.LIMITS["MAX_SINGLE_ASSET"] or 0):
        out.append("per-deal cap above the per-asset limit")
    if R.DOWNSIDE_MARGIN < 1 or R.DOWNSIDE_FLOOR <= 0:
        out.append("the break-loss estimate behind the position size is looser than its definition")
    if (DATA / "cache").exists():
        import subprocess
        r = subprocess.run(["git", "ls-files", "data/mergerarb/cache"], cwd=ROOT, capture_output=True, text=True)
        if r.stdout.strip():
            out.append("data/mergerarb/cache is committed (raw downloads must stay in the Actions cache)")
    for name in ("deal_metrics.jsonl", "deal_metrics_smoke.jsonl"):
        p = DATA / name
        if p.exists():
            for line in p.read_text().splitlines()[:5000]:
                keys = set(json.loads(line))
                if keys & PRICE_KEYS:
                    out.append(f"{name}: price fields {sorted(keys & PRICE_KEYS)}")
                    break
    for name in ("tracks.json", "tracks_smoke.json"):
        p = DATA / name
        if p.exists():
            t = json.loads(p.read_text())
            for v in list(t.get("variants", {}).values()) + list(t.get("hedged", {}).values()):
                if set(v) & PRICE_KEYS:
                    out.append(f"{name}: price fields in a variant")
                    break
    return out
