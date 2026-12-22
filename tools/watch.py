"""watch.py - the bots' working day between the fixed jobs (owner's hours, 21 Dec 2026: 7:30 AM to 5 PM Chicago).

    python -m tools.watch            check every 15 minutes until 18:00 New York (or this job's time is up)
    python -m tools.watch once       one check, printed, nothing saved or started

Each check reads the three paper accounts, SPY and QQQ, the news on what the bots hold, and the bots' own stops. It
notes what is off: a loss close to a limit, a day trade without a stop order, a position left after the close, a session
that has not run. Between checks it starts the news reader and the idea scan, at the times in STARTS.

It cannot trade: the broker is read through bot/reality/brokers.py, which only sends GET requests, and the only jobs it
starts are the two research jobs in STARTS. It changes no rule, limit or stop. The repository is public, so it saves
percentages, symbols and counts, never an account's value.

    state/watch/DATE.json      the day's checks (tools/day_report.py sums them up for the owner)
    state/last_worked.json     when each bot and research job last did something, for the pages that show it
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import daily_start as DS  # noqa: E402
from tools import day_report as R  # noqa: E402

NY, CHICAGO = R.NY, R.CHICAGO
EVERY = 15                       # minutes between checks
LONGEST = 325                    # minutes one GitHub job may watch; the next start takes over
END = (18, 0)                    # New York; 5 PM Chicago
# (Chicago time, workflow file, its input): research only. "scan" is the news reader without its alert e-mails.
STARTS = (("10:00", "news.yml", "command=scan"), ("11:00", "opportunity.yml", "args=scan --universe index:sp500 --horizon swing"),
          ("12:00", "news.yml", "command=scan"), ("13:00", "opportunity.yml", "args=scan --universe index:sp500 --horizon swing"),
          ("14:00", "news.yml", "command=scan"), ("16:00", "news.yml", "command=scan"))
NAMES = {"long-term": "Long-term bot", "day-trader": "Day trader", "themes": "Theme baskets"}
NEAR = 0.75                      # say so once three quarters of a loss limit is used
BIG_MOVE = 0.07


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stops(orders: list) -> set:
    """Symbols with a working stop order, including the stop leg of a filled bracket."""
    live = ("new", "held", "accepted", "pending_new", "partially_filled")
    return {x.get("symbol") for o in orders for x in [o] + (o.get("legs") or [])
            if x.get("type") in ("stop", "stop_limit") and x.get("status") in live}


def limits_near(name: str, equity: float, change, root: Path) -> list:
    """How close an account is to the limits that would stop it. The limits themselves are only read."""
    from bot import risk_lock as RL
    lim, out = RL.LIMITS, []
    if name == "day-trader":
        d = R._load("state/daytrade_live.json", root)
        peak = max([float(d.get("start_equity") or 0)] + [float(x["equity"]) for x in d.get("days") or []] + [equity])
        if change is not None and -change >= NEAR * lim["MAX_DAILY_LOSS"]:
            out.append(f"The day trader is down {-change:.1%} today; it stops itself at {lim['MAX_DAILY_LOSS']:.0%}")
        if 1 - equity / peak >= NEAR * lim["MAX_DRAWDOWN"]:
            out.append(f"The day trader is {1 - equity / peak:.1%} below its best; it stops itself at {lim['MAX_DRAWDOWN']:.0%}")
    if name == "long-term":
        rows = [x.split(",") for x in (root / "state/equity.csv").read_text().splitlines()[1:]] if (root / "state/equity.csv").exists() else []
        peak = max([float(x[1]) for x in rows if len(x) > 1 and x[1]] + [equity])
        if 1 - equity / peak >= NEAR * lim["MAX_DRAWDOWN_HALT_LONG_TERM"]:
            out.append(f"The long-term bot is {1 - equity / peak:.1%} below its best; it stops itself at {lim['MAX_DRAWDOWN_HALT_LONG_TERM']:.0%}")
    return out


def account(name: str, api, now: datetime, root: Path) -> tuple:
    """(what to save about one account, flags)."""
    from bot.reality import brokers as BR
    ny = now.astimezone(NY)
    a = api.account_summary()
    pos = api.get(BR.PAPER, "/v2/positions") or []
    after = _iso(now - timedelta(days=4))
    orders = api.get(BR.PAPER, "/v2/orders", {"status": "all", "nested": "true", "limit": 200, "after": after}) or []
    eq, last = float(a["equity"]), float(a["last_equity"] or 0)
    change = eq / last - 1 if last else None
    moves = sorted(((p["symbol"], float(p.get("change_today") or 0)) for p in pos), key=lambda x: -abs(x[1]))
    filled = [x.get("filled_at") for o in orders for x in [o] + (o.get("legs") or []) if x.get("filled_at")]
    row = {"change": None if change is None else round(change, 4), "holdings": len(pos),
           "open_orders": sum(1 for o in orders if o.get("status") in ("new", "accepted", "pending_new", "partially_filled")),
           "trades_today": sum(1 for t in filled if R.ny_day(t[:19] + "Z") == ny.date().isoformat()),
           "last_trade": max(filled)[:19] + "Z" if filled else None,
           "moves": [[s, round(m, 4)] for s, m in moves[:3]]}
    flags = limits_near(name, eq, change, root)
    if name == "day-trader" and pos:
        held = {p["symbol"] for p in pos}
        if ny.strftime("%H:%M") >= "15:58":
            flags.append(f"The day trader still holds {', '.join(sorted(held))} after its 15:55 New York close")
        elif held - _stops(orders):
            flags.append(f"The day trader holds {', '.join(sorted(held - _stops(orders)))} without a stop order")
    if name == "themes":
        flags += [f"{s} in the theme baskets moved {m:+.0%} today" for s, m in moves if abs(m) >= BIG_MOVE][:5]
    return row, flags, sorted(p["symbol"] for p in pos)


def late_jobs(now: datetime, root: Path) -> list:
    """Sessions whose latest start has passed without a record."""
    ny = now.astimezone(NY)
    day, out = ny.date().isoformat(), []
    for slot, text in (("morning", "The day trader's morning session did not run"), ("trade", "The long-term bot has not run today"),
                       ("themes", "The theme baskets have not run today")):
        _, why = DS.plan(now, slot, root, 40)
        if why and "too late" in why and not DS.already_ran(day, root, slot):
            out.append(text)
    return out


def moved_tickers() -> list:
    """Companies whose SEC number changed under the bots (tools/fb66/contracts.py): set aside, nothing stops."""
    try:
        from tools.fb66 import contracts
        return [f"{t} looks like it moved to a new company number, so the research sets it aside until that is confirmed"
                for t in contracts.check_all(save=False, per_source=60)["set_aside"]]
    except Exception as e:  # noqa: BLE001 - a problem here belongs to the Checks run, not to the watch
        return [f"The company-number check could not run ({type(e).__name__})"]


def check(now: datetime, clients: dict, root: Path = ROOT, since: datetime | None = None) -> dict:
    from bot.reality import brokers as BR
    row, flags, held = {"at": _iso(now), "accounts": {}, "market": {}}, [], set()
    for name, api in clients.items():
        try:
            row["accounts"][name], f, syms = account(name, api, now, root)
            flags += f
            held |= set(syms)
        except Exception as e:  # noqa: BLE001 - one unread account must not stop the watch
            flags.append(f"I couldn't read {R.SOURCES[name]}'s account ({type(e).__name__})")
    flags += [f"I have no working keys for {v}" for k, v in R.SOURCES.items() if k not in clients]
    for api in clients.values():
        try:
            snap = api.get(BR.DATA, "/v2/stocks/snapshots", {"symbols": "SPY,QQQ", "feed": "iex"})
            for s in ("SPY", "QQQ"):
                if R.ny_day(snap[s]["dailyBar"]["t"]) == now.astimezone(NY).date().isoformat():
                    row["market"][s] = round(snap[s]["latestTrade"]["p"] / snap[s]["prevDailyBar"]["c"] - 1, 4)
            news = api.get(BR.DATA, "/v1beta1/news", {"symbols": ",".join(sorted(held)[:60]), "limit": 50, "include_content": "false",
                                                      "start": _iso(since or now - timedelta(minutes=EVERY))}) if held else {}
            hits = [s for n in (news or {}).get("news") or [] for s in set(n.get("symbols") or []) & held]
            row["news"] = {s: hits.count(s) for s in sorted(set(hits), key=lambda s: (-hits.count(s), s))[:8]}
            break
        except Exception:  # noqa: BLE001 - the next account's key is tried
            continue
    flags += R.needs_owner(late_jobs(now, root), root, [])
    row["flags"] = list(dict.fromkeys(flags))
    return row


# ------------------------------------------------------------------------------------------------ the two files
def add(row: dict, day: str, root: Path = ROOT) -> dict:
    p = root / "state/watch" / f"{day}.json"
    d = R._load(f"state/watch/{day}.json", root) or {"date": day, "checks": []}
    d["checks"] = (d["checks"] + [row])[-80:]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=0))
    return d


def last_worked(row: dict, root: Path = ROOT) -> dict:
    """When each bot and research job last did something, from this check and the jobs' own records."""
    old = R._load("state/last_worked.json", root)
    bots = dict(old.get("bots") or {})
    for name, a in row["accounts"].items():
        what = f"Checked its {a['holdings']} holding{'s' * (a['holdings'] != 1)}" if a["holdings"] else "Checked its account: nothing held"
        bots[name] = {"name": NAMES[name], "last_worked": row["at"], "what": what, "last_trade": a["last_trade"] or (bots.get(name) or {}).get("last_trade")}
    news, scans = R._load("state/news/status.json", root), R._lines("state/learn/opportunities.jsonl", root, 400)
    seen = {"news": ("News reader", news.get("last_refresh"), "Read the news"),
            "opportunity": ("Idea scanner", max([r.get("recorded_at") or "" for r in scans if r.get("kind") == "scan"] or [""]), "Scanned prices for ideas"),
            "premarket": ("Morning briefing", R._load("state/premarket/latest.json", root).get("generated"), "Wrote the market briefing"),
            "report": ("Daily report", R._load("state/day_report.json", root).get("generated"), "Reviewed the day and wrote the report")}
    for k, (name, at, what) in seen.items():
        if at:
            try:
                bots[k] = {"name": name, "last_worked": _iso(datetime.fromisoformat(str(at).replace("Z", "+00:00"))), "what": what}
            except ValueError:
                pass
    out = {"updated": row["at"], "hours": {"days": "market days", "start": "07:30", "end": "17:00", "time_zone": "America/Chicago"},
           "check_every_minutes": EVERY, "flags": row["flags"], "bots": bots}
    (root / "state/last_worked.json").write_text(json.dumps(out, indent=1))
    return out


