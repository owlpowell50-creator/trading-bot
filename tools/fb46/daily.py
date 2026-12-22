"""
daily.py - the scheduled Financial Brain 46.0 health check (owner's approval, chat 5 Dec 2026).

Runs every day in GitHub Actions (.github/workflows/fb46_health.yml): market-data quality, component health, the
scheduled-job registry, hash-chain integrity of the FB46 logs, the CRO's automatic kill triggers and the risk officer's
gate decisions since the last check. It writes state/fb46/daily_health.json, health.json, dataq.json, one entry in the
hash-chained state/fb46/health_log.jsonl and the generated note "Company/00 - Financial Brain 46.0 Daily Health.md".

What it may do to the bots: only ADD a stop. If an automatic trigger is active it trips the CRO kill switch
(state/fb46/kill.json), which blocks new paper entries until someone recovers it with a written reason. It never clears
a stop, never touches state/halt.json, the owner's off switch or the strategy config, and never sends an order.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from .common import OUT, ROOT, STATE, chain_append, chain_read, chain_verify, now, write_json
from . import cro, dataq as Q, health as H

NOTE = "Company/00 - Financial Brain 46.0 Daily Health.md"
ICON = {"HEALTHY": "🟢", "DEGRADED": "🟡", "BLOCKED": "🟠", "FAILED": "🔴", "NOT CONFIGURED": "⚪", "UNKNOWN": "⚫"}
GATE_BOTS = ("day-trader", "long-term")


def _since_last(state: Path) -> Optional[str]:
    rows = chain_read(state / "fb46" / "health_log.jsonl")
    return rows[-1]["recorded_at"] if rows else None


def gate_summary(state: Path, since: Optional[str]) -> dict:
    """The risk officer's decisions since the last daily check (or the last 24 hours on the first run)."""
    since = since or (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="seconds")
    out = {"since": since, "bots": {}}
    for bot in GATE_BOTS:
        rows = [r for r in chain_read(state / "fb46" / f"gate_{bot}.jsonl") if r["recorded_at"] > since]
        rej = [r["body"] for r in rows if r["body"]["decision"] == "REJECT"]
        out["bots"][bot] = {"reviewed": len(rows), "approved": len(rows) - len(rej), "rejected": len(rej),
                            "rejections": [{"symbol": b["symbol"], "side": b["side"], "strategy": b.get("strategy"),
                                            "failed": b["failed"]} for b in rej[-10:]]}
    return out


def chains(state: Path) -> List[dict]:
    res = []
    for p in sorted((state / "fb46").glob("*.jsonl")):
        ok, why = chain_verify(p)
        res.append({"file": f"state/fb46/{p.name}", "entries": len(chain_read(p)), "intact": ok, "detail": why})
    return res


def run(state: Path = STATE, trip: bool = True, jobs: Optional[dict] = None, data_report: Optional[dict] = None) -> dict:
    since = _since_last(state)
    dr = data_report or Q.run(H.ny_today())
    jb = jobs or H.job_registry()
    comps = H.components(None, jb, dr)
    comps = [c for c in comps if c["component"] not in ("Obsidian vault links", "Graph colour configuration", "Agent coordination")]
    ch = chains(state)
    triggers = cro.auto_triggers(state)
    before = cro.kill_status(state)
    tripped = None
    already = bool((before["sources"].get("cro_kill") or {}).get("tripped"))
    if triggers and trip and not already:
        tripped = cro.trip("; ".join(triggers), "CRO daily health check (fb46_health.yml)", state)
    ks = cro.kill_status(state)
    gates = gate_summary(state, since)
    failed = [c for c in comps if c["status"] == "FAILED"]
    broken = [c for c in ch if not c["intact"]]
    attention = bool(failed or broken or triggers)
    r = {"checked": now(), "since": since, "attention": attention,
         "summary": {s: sum(1 for c in comps if c["status"] == s) for s in ICON if any(c["status"] == s for c in comps)},
         "components": comps, "chains": ch, "triggers": triggers, "tripped_now": tripped, "kill": ks, "gates": gates,
         "data": {"reference_market_day": dr.get("reference_market_day"), "counts": dr["counts"], "stale": dr["stale_symbols"],
                  "failing": [{"symbol": s["symbol"], "issues": s["issues"][:2]} for s in dr["series"] if s["status"] == "FAIL"]},
         "jobs": [{k: j.get(k) for k in ("id", "name", "file", "status", "last_run", "next_run_utc", "owner")} for j in jb["jobs"]],
         "actions_minutes_7d": jb.get("actions_minutes_7d")}
    return r


