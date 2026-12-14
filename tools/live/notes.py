"""The vault notes the updater prepares. Tables are Bases over note properties, so they redraw from the notes.

The updater never writes inside the vault itself (it lives on the Desktop, which macOS guards from background jobs).
It writes the notes into its own folder (<root>/vault-out/, the same paths as in the vault) and a manifest; the
Obsidian host (fb-home) copies a file into the vault, in place, only when its text changed, so Obsidian reloads the
open tab by itself and a quiet minute writes nothing.

Everything goes under Live/ (the updater's own notes), except the dashboard folders that the Bot/ mirror (Vault
Galaxy) does not carry, which are copied to Bot/<folder>/ the same read-only way."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from .market import CT

MARK = "tools/live (rewritten by the live updater; do not edit)"
LIVE = "Live"
BLOCK = "```fb-live\nsources: {src}\n```\n"

# Folders of repo tabs that Vault Galaxy's Bot/ mirror leaves out (its MIRROR_RX), copied by this updater instead.
MIRROR_FOLDERS = ("Research Loop", "Go-Live", "Desk", "Risk Lock", "Trade Lessons")
MIRROR_EXT = (".md", ".html", ".svg", ".png")
MIRROR_MAX = 8_000_000

# Every tab and what it reads. `marker` is the repo file whose presence means its pull request has landed.
TABS = [
    {"key": "home", "title": "Home page", "kind": "page", "where": "Home/Home", "sources": "repo, github", "pr": None, "marker": None},
    {"key": "performance", "title": "Performance", "kind": "page", "where": "Home/Performance", "sources": "repo, github", "pr": None, "marker": None},
    {"key": "accounts", "title": "Paper accounts and risk limits", "kind": "note", "where": "Live/Paper Accounts", "sources": "alpaca, repo", "pr": None, "marker": None},
    {"key": "galaxy", "title": "Vault Galaxy home and Bot notes", "kind": "plugin", "where": "Bot/00 - Bot Dashboard", "sources": "repo", "pr": None, "marker": None},
    {"key": "loop", "title": "Research loop dashboard", "kind": "html", "where": "Bot/Research Loop/Research Loop Dashboard.html", "sources": "repo", "pr": None, "marker": "Research Loop/Research Loop Dashboard.html"},
    {"key": "strategies", "title": "Strategy pages", "kind": "note", "where": "Bot/Company/Learning/Strategies", "sources": "repo", "pr": 61, "marker": "state/risk/scorecard.json"},
    {"key": "scorecard", "title": "Risk scorecard", "kind": "note", "where": "Bot/Company/Learning/Strategies", "sources": "repo", "pr": 61, "marker": "state/risk/scorecard.json"},
    {"key": "desk", "title": "Desk view", "kind": "html", "where": "Bot/Desk/Trading Desk.html", "sources": "repo", "pr": 59, "marker": "Desk/Trading Desk.html"},
    {"key": "briefing", "title": "Pre-market briefing", "kind": "panel", "where": "vault-kit/home/premarket-panel.js", "sources": "repo", "pr": 58, "marker": ".github/workflows/premarket.yml"},
    {"key": "golive", "title": "Go-live checklist", "kind": "html", "where": "Bot/Go-Live/Go-Live Check.html", "sources": "repo", "pr": 57, "marker": "Go-Live/Go-Live Check.html"},
    {"key": "locked", "title": "Locked limits", "kind": "note", "where": "Bot/Risk Lock/00 - Risk Lock", "sources": "repo", "pr": 63, "marker": "Risk Lock/00 - Risk Lock.md"},
    {"key": "versions", "title": "Version history", "kind": "note", "where": "Bot/Research Loop/Version History", "sources": "repo", "pr": 60, "marker": "Research Loop/Version History.md"},
    {"key": "overfit", "title": "Overfitting check", "kind": "note", "where": "Bot/Research Loop/Overfitting Check", "sources": "repo", "pr": 68, "marker": "Research Loop/Overfitting Check.md"},
    {"key": "lessons", "title": "Trade lessons", "kind": "note", "where": "Bot/Trade Lessons/00 - Trade Lessons", "sources": "repo", "pr": 62, "marker": "Trade Lessons/00 - Trade Lessons.md"},
    {"key": "regimes", "title": "Market regimes", "kind": "note", "where": "Bot/Research Loop/Market Regimes", "sources": "repo", "pr": 64, "marker": "state/regime/today.json"},
    {"key": "backlog", "title": "Backlog", "kind": "note", "where": "Backlog/00 - Backlog", "sources": "repo", "pr": 70, "marker": "Backlog/00 - Backlog.md"},
]


# ------------------------------------------------------------------------------------------------ small helpers
def write_if_changed(path: Path, text: str | bytes) -> bool:
    """Rewrite the file in place (same file, so Obsidian keeps the tab and reloads it) only if it changed."""
    data = text.encode("utf-8") if isinstance(text, str) else text
    try:
        if path.read_bytes() == data:
            return False
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def _y(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(round(v, 6)) if isinstance(v, float) else str(v)
    if isinstance(v, list):
        return "\n" + "".join(f"  - {_y(x)}\n" for x in v).rstrip("\n")
    return json.dumps(str(v), ensure_ascii=False)


def front(props: dict) -> str:
    return "---\n" + "".join(f"{k}: {_y(v)}\n" for k, v in props.items()) + "---\n"


def ct(ms_or_iso) -> str | None:
    """Chicago time, ISO without the offset noise, for properties."""
    if ms_or_iso is None:
        return None
    d = datetime.fromtimestamp(ms_or_iso / 1000, CT) if isinstance(ms_or_iso, (int, float)) else datetime.fromisoformat(str(ms_or_iso).replace("Z", "+00:00")).astimezone(CT)
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def safe_name(s: str) -> str:
    return re.sub(r"[\\/:*?\"<>|#^\[\]]", "-", s).strip() or "unnamed"


def _gen(path: Path) -> bool:
    try:
        head = path.read_text(errors="replace")[:600]
    except OSError:
        return False
    return "generated_by:" in head and "tools/live" in head


def _sync_folder(folder: Path, want: dict[str, str]) -> int:
    """Write every {name: text} and delete generated notes in `folder` that are no longer wanted."""
    n = 0
    for name, text in want.items():
        n += write_if_changed(folder / name, text)
    if folder.is_dir():
        for p in folder.glob("*.md"):
            if p.name not in want and _gen(p):
                p.unlink()
                n += 1
    return n


# ------------------------------------------------------------------------------------------------ paper accounts
def _pct(x):
    return None if x is None else round(x * 100, 3)


def accounts(vault: Path, alpaca: dict, limits: dict, now_ms: int) -> int:
    """Live/Paper Accounts.md (properties per account), Live/Positions/*.md, Live/Orders/*.md, Live/Risk Limits/*.md.
    A figure that could not be read is left empty (null), never 0."""
    root = vault / LIVE
    accts = (alpaca or {}).get("accounts") or {}
    props = {"categories": ["[[Bot docs]]"], "type": "live-accounts", "generated_by": MARK}
    pos_notes, ord_notes, lim_notes = {}, {}, {}
    rows = []
    for key in ("long-term", "day-trader"):
        a = accts.get(key) or {}
        snap = a.get("data") or {}
        acc = snap.get("account") or {}
        p = key.replace("-", "_")
        props[f"{p}_equity"] = acc.get("equity")
        props[f"{p}_day_pl"] = acc.get("day_pl")
        props[f"{p}_day_pl_pct"] = _pct(acc.get("day_pl_pct"))
        props[f"{p}_cash"] = acc.get("cash")
        props[f"{p}_positions"] = len(snap.get("positions") or []) if snap else None
        props[f"{p}_read_at"] = ct(a.get("last_ok_ms"))
        props[f"{p}_status"] = "live" if a.get("ok") else ("stale" if snap else "no data")
        rows.append((a.get("title") or key, a))
        eq = acc.get("equity")
        for pos in snap.get("positions") or []:
            sym = pos.get("symbol")
            mv = pos.get("market_value")
            pos_notes[safe_name(f"{a.get('title') or key} - {sym}") + ".md"] = front({
                "categories": ["[[Trades]]"], "type": "live-position", "generated_by": MARK, "account": a.get("title") or key,
                "symbol": sym, "side": pos.get("side"), "qty": pos.get("qty"), "avg_entry": pos.get("avg_entry_price"),
                "price": pos.get("current_price"), "market_value": mv, "unrealized_pl": pos.get("unrealized_pl"),
                "unrealized_pl_pct": _pct(pos.get("unrealized_plpc")), "day_pl": pos.get("unrealized_intraday_pl"),
                "weight_pct": None if not eq or mv is None else round(abs(mv) / eq * 100, 2),
                "read_at": ct(a.get("last_ok_ms")),
            }) + f"\nPosition in the {a.get('title') or key} paper account, as Alpaca reported it. See [[Live/Paper Accounts]].\n"
        for o in snap.get("orders") or []:
            stamp = (o.get("submitted_at") or "")[:19].replace(":", "").replace("-", "")
            ord_notes[safe_name(f"{a.get('title') or key} - {stamp} {o.get('symbol')} {o.get('side')}") + ".md"] = front({
                "categories": ["[[Trades]]"], "type": "live-order", "generated_by": MARK, "account": a.get("title") or key,
                "symbol": o.get("symbol"), "side": o.get("side"), "qty": o.get("qty"), "filled_qty": o.get("filled_qty"),
                "order_type": o.get("type"), "status": o.get("status"), "limit_price": o.get("limit_price"),
                "stop_price": o.get("stop_price"), "filled_avg_price": o.get("filled_avg_price"),
                "submitted": ct(o.get("submitted_at")), "filled": ct(o.get("filled_at")),
            }) + f"\nOrder on the {a.get('title') or key} paper account (read only). See [[Live/Paper Accounts]].\n"
    # risk limits: as sealed in the repo, beside what the long-term account holds now
    lt = ((accts.get("long-term") or {}).get("data") or {})
    eq = (lt.get("account") or {}).get("equity")
    largest = max((abs(p.get("market_value") or 0) for p in lt.get("positions") or []), default=None)
    gross = sum(abs(p.get("market_value") or 0) for p in lt.get("positions") or []) if lt else None
    now_vals = {"max_single_asset": None if not eq or largest is None else round(largest / eq, 4),
                "max_gross_exposure": None if not eq or gross is None else round(gross / eq, 4)}
    for k, v in (limits or {}).get("limits", {}).items():
        cur = now_vals.get(k)
        state = None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and cur is not None:
            state = "within" if cur <= v else "over"
        lim_notes[safe_name(k) + ".md"] = front({
            "categories": ["[[Bot docs]]"], "type": "live-limit", "generated_by": MARK, "limit": k, "value": v,
            "now": cur, "state": state, "source": "02 - Risk Limits.md @ " + str((limits or {}).get("commit") or "?")[:7],
        }) + "\nRead only. Limits are sealed in the repo; this note only shows them.\n"
    body = (front(props) + "\n# Paper accounts\n\n" + BLOCK.format(src="alpaca") +
            "\n> [!info] Paper accounts only, read only\n> Read from Alpaca's paper API every 60 seconds while the US market is open and every 5 minutes otherwise. "
            "This page never places, changes or cancels an order. A figure that could not be read is left empty, never shown as 0.\n\n")
    for title, a in rows:
        if not a.get("ok") and not a.get("data"):
            body += f"- **{title}**: no data. {a.get('error') or 'not read yet'}\n"
        elif not a.get("ok"):
            body += f"- **{title}**: STALE, showing the copy read at {ct(a.get('last_ok_ms'))} (Chicago). Last error: {a.get('error')}\n"
    body += ("\n## Positions\n\n![[Live/Live Positions.base]]\n\n## Orders today and open orders\n\n![[Live/Live Orders.base]]\n\n"
             "## Risk limits (read only)\n\n![[Live/Live Risk Limits.base]]\n")
    n = write_if_changed(root / "Paper Accounts.md", body)
    n += _sync_folder(root / "Positions", pos_notes)
    n += _sync_folder(root / "Orders", ord_notes)
    n += _sync_folder(root / "Risk Limits", lim_notes)
    return n


# ------------------------------------------------------------------------------------------------ tabs and hub
def tab_states(repo: Path) -> list[dict]:
    out = []
    for t in TABS:
        live = t["marker"] is None or (repo / t["marker"]).exists()
        out.append({**t, "state": "live" if live else "waiting", "waits_on": None if live else f"PR {t['pr']} merge"})
    return out


def tabs(vault: Path, states: list[dict]) -> int:
    want = {}
    for t in states:
        link = t["where"] if t["kind"] != "panel" else None
        want[safe_name(t["title"]) + ".md"] = front({
            "categories": ["[[Bot docs]]"], "type": "live-tab", "generated_by": MARK, "tab": t["title"], "kind": t["kind"],
            "sources": t["sources"], "state": t["state"], "waits_on": t["waits_on"],
            "pr": t["pr"], "open": f"[[{link}]]" if link else t["where"],
        }) + f"\n{t['title']}: {'updates on its own' if t['state'] == 'live' else 'lights up by itself once ' + t['waits_on'] + 's'}.\n"
    return _sync_folder(vault / LIVE / "Tabs", want)


HUB = """# Live data

```fb-live
sources: alpaca, repo, github
```

Every tab in this vault is fed by one updater on this Mac (`com.financialbrain.live`, a launchd agent that starts at
login). It reads the Alpaca **paper** accounts every 60 seconds while the US market is open, and GitHub (Actions runs
and the repo) every 5 minutes. It only reads: it never places, changes or cancels an order and never changes a
strategy or a risk limit. If a source fails it keeps the last good data, marks it stale and logs the error.

The dot on each tab: **green** fresh; **amber** older than 5 minutes in market hours (or a source is stale, with the
reason); **red** the updater has stopped, with the reason.

- Stop it: `launchctl bootout gui/$(id -u)/com.financialbrain.live`
- Start it again: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.financialbrain.live.plist`
- Log: `~/Library/Application Support/FinancialBrain/live/logs/updater.log`

## Tabs

![[Live/Live Tabs.base]]

[[Live/Paper Accounts]] · code and tests: `tools/live/` in the repo.
"""

BASES = {
    "Live Tabs.base": """filters:
  and:
    - 'file.inFolder("Live/Tabs")'
    - 'type == "live-tab"'
properties:
  note.tab:
    displayName: "Tab"
  note.state:
    displayName: "State"
  note.waits_on:
    displayName: "Waits on"
  note.sources:
    displayName: "Reads"
  note.open:
    displayName: "Open"
views:
  - type: table
    name: Tabs
    order:
      - tab
      - state
      - waits_on
      - sources
      - open
    sort:
      - property: state
        direction: ASC
      - property: tab
        direction: ASC
""",
    "Live Positions.base": """filters:
  and:
    - 'file.inFolder("Live/Positions")'
    - 'type == "live-position"'
properties:
  note.unrealized_pl:
    displayName: "Unrealised P&L ($)"
  note.unrealized_pl_pct:
    displayName: "Unrealised (%)"
  note.day_pl:
    displayName: "Today ($)"
  note.weight_pct:
    displayName: "Weight (%)"
  note.read_at:
    displayName: "Read (Chicago)"
views:
  - type: table
    name: Positions
    groupBy:
      property: account
      direction: ASC
    order:
      - symbol
      - side
      - qty
      - avg_entry
      - price
      - market_value
      - unrealized_pl
      - unrealized_pl_pct
      - day_pl
      - weight_pct
      - read_at
    sort:
      - property: market_value
        direction: DESC
""",
    "Live Orders.base": """filters:
  and:
    - 'file.inFolder("Live/Orders")'
    - 'type == "live-order"'
views:
  - type: table
    name: Orders
    groupBy:
      property: account
      direction: ASC
    order:
      - submitted
      - symbol
      - side
      - qty
      - filled_qty
      - order_type
      - status
      - limit_price
      - filled_avg_price
      - filled
    sort:
      - property: submitted
        direction: DESC
""",
    "Live Risk Limits.base": """filters:
  and:
    - 'file.inFolder("Live/Risk Limits")'
    - 'type == "live-limit"'
properties:
  note.now:
    displayName: "Now (long-term account)"
views:
  - type: table
    name: Risk limits
    order:
      - limit
      - value
      - now
      - state
      - source
    sort:
      - property: limit
        direction: ASC
""",
}


def hub(vault: Path) -> int:
    n = write_if_changed(vault / LIVE / "Live Data.md",
                         front({"categories": ["[[Bot docs]]"], "type": "live-hub", "generated_by": MARK}) + "\n" + HUB)
    for name, text in BASES.items():
        n += write_if_changed(vault / LIVE / name, text)
    return n


# ------------------------------------------------------------------------------------------------ dashboard mirror
def _h(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def with_block(md: str, src: str = "repo") -> str:
    """The repo note with the live status line under its front matter."""
    m = re.match(r"^---\n.*?\n---\n", md, re.S)
    cut = m.end() if m else 0
    return md[:cut] + "\n" + BLOCK.format(src=src) + md[cut:]


def mirror(repo: Path, out: Path) -> dict:
    """Copy MIRROR_FOLDERS from the repo copy into <out>/Bot/<folder>/ (notes get the live status line).
    Files of those folders that left the repo are removed from <out>. Returns {'changed': [...], 'removed': [...]}."""
    res = {"changed": [], "removed": []}
    seen = set()
    for folder in MIRROR_FOLDERS:
        base = repo / folder
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in MIRROR_EXT or p.stat().st_size > MIRROR_MAX:
                continue
            rel = p.relative_to(repo).as_posix()
            seen.add(rel)
            data = p.read_bytes()
            if p.suffix.lower() == ".md":
                data = with_block(data.decode("utf-8", "replace")).encode("utf-8")
            if write_if_changed(out / "Bot" / rel, data):
                res["changed"].append(rel)
    bot = out / "Bot"
    if bot.is_dir():
        for p in sorted(bot.rglob("*")):
            if p.is_file() and p.relative_to(bot).as_posix() not in seen:
                p.unlink()
                res["removed"].append(p.relative_to(bot).as_posix())
    return res


def manifest(out: Path) -> dict:
    """{vault-relative path: sha1} of every file the updater wants in the vault. The Obsidian host applies it."""
    files = {}
    if out.is_dir():
        for p in sorted(out.rglob("*")):
            if p.is_file() and not p.name.endswith(".tmp"):
                files[p.relative_to(out).as_posix()] = _h(p.read_bytes())
    return files
