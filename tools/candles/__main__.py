"""python -m tools.candles run | status | note | verify   (PLAYBOOK section 39)"""
from __future__ import annotations

import json
import sys

from . import report, run as R


def verify() -> dict:
    """The committed results agree with themselves: trial count, Holm count, every decision recomputed from its numbers,
    the verdict, the proposal never 'alive', the holdout looked at once per version."""
    res = report.load()
    if not res:
        return {"ok": False, "problems": ["no results yet: python -m tools.candles run"]}
    problems = []
    if res["trials"]["trading"] != R.n_trials() or len(res["tests"]) != R.n_trials():
        problems.append(f"trials {res['trials']['trading']} / tests {len(res['tests'])}, expected {R.n_trials()}")
    adj = R.F.holm([t["selection"].get("p_tradable") for t in res["tests"]])
    for t, a in zip(res["tests"], adj):
        if (a is None) != (t.get("p_holm_selection") is None) or (a is not None and abs(a - t["p_holm_selection"]) > 1e-5):
            problems.append(f"Holm p of {t['source']}/{t['pattern']}/{t['h']} does not recompute")
            break
        d = R.decide(t, t["direction"], t.get("p_holm_selection"))
        if d["passed"] != t["decision"]["passed"]:
            problems.append(f"decision of {t['source']}/{t['pattern']}/{t['h']} does not recompute")
    lib_ok = all((t.get("overfit") or {}).get("passed") for t in res["tests"] if t["decision"]["passed"])
    want = "pass" if any(t["decision"]["passed"] for t in res["tests"]) and lib_ok else "rejected"
    if res["verdict"] != want:
        problems.append(f"verdict {res['verdict']} but the decisions say {want}")
    try:
        prop = json.loads(R.PROPOSAL.read_text())
        if prop.get("status") == "alive":
            problems.append("the ledger proposal says alive: only the owner marks an idea alive")
    except (OSError, ValueError):
        problems.append("state/candles/ledger_proposal.json missing")
    from bot.learn import core as LC, evaluate as LE
    H = LC.Log(R.ROOT / "state" / "learn" / "holdout.jsonl")
    n = LE.holdout_touches(H, "data/loop/prices.csv (daily ETF OHLC)", R.D.HOLDOUT, R.FAMILY)
    if n != res["version"]:
        problems.append(f"holdout looked at {n} time(s) for {res['version']} version(s)")
    return {"ok": not problems, "problems": problems, "verdict": res["verdict"], "protocol": res["protocol_id"]}


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "run":
        v = int(argv[argv.index("--version") + 1]) if "--version" in argv else 1
        out = R.run(version=v)
        report.write(out)
        print(f"{out['verdict']}: protocol {out['protocol_id']}, {len(out['passed'])} passing tests; note written")
        return 0
    if cmd == "note":
        print(report.write())
        return 0
    if cmd == "verify":
        v = verify()
        print(json.dumps(v, indent=1))
        return 0 if v["ok"] else 1
    if cmd == "status":
        res = report.load()
        if not res:
            print("not run yet")
            return 0
        rec = res["recognition"]["variants"]
        print(f"verdict {res['verdict']} (protocol {res['protocol_id']}, {res['generated']})")
        for k, v in rec.items():
            print(f"  {k:14s} test accuracy {v['test']['accuracy']:.3f}  balanced {v['test']['balanced_accuracy']:.3f}")
        print(f"  passing tests: {len(res['passed'])} of {len(res['tests'])}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
