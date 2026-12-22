"""python -m firm guard [--offline] | daily [--online] | weekly | research | review | verify | status | lean | office | equities | projections"""
import json
import sys
from datetime import date

from . import agents, bus, guard, lean_bridge, research, review


def main(argv):
    cmd = argv[0] if argv else "status"
    if cmd == "guard":
        return guard.run(offline="--offline" in argv)
    if cmd == "daily":
        st = agents.daily(offline="--online" not in argv)
        if st.get("status") == "STOPPED":
            s = guard.stopped() or st["guard"]
            print(f"STOPPED: the firm did not run. The paper guard's stop of {str(s.get('at', '?'))[:10]} is still set "
                  f"(state/firm/guard_stop.json): {'; '.join(s.get('failed') or ['no reason saved'])}. "
                  f"The guard's check in this run: {st['guard']['status']}. A stop stays until it is cleared, and only the owner clears it.")
            return 2
        print(json.dumps({k: st[k] for k in ("date", "guard", "needs_owner")}, indent=1, default=str))
        return 0
    if cmd == "weekly":
        from . import report
        from bot import data
        st = json.loads((agents.FIRM_STATE / "status.json").read_text())
        hist = data.load_history()
        today = date.today().isoformat()
        iso = date.fromisoformat(today).isocalendar()
        print(report.write(f"Weekly/{iso[0]}-W{iso[1]:02d}.md", report.weekly_note(hist, today, st["scorecard"], st)))
        return 0
    if cmd == "research":
        r = research.run(register="--no-register" not in argv)
        for k, v in r["results"].items():
            print(k, v.get("gate", "benchmark"), {x: round(y, 3) for x, y in v.items() if isinstance(y, float)})
        return 0
    if cmd == "review":
        r = review.review()
        for x in r["fills"]:
            print(x["date"], x["asset"], x["side"], x["breaks"] or "ok", x["unknown"] or "")
        return 0
    if cmd == "verify":
        p = bus.verify()
        print("bus OK" if not p else "\n".join(p))
        return 1 if p else 0
    if cmd == "lean":
        print(lean_bridge.export(argv[1] if len(argv) > 1 else None))
        return 0
    if cmd == "equities":
        from . import equities
        return equities.main()
    if cmd == "projections":
        from . import projections
        print(projections.write())
        return 0
    if cmd == "office":
        from . import office
        print(office.write())
        return 0
    if cmd == "status":
        p = agents.FIRM_STATE / "status.json"
        print(p.read_text() if p.exists() else "no run yet: python -m firm daily")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
