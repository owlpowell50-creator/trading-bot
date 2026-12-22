"""day_report.py - the owner's report after the close (his request, 21 Dec 2026): what the bots researched, what they
traded and why, the result against the S&P 500, what was learned and what needs him. Plain words, one page.

    python -m tools.day_report [YYYY-MM-DD]

It opens with three plain lines (his request, 22 Dec 2026): did it run, what changed, what needs you. The rest is detail.

Reads the repo's records and the paper accounts (GET requests only, bot/reality/brokers.py). Never trades and never
changes a rule, a limit or a stop: a lesson here is a record, and an idea still goes through the evidence pipeline
(PLAYBOOK sections 29 and 36). Writes state/day_report.json (`date`, `text`: the message for the owner, `short`: its three
opening lines, which "00 - Start Here" repeats) and the note Daily Reports/Report <date>.md.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
NY, CHICAGO = ZoneInfo("America/New_York"), ZoneInfo("America/Chicago")
SOURCES = {"long-term": "the long-term bot", "day-trader": "the day trader", "themes": "the theme baskets"}
PLAIN = {"US": "US stocks", "INTL": "foreign stocks", "BONDS": "7-10 year Treasuries", "LONGBONDS": "20+ year Treasuries",
         "REIT": "real estate", "GOLD": "gold", "COMMOD": "commodities", "CASH": "Treasury bills"}


def _load(rel: str, root: Path):
    try:
        return json.loads((root / rel).read_text())
    except Exception:  # noqa: BLE001
        return {}


def _lines(rel: str, root: Path, last: int = 3000) -> list:
    try:
        rows = (root / rel).read_text().splitlines()[-last:]
    except OSError:
        return []
    out = []
    for x in rows:
        try:
            out.append(json.loads(x))
        except ValueError:
            pass
    return out


def ny_day(ts) -> str | None:
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone(NY).date().isoformat()
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------------ the accounts
def clients(env=None) -> dict:
    """{account: read-only client}. The theme keys go in under the long-term names of a private environment, so the
    shared list of accounts (and everything that loops over it) stays as it is."""
    from bot.reality import brokers as BR
    env = os.environ if env is None else env
    themes = {"APCA_API_KEY_ID": env.get("THEMES_APCA_KEY_ID", ""), "APCA_API_SECRET_KEY": env.get("THEMES_APCA_SECRET_KEY", "")}
    out = {}
    for name, acct, e in (("long-term", "long-term", env), ("day-trader", "day-trader", env), ("themes", "long-term", themes)):
        try:
            out[name] = BR.ReadOnlyAlpaca(acct, env=e)
        except BR.MissingKeys:
            pass
    return out


def read_accounts(day: str, cl: dict) -> tuple:
    """({account: {change, equity, fills}}, S&P 500 change today, problems)."""
    from bot.reality import brokers as BR
    acc, spx, problems = {}, None, []
    start = datetime.fromisoformat(day).replace(tzinfo=NY).isoformat()
    for name, api in cl.items():
        try:
            a = api.account_summary()
            orders = api.get(BR.PAPER, "/v2/orders", {"status": "all", "limit": 200, "after": start}) or []
            eq, last = float(a["equity"]), float(a["last_equity"])
            fills = [{"symbol": o["symbol"], "side": o["side"], "value": float(o["filled_qty"]) * float(o["filled_avg_price"])}
                     for o in orders if float(o.get("filled_qty") or 0) and o.get("filled_avg_price")]
            acc[name] = {"equity": eq, "change": eq / last - 1 if last else None, "fills": fills,
                         "unfilled": sum(1 for o in orders if not float(o.get("filled_qty") or 0))}
        except Exception as e:  # noqa: BLE001
            problems.append(f"I couldn't read {SOURCES[name]}'s account ({str(e)[:60]})")
        if spx is None:
            try:
                s = api.get(BR.DATA, "/v2/stocks/snapshots", {"symbols": "SPY", "feed": "iex"})["SPY"]
                if ny_day(s["dailyBar"]["t"]) == day:
                    spx = s["dailyBar"]["c"] / s["prevDailyBar"]["c"] - 1
            except Exception:  # noqa: BLE001 - the next account's key is tried; a missing figure is said in the report
                pass
    problems += [f"I have no working keys for {v}" for k, v in SOURCES.items() if k not in cl]
    return acc, spx, problems


# ------------------------------------------------------------------------------------------------ the records
def researched(day: str, root: Path) -> list:
    out = []
    b = _load("state/premarket/latest.json", root)
    if b.get("date") == day:
        at = datetime.fromisoformat(b["generated"]).astimezone(CHICAGO)
        late = "" if at.strftime("%H:%M") < "08:30" else ", after the open"
        out.append(f"Market briefing at {at:%-I:%M %p}{late}: the market was {(b.get('regime') or {}).get('label') or 'not labelled'}, "
                   f"with {_breadth(b)} of the funds and stocks it follows above their 50-day average")
    rows = _lines("state/learn/opportunities.jsonl", root)
    scans = [r for r in rows if r.get("kind") == "scan" and ny_day(r.get("recorded_at")) == day]
    if scans:
        n = sum(int((r["data"].get("counts") or {}).get("screened") or 0) for r in scans)
        setups = [r["data"]["setup"] for r in rows if r.get("kind") == "setup" and ny_day(r.get("recorded_at")) == day and r["data"].get("setup")]
        names = list(dict.fromkeys(f"{s['symbol']} ({s['direction']})" for s in setups))
        out.append(f"{len(scans)} scan{'s' * (len(scans) != 1)} of {n:,} prices for ideas: " + (f"{len(names)} worth following, {', '.join(names[:5])}" if names else "none met the rules"))
    ev = _load("state/news/events.json", root)
    ev = ev.get("events", []) if isinstance(ev, dict) else ev
    ev = list(ev.values()) if isinstance(ev, dict) else ev
    big = [e for e in ev if e.get("materiality") in ("HIGH", "CRITICAL") and ny_day(e.get("first_published")) == day]
    if big:
        out.append(f"{len(big)} important news items for the companies and funds it follows")
    return out


def _breadth(b: dict) -> str:
    x = b.get("headline") or ""
    i = x.find("breadth ")
    return x[i + 8:].split(" ")[0] if i >= 0 else "an unknown share"


def long_term(day: str, root: Path) -> tuple:
    """(why text, problems) of the long-term bot's own run today."""
    r = _load("state/last_run.json", root)
    if r.get("date") != day:
        return None, ["the long-term bot did not run today"]
    sig = r.get("signal") or {}
    top = [PLAIN.get(a, a) for a, w in sorted((r.get("weights_target") or {}).items(), key=lambda x: -x[1]) if w > 0.005]
    why = f"The long-term bot follows its month-end ranking of {sig.get('date')}, which picks {_and(top)}. {plain(r.get('headline'))}"
    return why, [plain(p) for p in r.get("problems") or []]


