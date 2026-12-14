"""python -m tools.risk <command>     (measurement only: never changes a limit, never trades)

  run          score every loop strategy, both paper bots and the two accounts together; write
               state/risk/scorecard.json, "Research Loop/Risk Scorecard.md", "Research Loop/Risk Scorecard.html"
               and refresh the loop dashboard (its Risk scorecard card)
  show         the portfolio table from the last scorecard (no re-run)
  verify       the scorecard file is present, complete and consistent (exit 1 on a problem)
"""
from __future__ import annotations

import json
import sys

from . import cards as C, scorecard as S

HTML = S.ROOT / "Research Loop" / "Risk Scorecard.html"


def standalone(sc: dict) -> str:
    """The dashboard card on a page of its own (same look as the loop dashboard)."""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Risk scorecard</title><style>
body{{margin:0;background:#020617;color:#e2e8f0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:20px}} .sub{{color:#94a3b8;margin-bottom:10px}}
.grid{{display:grid;gap:14px}} .card{{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:14px;min-width:0}}
.card h2{{font-size:14px;margin:0 0 10px;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em}}
table{{width:100%;border-collapse:collapse;font-size:12px}} td,th{{padding:5px 6px;border-bottom:1px solid #1e293b;text-align:left}}
th{{color:#94a3b8;font-weight:600}} .empty{{color:#94a3b8;padding:18px 0}} .table-wrap{{overflow-x:auto}}
details.pm{{border-bottom:1px solid #1e293b;padding:6px 0}} summary{{cursor:pointer}}
</style></head><body><main>{C.panel(sc)}</main></body></html>
"""


def verify(sc) -> list:
    p = []
    if not sc:
        return ["state/risk/scorecard.json missing or unreadable"]
    ids = [e["id"] for e in sc.get("entities", [])]
    for need in ("bot:long-term", "bot:day-trader", "portfolio:paper"):
        if need not in ids:
            p.append(f"{need} missing")
    if not any(i.startswith("loop:") for i in ids):
        p.append("no loop strategy scored")
    for e in sc.get("entities", []):
        if [f["measure"] for f in e.get("flags", [])] != ["beta", "cvar95", "drawdown"]:
            p.append(f"{e['id']}: flags incomplete")
        c = e.get("current")
        if c:
            for k in ("volatility", "var", "cvar", "drawdown", "beta"):
                if k not in c:
                    p.append(f"{e['id']}: {k} missing")
            for lv in ("95", "99"):
                if set(c["var"][lv]) != {"historical", "parametric", "monte_carlo"}:
                    p.append(f"{e['id']}: VaR {lv} not three ways")
    if "never trades" not in (sc.get("rule") or ""):
        p.append("rule line missing")
    return p


def main(argv) -> int:
    cmd = argv[0] if argv else "help"
    if cmd == "run":
        sc = S.build()
        S.write(sc)
        C.write_note(sc)
        HTML.write_text(standalone(S.load()))
        try:
            from tools.loop import dashboard as DB
            st = json.loads((S.ROOT / "state" / "loop" / "status.json").read_text())
            DB.write(st)
        except Exception as e:  # noqa: BLE001 - the loop dashboard is a view; the scorecard stands
            print(f"loop dashboard not refreshed: {e}")
        print(json.dumps(sc["counts"]), "errors:", len(sc["errors"]))
        for e in sc["errors"]:
            print("ERROR", e["id"], e["error"])
        return 1 if sc["errors"] else 0
    if cmd == "show":
        sc = S.load()
        if not sc:
            print("no scorecard yet: python -m tools.risk run")
            return 1
        print("\n".join(l for l in C.note(sc).splitlines() if l.startswith("|")))
        return 0
    if cmd == "verify":
        p = verify(S.load())
        print("ok" if not p else "\n".join(p))
        return 1 if p else 0
    print(__doc__)
    return 0 if cmd in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
