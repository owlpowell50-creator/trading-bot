"""package.py - the evidence package for the owner's real-money decision, built only when a track is READY.

READY = all eight GO-LIVE CHECK criteria passed AND every threshold approved by the owner (check.py). The package is
one note per track ("Go-Live/Evidence/<bot> <version> <date>.md") plus a record in state/golive/packages.jsonl
(hash chain) holding the SHA-256 of every file the evidence comes from, so the owner (or an auditor) can confirm
nothing changed after it was built. Then it waits. It does not ask for, set or connect anything: the mode stays
paper and live_trading_confirmed stays false (checked and written into the package); the owner decides.
"""
from __future__ import annotations

import hashlib
from datetime import date

from . import core as C

EVIDENCE = ["state/strategy_config.json", "state/learn/strategies.jsonl", "state/learn/journal.jsonl", "state/daytrade_live.json",
            "state/runs.json", "state/costs.json", "state/benchmarks.json", "state/reality/ledger_long-term.jsonl",
            "state/reality/ledger_day-trader.jsonl", "state/golive/drills.jsonl", "state/golive/explanations.jsonl",
            "state/golive/expectations.jsonl", "state/golive/status.json", "state/reality/approved_limits.json",
            "02 - Risk Limits.md", "state/risklock/approvals.jsonl"]


def _rel(p) -> str:
    try:
        return p.relative_to(C.ROOT).as_posix()
    except ValueError:
        return str(p)


def _sha(p) -> str | None:
    f = C.ROOT / p
    return hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None


def paper_mode() -> dict:
    from bot import risk_lock as RL
    return {"mode": RL.LIMITS["MODE"], "live_trading_confirmed": RL.LIMITS["LIVE_TRADING_CONFIRMED"]}


def build(status: dict, today: str | None = None) -> list:
    """Write a package for every READY track that has none yet for its quarter. Returns what was written."""
    today = today or date.today().isoformat()
    out = []
    L = C.log(C.PACKAGES)
    for tr in status["tracks"]:
        if not tr.get("ready"):
            continue
        rid = f"PKG-{tr['bot']}-{tr['version']}-{tr['start']}"
        if L.get(rid):
            out.append({"id": rid, "action": "already built"})
            continue
        pm = paper_mode()
        if pm["mode"] is None or str(pm["mode"]).endswith("-live") or str(pm["live_trading_confirmed"]).lower() != "false":
            raise RuntimeError(f"refusing to build a package while the risk note is not in paper mode: {pm}")
        weekly = sorted(_rel(p) for p in C.WEEKLY.glob("*.json") if p.stem >= tr["start"])
        files = {p: _sha(p) for p in EVIDENCE + weekly}
        note = C.NOTES / "Evidence" / f"{tr['bot']} {tr['version']} {today}.md"
        note.parent.mkdir(parents=True, exist_ok=True)
        Lm = ["---", "type: evidence-package", "categories:", '  - "[[Decisions]]"', f"date: {today}", "generated: tools/golive/package.py",
              "status: waiting for the owner", "---", "", f"# Go-live evidence package: {tr['bot']} {tr['version']}", "",
              "> [!important] Waiting for the owner's decision",
              f"> Every GO-LIVE CHECK criterion passed and every threshold is approved. Paper quarter {tr['start']} to {tr['as_of']} "
              f"({tr['days_done']} trading days). Nothing has been switched: the risk note says mode `{pm['mode']}`, "
              f"live_trading_confirmed `{pm['live_trading_confirmed']}`. No real-money account has been opened or connected.", "",
              "## Criteria", ""]
        for c in tr["criteria"]:
            Lm += [f"### {c['id']} {c['name']}: {c['status']}", ""] + [f"- {e}" for e in c["evidence"]] + [""]
        Lm += ["## Thresholds the owner approved", ""]
        Lm += [f"- {t['id']} {t['title']}: `{t['value']}` ({t['approval'].get('approval_id')}, fingerprint {t['fingerprint']})"
               for t in status["thresholds"]]
        Lm += ["", "## Friday reports in the quarter", ""] + [f"- `{w}`" for w in weekly] + ["",
               "## Evidence files (SHA-256 when the package was built)", "", "| File | SHA-256 |", "|---|---|"]
        Lm += [f"| `{p}` | {h or 'missing'} |" for p, h in files.items()]
        Lm += ["", "## What a yes would mean", "",
               "Passing means 'safe to try small', not 'proven'. If the owner decides yes, he starts small (a fraction of the paper size), "
               "adds any live keys himself, and the same check is repeated on the live track. Agents never do any of these steps.", ""]
        note.write_text("\n".join(Lm))
        rec, _ = L.append("package", rid, {"bot": tr["bot"], "version": tr["version"], "quarter": [tr["start"], tr["as_of"]],
                                           "note": _rel(note), "files": files, "paper_mode": pm,
                                           "status": "WAITING FOR THE OWNER"}, "tools/golive/package.py")
        out.append({"id": rid, "action": "built", "note": _rel(note)})
    return out
