"""python -m tools.tradelearn record | weekly [--week YYYY-Www] | gates | status | verify"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from . import analyse as A
from . import dashboard as DB
from . import note as N
from . import proposals as P
from . import record as R

WEEKLY = R.STATE / "weekly"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _missing(trades: List[dict], to: str) -> dict:
    out = {}
    for t in trades:
        if t["class"] == "paper" and (t["exit"].get("date") or t["day"]) <= to:
            for m in t.get("missing") or []:
                out[m] = out.get(m, 0) + 1
    return out


def tries_to_date(week: str, this_run: int) -> int:
    """Every entry-time test of every earlier weekly run counts as a try (each week looks at the same trades again)."""
    n = this_run
    for f in WEEKLY.glob("*.json"):
        if f.stem < week:
            try:
                n += int(json.loads(f.read_text()).get("tests_run") or 0)
            except Exception:  # noqa: BLE001
                pass
    return n


def refresh_loop_dashboard() -> Optional[Path]:
    """Redraw the research loop dashboard from its own status file so the proposals panel is current."""
    try:
        from tools.loop import dashboard as LD
        st = json.loads((Path(LD.ROOT) / "state" / "loop" / "status.json").read_text())
        return LD.write(st)
    except Exception as e:  # noqa: BLE001
        print(f"loop dashboard not redrawn ({type(e).__name__}: {e})")
        return None


def weekly(week: Optional[str] = None, gates: bool = True) -> dict:
    week = week or A.last_full_week()
    rec = R.run()
    trades = R.all_trades()
    a = A.analyse(trades, week)
    a["missing"] = _missing(trades, a["to"])
    tries = tries_to_date(week, a["tests_run"])
    new = P.propose(a["candidates"], week, tries)
    props = {p["id"]: p for p in (P.run_gates(trades) if gates else P.fold().values())}
    gen = _now()
    WEEKLY.mkdir(parents=True, exist_ok=True)
    (WEEKLY / f"{week}.json").write_text(json.dumps({k: v for k, v in a.items() if k != "groups"} | {
        "groups": {k: {x: y for x, y in g.items() if x not in ("features", "after_entry")} for k, g in a["groups"].items()},
        "generated": gen, "tries_to_date": tries, "new_proposals": [p["id"] for p in new]}, indent=1, sort_keys=True, default=str))
    path = N.write(a, props, new, rec, gen)
    paper = [t for t in trades if t["class"] == "paper"]
    status = {"generated": gen, "week": week, "note": path.stem,
              "kpi": {"paper": len(paper), "other": len(trades) - len(paper), "this_week": a["trades_this_week"],
                      "rule_breaks": sum(1 for t in paper if t["rules"]["rule_breaks"]), "tests": a["tests_run"]},
              "proposals": [{k: p[k] for k in ("id", "rule_text", "week", "status", "stages", "bot", "strategy")} for p in props.values()],
              "watch": [{k: w[k] for k in ("test", "n", "n_rest", "p", "p_holm", "mean", "mean_rest")} for w in a["watch"][:10]]}
    DB.STATUS.write_text(json.dumps(status, indent=1, sort_keys=True))
    refresh_loop_dashboard()
    return {"week": week, "records": rec, "tests": a["tests_run"], "candidates": len(a["candidates"]), "new_proposals": len(new),
            "open": sum(1 for p in props.values() if P.is_open(p)), "note": str(path.relative_to(N.ROOT))}


def verify() -> dict:
    ok1, p1 = R.verify()
    ok2, p2 = P.log().verify()
    return {"trades": {"ok": ok1, "problems": p1}, "proposals": {"ok": ok2, "problems": p2}}


def main(argv: List[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "record":
        print(json.dumps(R.run()))
    elif cmd == "weekly":
        wk = argv[argv.index("--week") + 1] if "--week" in argv else None
        print(json.dumps(weekly(wk), indent=1))
    elif cmd == "gates":
        for p in P.run_gates(R.all_trades()):
            print(p["id"], "|", p["rule_text"], "|", p["status"])
    elif cmd == "verify":
        v = verify()
        print(json.dumps(v, indent=1))
        return 0 if all(x["ok"] for x in v.values()) else 1
    elif cmd == "status":
        s = DB.load()
        print(json.dumps({k: s.get(k) for k in ("generated", "week", "note", "kpi")}, indent=1))
        for p in s.get("proposals") or []:
            print(p["id"], "|", p["rule_text"], "|", p["status"])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