def plain(text) -> str:
    t = str(text or "").strip()
    if t.startswith("risk officer (FB46 gate) blocked"):
        w = t.split("blocked ", 1)[1].split(" ")
        return f"the risk check refused to {w[0].lower()} {PLAIN.get(w[1], w[1])}: {t.split(': ', 1)[1][:160]}"
    return t.replace("The risk officer (FB46 gate)", "The risk check")


def _and(x: list) -> str:
    return " and ".join([", ".join(x[:-1])] * bool(x[:-1]) + x[-1:])


def learned(day: str, acc: dict, spx, root: Path) -> list:
    out = []
    new = [r for r in _lines("state/learn/lessons.jsonl", root) if ny_day(r.get("recorded_at")) == day]
    rec = [r for r in _lines("state/tradelearn/trades.jsonl", root) if ny_day(r.get("recorded_at")) == day]
    try:
        from bot.lab.note import report_lines
        out += report_lines(day, root)
    except Exception as e:  # noqa: BLE001 - said, not hidden; the rest of the report still goes out
        out.append(f"The learning trades' record could not be read ({type(e).__name__})")
    if new:
        out.append(f"{len(new)} new entries in the lessons record")
    if rec:
        out.append(f"{len(rec)} trades added to the trade record, for Saturday's review of what wins and loses")
    ideas = [p for p in _load("state/tradelearn/status.json", root).get("proposals") or [] if p.get("status") not in ("rejected", "adopted")]
    if ideas:
        out.append(f"{len(ideas)} rule ideas waiting for tests")
    a = acc.get("long-term")
    if a and a.get("change") is not None and spx is not None and abs(a["change"] - spx) >= 0.005:
        side = "behind" if a["change"] < spx else "ahead of"
        out.append(f"The long-term account finished {abs(a['change'] - spx):.1%} {side} the S&P 500: it holds other things than US stocks, so one day says little")
    return out or ["No new lesson today: too little happened to conclude anything"]


