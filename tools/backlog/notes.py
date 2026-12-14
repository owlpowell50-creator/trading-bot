"""Vault notes from the ledger: Backlog/00 - Backlog.md, one report per finished ticket, and the hand-off for
the coordination queue (coord.py belongs to Claude 3; this writes only a file Claude 3 can ingest)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from . import ledger as L

OUT = L.ROOT / "Backlog"
STATUS_WORDS = {"QUEUED": "queued", "RUNNING": "running", "REPORTED": "finished, PR open, not merged",
                "MERGED": "merged", "CLOSED": "closed"}
COORD_STATUS = {"QUEUED": "AVAILABLE", "RUNNING": "IN PROGRESS", "REPORTED": "IN REVIEW", "MERGED": "COMPLETE",
                "CLOSED": "COMPLETE"}


def _slug(t: dict) -> str:
    return f"{t['id']} {re.sub(r'[^A-Za-z0-9 +-]', '', t['title']).replace('+', 'and')}".replace("  ", " ")


def _day(ts) -> str:
    return ts[:16].replace("T", " ") + " UTC" if ts else "(time not recorded)"


def _yesno(t: dict) -> str:
    r = t.get("report")
    if not r:
        return "-"
    return "yes" if r["evidence"]["passed"] else "no"


def index(ts: List[dict]) -> str:
    done = sum(t["status"] in ("REPORTED", "MERGED", "CLOSED") for t in ts)
    passed = [t["id"] for t in ts if t.get("report") and t["report"]["evidence"]["passed"]]
    par = [t["id"] for t in ts if t.get("out_of_order")]
    rows = []
    for t in ts:
        r = t.get("report") or {}
        pr = f"PR {r['pr']}" if r.get("pr") else "-"
        link = f"[[{_slug(t)}]]" if r else t["title"]
        rows.append(f"| {t['order']} | {link} | {STATUS_WORDS[t['status']]} | {pr} | {_yesno(t)} |")
    return "\n".join([
        "---", "categories:", '  - "[[Bot docs]]"', "tags:", "  - backlog", f"updated: {_today(ts)}", "---",
        "# Backlog: the owner's 19 tasks (14 Dec 2026)", "",
        "One ticket per task, in the owner's order. Written by `python -m tools.backlog notes` from the hash-chained "
        "ledger `state/backlog/tickets.jsonl`; never edit by hand.", "",
        f"**{done} of {len(ts)} finished and tested. Strategies that passed the evidence pipeline: "
        f"{', '.join(passed) if passed else 'none'}.** Nothing is merged until Claude 3 and the Auditor review it "
        "and the owner merges.", "",
        "> [!warning] Order",
        f"> The owner asked for one ticket at a time, but his prompts arrived before that message: tickets {_span(par)} "
        "started before the ticket ahead of them had reported, so they ran in parallel. Each records why under "
        "*Started out of order*. The rest start one at a time, each after the one before has reported.", "",
        "| # | Ticket | State | Pull request | Passed the evidence pipeline |", "|---|---|---|---|---|", *rows, "",
        *_closing(ts),
        "Coordination queue: [[Coordination hand-off]].", ""])


def _closing(ts: List[dict]) -> List[str]:
    """Once every ticket has reported: the final tally and every ticket's open items in one place."""
    if len(ts) < 19 or any(not t.get("report") for t in ts):
        return []
    last = max(t["reported"] for t in ts)
    out = ["## Final tally", "",
           f"All 19 tickets reported by {_day(last)}. Pull requests open: "
           f"{sum(t['status'] == 'REPORTED' for t in ts)}; merged: {sum(t['status'] == 'MERGED' for t in ts)}. "
           f"Strategies that passed the evidence pipeline: "
           f"{sum(t['report']['evidence']['passed'] for t in ts)}.", "",
           ("### Open items as each ticket reported them (merge-order and review items were settled by the merge)"
            if all(t["status"] == "MERGED" for t in ts) else "### Still open, by ticket"), ""]
    for t in ts:
        for o in t["report"].get("open") or []:
            out.append(f"- {t['id']} ({'PR ' + str(t['report']['pr']) if t['report'].get('pr') else '-'}): {o}")
    return out + [""]


def _span(ids: List[str]) -> str:
    if not ids:
        return "none"
    return f"{ids[0][2:].lstrip('0')} to {ids[-1][2:].lstrip('0')}" if len(ids) > 1 else ids[0]


def _today(ts: List[dict]) -> str:
    stamps = [x for t in ts for x in (t["filed"], t.get("reported")) if x]
    return max(stamps)[:10] if stamps else ""


