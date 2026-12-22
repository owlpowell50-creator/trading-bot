"""Paper guard: proves every Alpaca key and endpoint the bots use is PAPER, or stops the firm.

Checks, in order (any failure = STOP):
  1. firm.LIVE_TRADING is False.
  2. '02 - Risk Limits.md' says mode alpaca-paper (or paper) and live_trading_confirmed is false.
  3. The code: the only live host ('https://api.alpaca.markets') in bot/ is the one guarded line in broker.py;
     bot/daytrade_live.py and bot/reality/brokers.py talk to paper-api only.
  4. Each key ID present in the environment starts with 'PK' (Alpaca paper key IDs start with PK; live ones with AK).
  5. Each key pair is accepted by https://paper-api.alpaca.markets/v2/account (a live key is refused there),
     and the account endpoint answers from the paper host. Skipped with --offline.

Keys are read from the environment only (GitHub secrets). They are never printed, logged or written: the report
names the variable and the first two characters at most.

On a STOP the guard writes state/firm/guard_stop.json, sends an ALERT and a VETO on the bus and exits 2, so the
firm workflow turns red and opens an Issue. It cannot and does not touch the bots' own off switch (owner only).
Independently of this guard, the bots cannot reach real money: broker.py uses the paper host unless the mode is
alpaca-live AND live_trading_confirmed is true, and a live key is rejected by the paper host.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from . import LIVE_TRADING, bus
from .paths import FIRM_STATE, ROOT

PAPER_HOST = "https://paper-api.alpaca.markets"
LIVE_HOST = "https://api.alpaca.markets"
KEY_PAIRS = {"long-term": ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"),
             "day-trader": ("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY")}
STOP_FILE = FIRM_STATE / "guard_stop.json"


def _risk_limits() -> dict:
    from bot import config
    return config.load()


def _http_ok(key: str, secret: str) -> Tuple[bool, str]:
    req = urllib.request.Request(PAPER_HOST + "/v2/account", headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            acct = json.loads(r.read().decode() or "{}")
            return True, f"paper host accepted the key (account status {acct.get('status', '?')})"
    except urllib.error.HTTPError as e:
        return False, f"paper host refused the key: HTTP {e.code} (a live key is refused here)"
    except Exception as e:  # noqa: BLE001
        return False, f"could not reach the paper host: {type(e).__name__}"


def check(env: Optional[dict] = None, offline: bool = False, http: Callable = _http_ok,
          cfg: Optional[dict] = None) -> dict:
    env = os.environ if env is None else env
    passed: List[str] = []
    failed: List[str] = []

    (failed if LIVE_TRADING else passed).append("firm.LIVE_TRADING is False" if not LIVE_TRADING else "firm.LIVE_TRADING is True")

    try:
        cfg = cfg if cfg is not None else _risk_limits()
        mode = str(cfg.get("mode", ""))
        if mode in ("paper", "alpaca-paper") and not cfg.get("live_trading_confirmed"):
            passed.append(f"Risk Limits: mode {mode}, live_trading_confirmed false")
        else:
            failed.append(f"Risk Limits: mode {mode!r}, live_trading_confirmed {cfg.get('live_trading_confirmed')!r}")
    except Exception as e:  # noqa: BLE001
        failed.append(f"Risk Limits could not be read: {e}")

    live_lines = []
    for p in (ROOT / "bot").rglob("*.py"):
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if LIVE_HOST in line and not line.strip().startswith("#"):
                live_lines.append((p.relative_to(ROOT).as_posix(), i, line.strip()))
    guarded = [x for x in live_lines if x[0] == "bot/broker.py" and "if live else" in x[2]]
    if live_lines and len(live_lines) == len(guarded):
        passed.append("code: the only live host is the guarded line in bot/broker.py")
    elif not live_lines:
        passed.append("code: no live host anywhere in bot/")
    else:
        failed.append("code: live host outside the guard: " + ", ".join(f"{f}:{n}" for f, n, _ in live_lines if (f, n, _) not in guarded))

    seen = 0
    for bot_name, (kv, sv) in KEY_PAIRS.items():
        key, sec = env.get(kv), env.get(sv)
        if not key:
            passed.append(f"{bot_name}: {kv} not in this environment (not checked here)")
            continue
        seen += 1
        if not re.match(r"^PK", key):
            failed.append(f"{bot_name}: {kv} starts with {key[:2]!r}, not 'PK' - NOT a paper key")
            continue
        passed.append(f"{bot_name}: {kv} starts with 'PK' (paper format)")
        if offline:
            continue
        if not sec:
            failed.append(f"{bot_name}: {sv} missing")
            continue
        ok, why = http(key, sec)
        (passed if ok else failed).append(f"{bot_name}: {why}")

    status = "STOP" if failed else ("PASS" if seen or offline else "PASS (no keys in this environment)")
    return {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": status,
            "passed": passed, "failed": failed, "keys_checked": seen}


def run(offline: bool = False) -> int:
    rep = check(offline=offline)
    FIRM_STATE.mkdir(parents=True, exist_ok=True)
    (FIRM_STATE / "guard_last.json").write_text(json.dumps(rep, indent=1))
    if rep["status"] == "STOP":
        STOP_FILE.write_text(json.dumps(rep, indent=1))
        bus.send("GUARD", "OWNER", "ALERT", "Paper guard STOP: a key or endpoint is not paper", rep)
        bus.send("GUARD", "CIO", "VETO", "Firm stopped by the paper guard", {"failed": rep["failed"]})
    for x in rep["passed"]:
        print("PASS", x)
    for x in rep["failed"]:
        print("FAIL", x)
    print("GUARD:", rep["status"])
    return 2 if rep["status"] == "STOP" else 0


def stopped() -> Optional[dict]:
    return json.loads(STOP_FILE.read_text()) if STOP_FILE.exists() else None


def stops_since(day: str, path: Path = bus.BUS) -> int:
    """How often the guard stopped the firm since `day`, from the message log: it outlives a cleared stop file."""
    return sum(m["from"] == "GUARD" and m["type"] == "ALERT" and m["ts"][:10] >= day for m in bus.read(path))