def needs_owner(problems: list, root: Path, failed: list) -> list:
    out = list(dict.fromkeys(p[0].upper() + p[1:] for p in problems if p))
    for rel, flag, text in (("state/halt.json", "halted", "The day trader's kill switch is on"), ("state/runs.json", "halted", "The long-term bot is halted by its loss limit"),
                            ("state/fb46/kill.json", "tripped", "The risk check has stopped all trading"), ("state/off_switch.json", "off", "Your off switch is on")):
        if _load(rel, root).get(flag):
            out.append(text)
    if failed:
        out.append(f"Jobs that failed today: {', '.join(failed)}")
    return out


def did_it_run(day: str, root: Path) -> str:
    """Which bots did their job today, from their own records."""
    from tools import daily_start as DS
    ran = {slot: DS.already_ran(day, root, slot) for slot in ("trade", "morning", "close", "themes")}
    yes, no = [], []
    (yes if ran["trade"] else no).append(SOURCES["long-term"])
    shut = DS.close_time(day, root)
    half_day = shut is not None and shut.hour < 16 and not ran["morning"] and not ran["close"]      # it sits those out by its own rule
    if half_day:
        pass
    elif ran["morning"] == ran["close"]:
        (yes if ran["morning"] else no).append(SOURCES["day-trader"])
    else:
        half = {"morning": "the day trader's morning session", "close": "the day trader's afternoon session"}
        yes.append(half["morning" if ran["morning"] else "close"])
        no.append(half["close" if ran["morning"] else "morning"])
    (yes if ran["themes"] else no).append(SOURCES["themes"])
    if half_day:
        out = f"{'Partly' if yes else 'No'}. {_cap(_and(no))} didn't run." if no else f"Yes. {_cap(_and(yes))} ran."
        return out + " The day trader sits out half days."
    if not no:
        return "Yes, all three bots ran."
    if not yes:
        return "No, none of the bots ran."
    return f"Partly. {_cap(_and(yes))} ran. {_cap(_and(no))} didn't."


def _cap(x: str) -> str:
    return x[:1].upper() + x[1:]


def _bought(f: dict) -> str:
    return f"{'bought' if f['side'] == 'buy' else 'sold'} ${f['value']:,.0f} of {f['symbol']}"


def what_changed(acc: dict, spx) -> str:
    if not acc:
        return "I couldn't read the paper accounts, so I don't know."
    fills = sorted((f for a in acc.values() for f in a["fills"]), key=lambda f: -f["value"])
    if not fills:
        out = "No trades."
    elif len(fills) == 1:
        out = f"One paper trade: {_bought(fills[0])}."
    else:
        out = f"{len(fills)} paper trades. The biggest: {_bought(fills[0])}."
    moves = [f"{SOURCES[n]} {a['change']:+.1%}".replace("-0.0%", "+0.0%") for n, a in acc.items() if a.get("change") is not None]
    if moves:
        out += f" {_cap(_and(moves))}."
    return out + (f" The S&P 500 did {spx:+.1%}." if spx is not None else "")


def for_him(problems: list, root: Path) -> list:
    """Only what nobody else can do: a stop that only the owner clears, or a key that only he can replace."""
    keys = [p for p in problems if "no working keys" in p or re.search(r"HTTP 40[13]", p)]
    return needs_owner(keys, root, [])