def due(now: datetime, done: set) -> list:
    """The research jobs whose time came in the last 45 minutes and that this watch has not started."""
    ch = now.astimezone(CHICAGO)
    out = []
    for hm, wf, arg in STARTS:
        t = ch.replace(hour=int(hm[:2]), minute=int(hm[3:]), second=0, microsecond=0)
        if t <= ch < t + timedelta(minutes=45) and hm not in done:
            out.append((hm, wf, arg))
    return out


def start_job(wf: str, arg: str) -> bool:
    return subprocess.run(["gh", "workflow", "run", wf, "--ref", "main", "-f", arg], cwd=ROOT, timeout=60).returncode == 0


def newest() -> None:
    """The bots' records change during the day, so each check reads the newest ones."""
    subprocess.run(["git", "pull", "-q", "--rebase", "--autostash"], cwd=ROOT, timeout=120, check=False)


def save(now: datetime, day: str) -> bool:
    """A lost save is tried again with the next check's; the last one of a job must succeed (see run)."""
    return subprocess.run(["bash", "tools/save.sh", f"Watch {now.astimezone(CHICAGO):%Y-%m-%d %H:%M} Chicago", f"state/watch/{day}.json",
                           "state/last_worked.json"], cwd=ROOT, timeout=300).returncode == 0


