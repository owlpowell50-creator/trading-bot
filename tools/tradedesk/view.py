"""The desk view: who is doing what, the open tickets, and each role's last output.

Written only by this module:
  state/desk/status.json          the same facts as data
  Desk/Trading Desk.html          a self-contained page (no scripts, no network); opens in any browser or Obsidian
  Desk/00 - Trading Desk.md       the vault note
`panel(status)` gives the same view as an HTML fragment; the Research loop dashboard embeds it as its "Trading desk"
card. A missing source shows a dash or a short message, never an error.
"""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from . import queue as Q
from . import roles as R

OUT_DIR = R.ROOT / "Desk"
HTML_OUT = OUT_DIR / "Trading Desk.html"
NOTE_OUT = OUT_DIR / "00 - Trading Desk.md"
STATUS = R.STATE / "status.json"


def _e(x) -> str:
    return html.escape("–" if x is None else str(x))


def _health(role: str, rep: Optional[dict]) -> str:
    """ok | alert | unknown, from the role's own last report body."""
    if not rep:
        return "unknown"
    b = rep.get("body") or {}
    bad = {"risk": not b.get("locks_ok", True) or b.get("halted") or b.get("fb46_stop"),
           "trader": not b.get("approved_only", True),
           "auditor": not b.get("queue_ok", True) or b.get("safety_checks") is False
                      or any(v is not True for v in (b.get("chains") or {}).values()),
           "researcher": bool(b.get("error"))}.get(role, False)
    return "alert" if bad else "ok"


def build(base: Path = R.OUTBOX) -> dict:
    st = Q.state(base)
    problems = Q.verify(base)
    roles = []
    for r in R.ORDER:
        meta = R.ROLES[r]
        mine = Q.assigned(st, r)
        taken = [t for t in mine if t["status"] == "taken"]
        rep = st["reports"].get(r)
        last = st["last"].get(r)
        doing = (f"working {taken[0]['id']}: {taken[0]['subject']}" if taken else
                 f"{len(mine)} ticket(s) waiting" if mine else "idle: nothing assigned")
        roles.append({"role": r, "title": meta["title"], "holder": meta["holder"], "job": meta["job"],
                      "doing": doing, "assigned": len(mine), "health": _health(r, rep),
                      "last_report": {"at": rep["at"], "actor": rep["actor"], "subject": rep["subject"]} if rep else None,
                      "last_event": {"at": last["at"], "kind": last["kind"], "ticket": last.get("ticket"),
                                     "subject": last["subject"]} if last else None,
                      "runs": meta["runs"], "firm": meta["firm"]})
    tickets = sorted(Q.open_tickets(st), key=lambda t: t["opened_at"])
    closed = sorted([t for t in st["tickets"].values() if t["status"] not in ("open", "taken")],
                    key=lambda t: t["closed_at"] or "", reverse=True)
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "roles": roles, "queue_ok": not problems, "queue_problems": problems[:10],
            "open": [{"id": t["id"], "type": t["type"], "from": t["from"], "to": t["to"], "status": t["status"],
                      "subject": t["subject"], "opened_at": t["opened_at"], "ref": t.get("ref")} for t in tickets],
            "recent_closed": [{"id": t["id"], "type": t["type"], "to": t["to"], "status": t["status"],
                               "verdict": t.get("verdict"), "subject": t["subject"], "closed_at": t["closed_at"],
                               "result": (t.get("result") or {}).get("reason") or ""} for t in closed[:12]],
            "waiting_for_owner": [t["id"] for t in tickets if t["to"] == R.OWNER],
            "pieces": R.pieces_status(),
            "counts": {"tickets": len(st["tickets"]), "open": len(tickets), "closed": len(closed)}}


CSS = """
.desk{font:13px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;color:#e2e8f0}
.desk h2{font-size:16px;margin:0 0 8px} .desk h3{font-size:14px;margin:14px 0 6px;color:#cbd5e1}
.desk .roles{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}
.desk .role{background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:10px 12px;overflow-wrap:anywhere}
.desk .role b{font-size:14px} .desk .muted{color:#94a3b8;font-size:12px}
.desk .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
.desk .ok{background:#22c55e} .desk .alert{background:#ef4444} .desk .unknown{background:#64748b}
.desk table{width:100%;border-collapse:collapse;font-size:12px} .desk td,.desk th{padding:5px 6px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:top}
.desk .tw{overflow-x:auto} .desk .pill{border:1px solid #334155;border-radius:9px;padding:0 6px;font-size:11px;white-space:nowrap}
"""


