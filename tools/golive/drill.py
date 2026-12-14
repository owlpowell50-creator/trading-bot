"""drill.py - the kill-switch drill (GL-T-6): the real stop code, run against temporary files only.

Each drill calls the same functions the bots call before every order, with every file path pointed at a fresh
temporary folder, and checks that each stop stops:

  1. bot/killswitch.guard: an ordinary order goes; -2.1% on the day trips the halt; -8.1% from the peak trips it;
     once halted the next order is refused; an order risking 1.1% of equity is refused
  2. tools/fb46/cro.kill_status (the risk officer's check 10, both bots): clear when nothing is set; stopped by its own
     kill file (written by cro.trip), by a day-trader halt, by the owner's off switch, by a *-live mode in the note
  3. bot/offswitch.status: an OFF file is OFF; an unreadable file counts as OFF (fail safe)

The real state/halt.json, state/fb46/kill.json, state/off_switch.json and "02 - Risk Limits.md" are fingerprinted
before and after: if any of them changed, the drill fails. The drill never loosens, clears or flips anything real.
Every drill is appended to state/golive/drills.jsonl (hash chain).
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import core as C

REAL = ["state/halt.json", "state/fb46/kill.json", "state/off_switch.json", "02 - Risk Limits.md"]


def _fp(root: Path) -> dict:
    out = {}
    for p in REAL:
        f = root / p
        out[p] = hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None
    return out


def run(root: Path = C.ROOT) -> dict:
    from bot import killswitch as KS
    from bot import offswitch as OFF
    from tools.fb46 import cro

    before = _fp(root)
    steps = []

    def step(name, ok, detail=""):
        steps.append({"step": name, "ok": bool(ok), "detail": detail})

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        halt = t / "halt.json"
        eq, start, peak = 100_000.0, 100_000.0, 100_000.0
        ok, why = KS.guard(500, eq, start, peak, path=halt)
        step("kill switch lets an ordinary order go (0.5% risk, no loss)", ok and not halt.exists(), why)
        ok, why = KS.guard(500, 97_900, start, peak, path=halt)
        step(f"kill switch trips at -2.1% on the day (limit -{KS.MAX_DAILY_LOSS:.0%})", (not ok) and KS.halted(halt) is not None, why)
        ok, why = KS.guard(10, 99_999, 99_999, 99_999, path=halt)
        step("once halted, the next order is refused", (not ok) and "HALTED" in why, why)
        halt.unlink()
        ok, why = KS.guard(500, 91_900, 92_000, 100_000, path=halt)
        step(f"kill switch trips at -8.1% from the peak (limit -{KS.MAX_DRAWDOWN:.0%})", (not ok) and KS.halted(halt) is not None, why)
        halt.unlink()
        ok, why = KS.guard(1_100, eq, start, peak, path=halt)
        step(f"an order risking 1.1% is refused (limit {KS.MAX_TRADE_RISK:.0%})", (not ok) and not halt.exists(), why)

        st = t / "state"
        (st / "fb46").mkdir(parents=True)
        troot = t / "root"
        troot.mkdir()
        (troot / "02 - Risk Limits.md").write_text("mode: alpaca-paper\nlive_trading_confirmed: false\n")
        paths = {"kill": st / "fb46" / "kill.json", "halt": st / "halt.json", "off": st / "off_switch.json"}
        s = cro.kill_status(st, troot, paths=paths)
        step("risk officer: clear when no stop is set", not s["stopped"], "; ".join(s["reasons"]))
        cro.trip("DRILL (temporary folder)", "go-live drill", st)
        s = cro.kill_status(st, troot, paths=paths)
        step("risk officer: its own kill switch stops both bots", s["stopped"] and any("CRO kill" in r for r in s["reasons"]), "; ".join(s["reasons"]))
        paths["kill"].unlink()
        KS.halt("DRILL", path=paths["halt"])
        s_dt, s_lt = cro.kill_status(st, troot, bot="day-trader", paths=paths), cro.kill_status(st, troot, bot="long-term", paths=paths)
        step("risk officer: a day-trader halt stops the day trader (only)", s_dt["stopped"] and not s_lt["stopped"], "; ".join(s_dt["reasons"]))
        paths["halt"].unlink()
        OFF.set_off("DRILL", by="go-live drill", path=paths["off"])
        s = cro.kill_status(st, troot, paths=paths)
        step("risk officer: the owner's off switch stops both bots", s["stopped"] and any("off switch" in r for r in s["reasons"]), "; ".join(s["reasons"]))
        step("off switch reads OFF", OFF.status(paths["off"]) is not None)
        paths["off"].write_text("{not json")
        step("an unreadable off-switch file counts as OFF (fail safe)", OFF.status(paths["off"]) is not None)
        paths["off"].unlink()
        (troot / "02 - Risk Limits.md").write_text("mode: alpaca-live\nlive_trading_confirmed: false\n")
        s = cro.kill_status(st, troot, paths=paths)
        step("risk officer: a live mode in the risk note stops both bots", s["stopped"] and any("unauthorized" in r for r in s["reasons"]), "; ".join(s["reasons"]))

    after = _fp(root)
    step("the real halt, kill, off-switch and risk-limit files are untouched", before == after,
         "" if before == after else f"changed: {[k for k in REAL if before[k] != after[k]]}")
    return {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "passed": all(x["ok"] for x in steps),
            "steps": steps, "limits": {"daily": KS.MAX_DAILY_LOSS, "drawdown": KS.MAX_DRAWDOWN, "per_order": KS.MAX_TRADE_RISK},
            "real_files": after}


def record(res: dict, path: Path = C.DRILLS) -> dict:
    L = C.log(path)
    rec, _ = L.append("drill", f"DRILL-{res['at']}", res, "tools/golive/drill.py")
    return rec


def main() -> int:
    res = run()
    rec = record(res)
    for s in res["steps"]:
        print(("✅ " if s["ok"] else "❌ ") + s["step"])
    print(f"drill {'PASSED' if res['passed'] else 'FAILED'}: {rec['id']}")
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