def run(clients=None, clock=lambda: datetime.now(timezone.utc), sleep=time.sleep, root: Path = ROOT, pull=newest, push=save, starter=start_job, once=moved_tickers) -> int:
    begin, clients = clock(), R.clients() if clients is None else clients
    day = begin.astimezone(NY).date().isoformat()
    if DS.close_time(day, root) is None or not clients:
        print("Nothing to watch:", "the market is shut today" if clients else "no working keys")
        return 0 if clients else 1
    stop = min(begin + timedelta(minutes=LONGEST), begin.astimezone(NY).replace(hour=END[0], minute=END[1], second=0, microsecond=0))
    pull()
    prev = (R._load(f"state/watch/{day}.json", root).get("checks") or [{}])[-1]
    done, saved = set(prev.get("started_today") or []), True
    since = datetime.fromisoformat(prev["at"].replace("Z", "+00:00")) if prev.get("at") else None
    extra = once()
    while True:
        now = clock()
        row = check(now, clients, root, since)
        row["flags"], extra = row["flags"] + extra, []
        for hm, wf, arg in due(now, done):
            if starter(wf, arg):
                done.add(hm)
        row["started_today"] = sorted(done)
        add(row, day, root)
        last_worked(row, root)
        print(f"{now.astimezone(CHICAGO):%H:%M} Chicago: {len(row['accounts'])} accounts read; " + ("; ".join(row["flags"]) or "nothing off"), flush=True)
        saved, since = push(now, day), now
        nxt = now + timedelta(minutes=EVERY - now.minute % EVERY, seconds=-now.second)
        if nxt > stop:
            return 0 if saved else 1
        sleep(max(1, (nxt - clock()).total_seconds()))
        pull()


# ------------------------------------------------------------------------------------------------ for the day's report
def summary(day: str, root: Path = ROOT) -> list:
    """Plain lines for the owner's report: how much of the day was watched, and what stood out."""
    c = R._load(f"state/watch/{day}.json", root).get("checks") or []
    if not c:
        return ["No checks ran through the day: GitHub started none in time"]
    t = [datetime.fromisoformat(x["at"].replace("Z", "+00:00")).astimezone(CHICAGO) for x in c]
    gaps = [(b - a, a, b) for a, b in zip(t, t[1:]) if b - a > timedelta(minutes=2 * EVERY + 5)]
    out = [f"Checked the accounts, prices, news and limits {len(c)} time{'s' * (len(c) != 1)} from {t[0]:%-I:%M %p} to {t[-1]:%-I:%M %p}"
           + (", with a break from " + " and from ".join(f"{a:%-I:%M} to {b:%-I:%M %p}" for _, a, b in gaps[:3]) if gaps else "")]
    first = {}
    for x, at in zip(c, t):
        for f in x.get("flags") or []:
            first.setdefault(re.sub(r"[\d.%+-]+", "", f), (at, f))          # the same flag with a new figure is said once
    out += [f"{at:%-I:%M %p}: {f}" for at, f in list(first.values())[:6]]
    return out


def main(argv) -> int:
    if argv[:1] == ["once"]:
        print(json.dumps(check(datetime.now(timezone.utc), R.clients()), indent=1))
        return 0
    return run()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