def build(day: str, acc: dict, spx, problems: list, failed: list | None = None, root: Path = ROOT) -> dict:
    from bot import distributions as DIST
    why, lt = long_term(day, root)
    pct = lambda v: "unknown" if v is None else f"{v:+.2%}"  # noqa: E731
    fills = [(n, f) for n, a in acc.items() for f in a["fills"]]
    him, fix = for_him(problems, root), [x for x in needs_owner(lt + problems, root, [])]
    fix = [x for x in fix if x not in him and x != "The long-term bot did not run today"]          # that one is in the first line
    if failed:
        fix.append(f"Jobs that failed today: {', '.join(failed)}")
    ask = " ".join(f"{x.rstrip('.')}." for x in him) if him else "Nothing."
    if fix:
        ask += f" {'One problem' if len(fix) == 1 else f'{len(fix)} problems'} for Claude to look at, listed below."
    short = [f"**Did it run?** {did_it_run(day, root)}", f"**What changed?** {what_changed(acc, spx)}", f"**What needs you?** {ask}"]

    L = [f"- {x}" for x in short] + [""]
    owed = DIST.owed(day, led=DIST.load(root / "state" / "distributions.json"))
    L += ["**The accounts**"]
    for n, a in acc.items():
        paid = owed if n == "long-term" else 0.0                       # the fair figure first, the broker's own second
        v = a["equity"] + paid
        L.append(f"- {_cap(SOURCES[n])}: {pct(a['change'])} today, now ${v:,.0f} ({v / 100_000 - 1:+.1%} since it started)"
                 + (f". That counts ${paid:,.0f} of fund payouts the paper broker doesn't pay; the broker shows ${a['equity']:,.0f}." if paid else "."))
    L += [f"- S&P 500 (SPY): {pct(spx)} today.", ""]
    traded = []
    for n, a in acc.items():
        by = {}
        for f in a["fills"]:
            by[(f["side"], f["symbol"])] = by.get((f["side"], f["symbol"]), 0) + f["value"]
        top = sorted(by.items(), key=lambda x: -x[1])
        if top:
            traded.append(f"- {_cap(SOURCES[n])}: " + ", ".join(_bought({"side": s, "symbol": sym, "value": v}) for (s, sym), v in top[:6])
                          + (f" and {len(top) - 6} more" if len(top) > 6 else "") + ".")
    if why:
        traded.append(f"- {why}")
    if traded:
        L += ["**Trades, and why**"] + traded + [""]
    if fix:
        L += ["**Problems for Claude**"] + [f"- {x.rstrip('.')}." for x in fix] + [""]
    from tools import watch as W
    L += ["**Researched**"] + [f"- {x}." for x in researched(day, root) or ["Nothing: no research job ran today"]] + [""]
    L += ["**Watched**"] + [f"- {x}." for x in W.summary(day, root)] + [""]
    L += ["**Learned**"] + [f"- {x}." for x in learned(day, acc, spx, root)]
    return {"date": day, "generated": datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"), "short": short, "text": "\n".join(L),
            "trades": len(fills), "spy": spx,
            "accounts": {n: {"equity": a["equity"], "change": a["change"], "trades": len(a["fills"])} for n, a in acc.items()},
            "needs_owner": him, "problems": fix}


def write(rep: dict, root: Path = ROOT) -> Path:
    (root / "state/day_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    p = root / "Daily Reports" / f"Report {rep['date']}.md"
    p.parent.mkdir(exist_ok=True)
    p.write_text(f"---\ncategories:\n  - \"[[Trades]]\"\ntype: daily-report\ndate: {rep['date']}\nsource: tools/day_report.py (workflow day_report.yml)\n"
                 f"tags:\n  - daily-report\n---\n# Report {rep['date']}\n\n{rep['text']}\n\nPaper money only. See [[PLAYBOOK]] for the rules the bots follow.\n")
    return p


def failed_today(day: str) -> list:
    from tools import heartbeat as HB
    runs, problem = HB.listed_runs()
    if problem:
        return ["the list of jobs could not be read"]
    # a job that only existed on a temporary branch goes by its file's path, and that file is not here: nothing to fix
    return [n for n in HB.failed_runs(runs, day)[0] if not n.startswith(".github/") or (ROOT / n).exists()]


def main(argv) -> int:
    day = argv[0] if argv else datetime.now(NY).date().isoformat()
    acc, spx, problems = read_accounts(day, clients())
    rep = build(day, acc, spx, problems, failed_today(day))
    print(write(rep), "\n" + rep["text"])
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main(sys.argv[1:]))
