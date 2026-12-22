"""front_page.py - the one page to open first, and a warning on every page whose numbers have gone old.

    python -m tools.front_page          write "00 - Start Here.md"; at night also refresh the warnings on the other pages
    python -m tools.front_page --print  print the front page and write nothing

Owner's request, 22 Dec 2026: the main dashboard still showed a last run of 8 Dec and nothing said it was old. A page
that is only written when a bot runs cannot say that the bot stopped, so this job, which runs on its own, says it.

It reads files the bots already wrote. It never calls the broker, never trades and changes no rule, limit or stop.
The warnings go into pages other jobs own, so they are only written while those jobs are quiet (see `quiet`): a push
to the same file during the daily run would make that run's save fail.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.golive import core as C  # noqa: E402
from tools.golive import dashboard as GD  # noqa: E402

NY, CHICAGO = ZoneInfo("America/New_York"), ZoneInfo("America/Chicago")
NAME = "00 - Start Here.md"
CLOSED = 18                    # New York hour after which a market day counts as over: the day's jobs are done or have missed it
MARK = "<!-- old-page warning, written by tools/front_page.py -->"
WARNING = re.compile(r"\n" + re.escape(MARK) + r"\n(?:>.*\n)+")

# Pages the bots rewrite every market day. (file, what it is for)
DAILY = [
    ("00 - Bot Dashboard.md", "The long-term bot: what it holds and its last run"),
    ("10 - Live Paper Account.md", "The long-term account as the broker shows it"),
    ("07 - Trade Log.md", "Every trade of the long-term bot"),
    ("12 - Live Day Trading.md", "The day trader's trades"),
    ("23 - Paper Performance.md", "Each account against the stock market"),
    ("19 - Scoreboard.md", "Is each bot doing what its research said it would?"),
    ("16 - Bot Brain.md", "What the day trader has learned"),
    ("28 - Estimated Days.md", "The days the bots missed, estimated"),
    ("Go-Live/00 - Go-Live Check.md", "The checks before any real money"),
    ("Quant Firm/00 - Firm Dashboard.md", "The research firm's daily page"),
    ("Quant Firm/03 - Quarter Scorecard.md", "The research firm's 13-week review"),
    ("Quant Firm/09 - Projections.md", "Where each paper account could be in a year"),
]
FINISHED = [("06 - One-Month Trial.md", "The first month against the S&P 500 (ended 12 Dec 2026)")]
ACCOUNTS = [("long-term", "Long-term bot"), ("day-trader", "Day trader"), ("themes", "Theme baskets")]


def _load(rel: str, root: Path) -> dict:
    try:
        d = json.loads((root / rel).read_text())
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def nice(d: str | None) -> str:
    if not d:
        return "never"
    x = date.fromisoformat(d[:10])
    return f"{x.day} {x:%b %Y}"


# ------------------------------------------------------------------------------------------------ how old is a page?
def last_market_day(now: datetime) -> str:
    """The latest market day that is over (18:00 New York)."""
    ny = now.astimezone(NY)
    d = ny.date() if ny.hour >= CLOSED else ny.date() - timedelta(days=1)
    while not C.is_trading_day(d.isoformat()):
        d -= timedelta(days=1)
    return d.isoformat()


def quiet(now: datetime) -> bool:
    """True while no trading job can be saving a page: nights, weekends and market holidays."""
    ny = now.astimezone(NY)
    return not C.is_trading_day(ny.date().isoformat()) or ny.hour >= CLOSED or ny.hour < 7


def written_on(text: str) -> str | None:
    head = text.split("\n---", 1)[0] if text.startswith("---") else ""
    m = re.search(r"^(?:updated|date): *['\"]?(\d{4}-\d{2}-\d{2})", head, re.M)
    return m.group(1) if m else None


def pages(root: Path, now: datetime) -> list:
    """[{file, what, written, old}] for the daily pages; a page with no date counts as old."""
    due, out = last_market_day(now), []
    for f, what in DAILY:
        p = root / f
        if p.exists():
            w = written_on(p.read_text())
            out.append({"file": f, "what": what, "written": w, "old": not w or w < due})
    return out


def with_warning(text: str, warning: str | None) -> str:
    """`text` with this warning under its title, or with none. Applying it twice changes nothing."""
    text = WARNING.sub("", text)
    if not warning:
        return text
    m = re.search(r"^# .+\n", text, re.M)
    at = m.end() if m else (text.find("\n---\n", 3) + 5 if text.startswith("---") else 0)
    return text[:at] + f"\n{MARK}\n{warning}\n" + text[at:]


def mark_pages(root: Path, now: datetime) -> list:
    """Put the warning on every old page and take it off the others. Returns the files that changed."""
    rows = [(p["file"], f"> [!warning] Out of date. Last written {nice(p['written'])}, so the numbers below are old.\n"
                        "> Today's numbers are in [[00 - Start Here]]." if p["old"] else None) for p in pages(root, now)]
    rows += [(f, "> [!note] Finished. This page is a record and no longer changes.\n> Today's numbers are in [[00 - Start Here]].")
             for f, _ in FINISHED if (root / f).exists()]
    changed = []
    for f, w in rows:
        old = (root / f).read_text()
        new = with_warning(old, w)
        if new != old:
            (root / f).write_text(new)
            changed.append(f)
    return changed


# ------------------------------------------------------------------------------------------------ the front page
def accounts(root: Path) -> list:
    """Each paper account at its latest close, with the fund payouts the paper broker never pays counted in."""
    from bot import distributions as DIST
    real = _load("state/estimates.json", root).get("real") or {}
    rep = _load("state/day_report.json", root)
    led = DIST.load(root / "state" / "distributions.json")
    out = []
    for key, name in ACCOUNTS:
        rows = [(d, float(v)) for d, v in real.get(key) or []]
        r = (rep.get("accounts") or {}).get(key) or {}
        if r.get("equity") and (not rows or rep.get("date", "") > rows[-1][0]):
            rows.append((rep["date"], float(r["equity"])))
        if not rows:
            out.append({"key": key, "name": name, "as_of": None})
            continue
        day, eq = rows[-1]
        owed = DIST.owed(day, led=led) if key == "long-term" else 0.0        # only the long-term account's payouts are recorded
        out.append({"key": key, "name": name, "as_of": day, "broker": eq, "owed": owed, "value": eq + owed,
                    "change": (eq + owed) / 100_000 - 1, "broker_change": eq / 100_000 - 1})
    return out


def note(root: Path, now: datetime) -> str:
    rep, golive = _load("state/day_report.json", root), _load("state/golive/status.json", root)
    acc, pg, due = accounts(root), pages(root, now), last_market_day(now)
    ch = now.astimezone(CHICAGO)
    L = ["---", "type: dashboard", "categories:", '  - "[[Bot docs]]"', f"updated: {ch.date().isoformat()}", "generated: tools/front_page.py",
         "tags:", "  - trading-bot", "---", "", "# 00 - Start Here", "",
         f"The one page to open first. Written {nice(ch.date().isoformat())} at {ch:%-I:%M %p} Chicago time. Paper money only.", ""]

    L += [f"## The latest day: {nice(rep.get('date'))}", ""]
    if rep.get("date") and rep["date"] < due:
        L += [f"> [!warning] There is no report for {nice(due)}, the last market day. This one is older.", ""]
    L += [f"- {x}" for x in rep.get("short") or ["Its summary is in the full report." if rep.get("date") else "No report has been written yet."]]
    if rep.get("date"):
        L += ["", f"The full report: [[Report {rep['date']}]]"]

    L += ["", "## The three paper accounts", "", "Each one started with $100,000.", "",
          "| Account | Worth now | Since it started | On |", "|---|---|---|---|"]
    for a in acc:
        L.append(f"| {a['name']} | **${a['value']:,.0f}** | **{a['change']:+.1%}** | {nice(a['as_of'])} |" if a["as_of"]
                 else f"| {a['name']} | not known | not known | |")
    lt = acc[0]
    if lt.get("owed"):
        upto = _load("state/distributions.json", root).get("updated")
        L += ["", f"The long-term bot's figure counts ${lt['owed']:,.0f} of fund payouts. The paper broker doesn't pay them, but a real one would. "
              f"Without them the broker shows ${lt['broker']:,.0f}, or {lt['broker_change']:+.1%}. The loss limits use that lower figure."
              + (f" Payouts after {nice(upto)} are added the next time the bot runs." if upto and upto < lt["as_of"] else "")]
    L += ["", "Payouts on the theme baskets aren't recorded, so their real result is slightly better than shown."]

    L += ["", "## Real money", "", GD.quarter_line(golive), "", "The details: [[00 - Go-Live Check]]"]

    old = [p for p in pg if p["old"]]
    L += ["", "## Which pages are up to date", "",
          f"{len(pg) - len(old)} of {len(pg)} daily pages are up to date." + (" The old ones carry a warning at the top." if old else ""), "",
          "| Page | What it's for | Last written |", "|---|---|---|"]
    L += [f"| [[{p['file'][:-3].split('/')[-1]}]] | {p['what']} | {'⚠️ ' if p['old'] else ''}{nice(p['written'])} |" for p in pg]
    L += ["", "Finished: " + ", ".join(f"[[{f[:-3]}]]" for f, _ in FINISHED) + ". It no longer changes.", "",
          "How the bots run: [[04 - How to Run It]] · Their rules: [[01 - How the Bot Works]] · Their limits: [[02 - Risk Limits]]", ""]
    return "\n".join(L)


def _facts(text: str) -> str:
    """The page without the time it was written (the date still counts)."""
    return re.sub(r"(Written \d+ \w+ \d{4}) at [\d:]+ [AP]M", r"\1", text)


def main(argv, now: datetime | None = None, root: Path = ROOT) -> int:
    now = now or datetime.now(timezone.utc)
    text = note(root, now)
    if "--print" in argv:
        print(text)
        return 0
    p = root / NAME
    if p.exists() and _facts(p.read_text()) == _facts(text):       # many starts a day: nothing new, nothing to save
        print(f"{NAME}: nothing new since it was written")
    else:
        p.write_text(text)
        print(f"wrote {NAME}")
    if quiet(now):
        print("warnings changed on:", ", ".join(mark_pages(root, now)) or "no page")
    else:
        print("market hours: the other pages were left alone")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