def panel(s: Optional[dict] = None) -> str:
    s = s or build()
    cards = []
    for r in s["roles"]:
        lr = r["last_report"]
        cards.append(
            f'<div class="role"><div><span class="dot {r["health"]}"></span><b>{_e(r["title"])}</b> '
            f'<span class="muted">· {_e(r["holder"])}</span></div>'
            f'<div class="muted">{_e(r["job"])}</div>'
            f'<div style="margin-top:6px"><span class="pill">now</span> {_e(r["doing"])}</div>'
            f'<div style="margin-top:4px"><span class="pill">last output</span> '
            + (f'{_e(lr["subject"])} <span class="muted">({_e(lr["at"])}, {_e(lr["actor"])})</span>' if lr else
               '<span class="muted">no run yet</span>') + '</div></div>')
    rows = "".join(f'<tr><td>{_e(t["id"])}</td><td>{_e(t["type"])}</td><td>{_e(t["from"])} → {_e(t["to"])}</td>'
                   f'<td>{_e(t["status"])}</td><td>{_e(t["subject"])}</td><td>{_e(t["opened_at"][:16])}</td></tr>'
                   for t in s["open"]) or '<tr><td colspan="6" class="muted">No open tickets</td></tr>'
    done = "".join(f'<tr><td>{_e(t["id"])}</td><td>{_e(t["type"])}</td><td>{_e(t["status"])}'
                   f'{" " + _e(t["verdict"]) if t["verdict"] and t["verdict"] != t["status"][:-2] else ""}</td>'
                   f'<td>{_e(t["subject"])}</td><td>{_e((t["closed_at"] or "")[:16])}</td></tr>'
                   for t in s["recent_closed"]) or '<tr><td colspan="5" class="muted">Nothing closed yet</td></tr>'
    pcs = "".join(f'<tr><td>{_e(R.ROLES[p["role"]]["title"])}</td><td>{_e(p["what"])}</td>'
                  f'<td>{"merged: " + _e(p["file"]) if p["merged"] else "being built (thread: " + _e(p["thread"]) + ")"}</td></tr>'
                  for p in s["pieces"])
    qs = ("queue intact: one writer per outbox, every chain and gate checks out" if s["queue_ok"]
          else "QUEUE PROBLEMS: " + "; ".join(s["queue_problems"][:3]))
    owner = (f' · <b>waiting for Oliver:</b> {", ".join(s["waiting_for_owner"])}' if s["waiting_for_owner"] else "")
    return (f'<div class="desk"><h2>Trading desk</h2><div class="muted">{_e(s["counts"]["open"])} open of '
            f'{_e(s["counts"]["tickets"])} tickets · {_e(qs)}{owner} · updated {_e(s["generated"])}</div>'
            f'<h3>Who is doing what</h3><div class="roles">{"".join(cards)}</div>'
            f'<h3>Open tickets</h3><div class="tw"><table><tr><th>ticket</th><th>type</th><th>route</th><th>status</th>'
            f'<th>subject</th><th>opened (UTC)</th></tr>{rows}</table></div>'
            f'<h3>Recently closed</h3><div class="tw"><table><tr><th>ticket</th><th>type</th><th>outcome</th><th>subject</th>'
            f'<th>closed (UTC)</th></tr>{done}</table></div>'
            f'<h3>Pieces other threads are building for the desk</h3><div class="tw"><table>{pcs}</table></div></div>')


def write(base: Path = R.OUTBOX, out_dir: Path = OUT_DIR, status_path: Path = STATUS) -> dict:
    s = build(base)
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Trading desk</title>'
           f'<style>body{{background:#020617;margin:0;padding:16px}}{CSS}</style></head><body>{panel(s)}</body></html>\n')
    (out_dir / HTML_OUT.name).write_text(doc)
    (out_dir / NOTE_OUT.name).write_text(note(s))
    return s


def note(s: dict) -> str:
    L = ["---", "categories:", '  - "[[Bot docs]]"', "type: desk", f"updated: {s['generated'][:10]}",
         "tags: [trading-desk, agents]", "---", "", "# Trading desk", "",
         "Six roles, one job each, each writing only its own outbox. Work moves between them as tickets in the desk "
         "queue (`state/desk/outbox/`). Generated by `python -m tools.tradedesk view`; do not edit by hand. "
         "How it works: PLAYBOOK section 33.", "",
         "> [!info] Paper only", "> No role places an order. The bots' own runs trade on the paper accounts, past the "
         "kill switch and the risk officer. Only Oliver approves a strategy.", "",
         f"Queue: **{'intact' if s['queue_ok'] else 'PROBLEMS: ' + '; '.join(s['queue_problems'][:3])}** · "
         f"{s['counts']['open']} open of {s['counts']['tickets']} tickets"
         + (f" · waiting for Oliver: {', '.join(s['waiting_for_owner'])}" if s["waiting_for_owner"] else ""), "",
         "## Who is doing what", "", "| role | held by | now | last output |", "|---|---|---|---|"]
    for r in s["roles"]:
        lr = r["last_report"]
        cell = f"{lr['subject']} ({lr['at'][:16]})" if lr else "no run yet"
        L.append(f"| {r['title']} | {r['holder']} | {r['doing']} | {cell} |".replace("\n", " "))
    L += ["", "## Open tickets", ""]
    if s["open"]:
        L += ["| ticket | type | route | status | subject |", "|---|---|---|---|---|"]
        L += [f"| {t['id']} | {t['type']} | {t['from']} → {t['to']} | {t['status']} | {t['subject']} |" for t in s["open"]]
    else:
        L.append("None.")
    L += ["", "## Recently closed", ""]
    if s["recent_closed"]:
        L += ["| ticket | type | outcome | subject |", "|---|---|---|---|"]
        L += [f"| {t['id']} | {t['type']} | {t['status']} {t['verdict'] or ''} | {t['subject']} |" for t in s["recent_closed"]]
    else:
        L.append("None yet.")
    L += ["", "## Pieces other threads are building", ""]
    L += [f"- {R.ROLES[p['role']]['title']}: {p['what']}: " + (f"merged (`{p['file']}`)" if p["merged"] else "not merged yet")
          for p in s["pieces"]]
    L += ["", "See also: [[PLAYBOOK]] · [[00 - Research Loop]] · [[01 - Agents and Protocol]]", ""]
    return "\n".join(L)