def report(t: dict) -> str:
    r = t["report"]
    ev = r["evidence"]
    lines = ["---", "categories:", '  - "[[Bot docs]]"', "tags:", "  - backlog", f"ticket: {t['id']}",
             f"status: {STATUS_WORDS[t['status']]}", f"pr: {r.get('pr') or ''}",
             f"evidence_passed: {'true' if ev['passed'] else 'false'}", "---",
             f"# {t['id']} {t['title']}: report", "",
             f"Ticket {t['order']} of 19 in [[00 - Backlog]]. Started {_day(t['started'])}, finished {_day(t['reported'])}."
             + (f" Pull request {r['pr']} ({STATUS_WORDS[t['status']]})." if r.get("pr") else ""), ""]
    if t.get("out_of_order"):
        lines += [f"**Started out of order:** {t['out_of_order']}", ""]
    lines += ["## What was built", r["built"], "", "## Test results", r["tests"], "",
              "## Decisions made without asking the owner"]
    lines += [f"- {d}" for d in r["decisions"]] or ["- none"]
    lines += ["", "## Did any strategy pass the evidence pipeline?",
              f"**{'Yes' if ev['passed'] else 'No'}.** {ev.get('detail', '')}", ""]
    if r.get("open"):
        lines += ["## Still open", *[f"- {o}" for o in r["open"]], ""]
    for n in t["notes"]:
        lines += [f"> [!note] {n['state']} {_day(n['at'])}", f"> {n['note']}", ""]
    for a in t["amendments"]:
        lines += [f"> [!note] Amendment {_day(a['at'])} (to ledger line {a['of']})", f"> {a['note']}", ""]
    return "\n".join(lines)


def handoff(ts: List[dict]) -> dict:
    """What Claude 3 can ingest into coord.py: one task per ticket with its coord status. Nothing here runs coord.py."""
    return {"source": "state/backlog/tickets.jsonl", "for": "claude-3 (owner of Company/_coordination/coord.py)",
            "why": "coord.py accepts only claude-1/2/3 and the oversight roles as senders; the backlog thread is none "
                   "of them, so it does not post there and does not edit coord.py.",
            "tickets": [{"id": t["id"], "order": t["order"], "name": f"Backlog {t['id']}: {t['title']}",
                         "coord_status": COORD_STATUS[t["status"]], "pr": (t.get("report") or {}).get("pr"),
                         "report": f"Backlog/Reports/{_slug(t)}.md" if t.get("report") else None} for t in ts]}


def handoff_note(h: dict) -> str:
    cmds = []
    for x in h["tickets"]:
        cmds.append(f'python3 coord.py claim --session claude-3 --id B-{x["id"][2:]} --name "{x["name"]}"')
        cmds.append(f'python3 coord.py task --session claude-3 --id B-{x["id"][2:]} --status "{x["coord_status"]}" '
                    f'--verification "{("PR " + str(x["pr"])) if x["pr"] else "not finished"}" '
                    f'--notes "{x["report"] or "Backlog/00 - Backlog.md"}"')
    return "\n".join([
        "---", "categories:", '  - "[[Bot docs]]"', "tags:", "  - backlog", "  - coordination", "---",
        "# Coordination hand-off: the 19 backlog tickets", "",
        "The owner asked for each task to be a ticket in the coordination queue. That queue is "
        "`Company/_coordination/coord.py`, which belongs to Claude 3 and accepts only claude-1, claude-2, claude-3 "
        "and the oversight roles as senders. The backlog thread is none of them, so it did not post there under "
        "another bot's name and did not edit coord.py.", "",
        "Instead the tickets live in their own ledger (`state/backlog/tickets.jsonl`, one writer, hash-chained) and "
        "this hand-off lists them for Claude 3 to take into coord.py. The machine-readable copy is "
        "`state/backlog/coord_handoff.json`. Claude 3 decides whether to run these; the ids B-01..B-19 are proposals "
        "and were free in TASK_OWNERSHIP.json on 14 Dec 2026. The claims name no files: the report notes stay "
        "written by the backlog ledger alone.", "",
        "```bash", 'cd "Company/_coordination"', *cmds, "```", ""])


def write(out: Path = OUT, path: Path = L.LEDGER) -> dict:
    ts = L.tickets(path)
    (out / "Reports").mkdir(parents=True, exist_ok=True)
    written = []
    p = out / "00 - Backlog.md"; p.write_text(index(ts)); written.append(p)
    for t in ts:
        if t.get("report"):
            p = out / "Reports" / f"{_slug(t)}.md"; p.write_text(report(t)); written.append(p)
    h = handoff(ts)
    p = out / "Coordination hand-off.md"; p.write_text(handoff_note(h)); written.append(p)
    hj = path.parent / "coord_handoff.json"
    hj.write_text(json.dumps(h, indent=1) + "\n"); written.append(hj)
    return {"tickets": len(ts), "written": [str(x) for x in written]}