def note(r: dict) -> str:
    built = r["checked"][:16].replace("T", " ") + " UTC"
    ks, g = r["kill"], r["gates"]
    L = ["---", "categories:", '  - "[[Bot docs]]"', "tags:", "  - financial-brain-46", "  - health-check", f"updated: {built}",
         "generated_by: python -m tools.fb46 daily (GitHub Actions, every day)", "---",
         "# Financial Brain 46.0 Daily Health", "",
         "> [!info] Generated every day by GitHub Actions; do not edit by hand",
         "> Paper accounts only; real money is disabled. This check can add a stop (the CRO kill switch) when an automatic trigger "
         "is active; it never clears one and never sends an order. The full picture: the Financial Brain 46.0 Master Command Center in the vault's Company folder; the rules: [[PLAYBOOK]].", ""]
    if r["attention"]:
        why = ([f"{len([c for c in r['components'] if c['status'] == 'FAILED'])} component(s) FAILED"] if any(c["status"] == "FAILED" for c in r["components"]) else []) \
            + ([f"{sum(1 for c in r['chains'] if not c['intact'])} log(s) with a broken hash chain"] if any(not c["intact"] for c in r["chains"]) else []) \
            + ([f"automatic stop trigger: {'; '.join(r['triggers'])}"] if r["triggers"] else [])
        L += ["> [!warning] Needs attention", "> " + "; ".join(why) + ".", ""]
    else:
        L += ["> [!success] Nothing needs attention", "> No component failed, every hash-chained log is intact and no automatic stop trigger is active.", ""]
    L += [f"**Checked:** {built}. **Kill switches:** " + ("🔴 STOPPED: " + "; ".join(ks["reasons"]) if ks["stopped"] else "🟢 clear (no stop active)")
          + (" (tripped by this check)" if r["tripped_now"] else "") + ".", ""]
    L += ["## Risk officer decisions since the last check", "",
          f"Since {g['since'][:16].replace('T', ' ')} UTC. Every paper order either bot tried to send went through the gate first.", "",
          "| Bot | Orders reviewed | Approved | Rejected | Last rejections |", "|---|---|---|---|---|"]
    for bot, b in g["bots"].items():
        last = "; ".join(f"{x['side']} {x['symbol']} ({', '.join(x['failed'])})" for x in b["rejections"][-3:]) or "none"
        L.append(f"| {bot} | {b['reviewed']} | {b['approved']} | {b['rejected']} | {last} |")
    L += ["", "## Components", "", "| Status | Component | Detail |", "|---|---|---|"]
    order = {s: i for i, s in enumerate(("FAILED", "BLOCKED", "DEGRADED", "UNKNOWN", "NOT CONFIGURED", "HEALTHY"))}
    for c in sorted(r["components"], key=lambda c: order.get(c["status"], 9)):
        L.append(f"| {ICON.get(c['status'], '')} {c['status']} | {c['component']} | {c['detail'][:220].replace('|', '/')} |")
    d = r["data"]
    L += ["", "## Market data", "",
          f"Reference market day {d['reference_market_day']}: {d['counts'].get('OK', 0)} series clean, {d['counts'].get('WARN', 0)} with items to "
          f"investigate, {d['counts'].get('FAIL', 0)} failing. Stale: {', '.join(d['stale']) or 'none'}.", ""]
    for f in d["failing"]:
        L.append(f"- **{f['symbol']}**: {'; '.join(f['issues'])}. The risk officer refuses new buys of it until the data is repaired; sells still go.")
    bad_jobs = [j for j in r["jobs"] if j["status"] in ("FAILED", "DEGRADED")]
    L += ["", "## Scheduled jobs", "",
          f"{len(r['jobs'])} workflows; {len(bad_jobs)} whose last run did not succeed"
          + (f"; Actions minutes in the last 7 days: {r['actions_minutes_7d']}" if r.get("actions_minutes_7d") is not None else "") + ".", ""]
    for j in bad_jobs:
        L.append(f"- {j['name']} (`{j['file']}`): {j['status']}, {j['last_run']}; owner {j['owner']}")
    L += ["", "## Hash-chained logs", "", "| Log | Entries | Integrity |", "|---|---|---|"]
    L += [f"| `{c['file']}` | {c['entries']} | {'intact' if c['intact'] else '**BROKEN**: ' + c['detail']} |" for c in r["chains"]]
    L += ["", "## If something is red", "",
          "- A FAILED component or a broken log: open the matching section of the 46.0 Master Command Center (vault, Company folder) and the "
          "workflow run in GitHub Actions (*FB46 daily health check*).",
          "- A CRO stop: new paper entries are refused; closing orders and moves to the cash fund still go. To clear it after fixing "
          "the cause: `python -m tools.fb46 kill recover \"<why it is safe>\" --confirm` (refused while a trigger is still active).",
          "- The day trader's own kill switch (`state/halt.json`) and the owner's off switch are separate and are never changed by this check.", ""]
    return "\n".join(L)


def main(state: Path = STATE, root: Path = ROOT, trip: bool = True, write_note: bool = True) -> int:
    r = run(state, trip=trip)
    write_json(state / "fb46" / "daily_health.json", r)
    write_json(state / "fb46" / "health.json", {"components": r["components"], "jobs": {"jobs": r["jobs"]}, "built": r["checked"]})
    write_json(state / "fb46" / "dataq.json", {"checked": r["checked"], **r["data"]})
    chain_append(state / "fb46" / "health_log.jsonl", {"event": "daily", "attention": r["attention"], "summary": r["summary"],
                                                       "triggers": r["triggers"], "tripped": bool(r["tripped_now"]),
                                                       "stopped": r["kill"]["stopped"],
                                                       "chains_broken": [c["file"] for c in r["chains"] if not c["intact"]],
                                                       "gates": {b: {k: v for k, v in x.items() if k != "rejections"} for b, x in r["gates"]["bots"].items()}})
    if write_note:
        p = root / NOTE
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(note(r))
    print(json.dumps({"attention": r["attention"], "summary": r["summary"], "triggers": r["triggers"], "stopped": r["kill"]["stopped"],
                      "gates": {b: {k: v for k, v in x.items() if k != "rejections"} for b, x in r["gates"]["bots"].items()}}, indent=1))
    return 1 if r["attention"] else 0
