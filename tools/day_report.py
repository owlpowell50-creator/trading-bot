"""day_report.py - the owner's report after the close (his request, 21 Dec 2026): what the bots researched, what they
traded and why, the result against the S&P 500, what was learned and what needs him. Plain words, one page.

    python -m tools.day_report [YYYY-MM-DD]

Reads the repo's records and the paper accounts (GET requests only, bot/reality/brokers.py). Never trades and never
changes a rule, a limit or a stop: a lesson here is a record, and an idea still goes through the evidence pipeline
(PLAYBOOK sections 29 and 36). Writes state/day_report.json (`date`, `text`: the message for the owner) and the note
Daily Reports/Report <date>.md.
"""
from __future__ import annotations

import json
import os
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
        out.append(f"{len(scans)} scans of {n:,} prices for ideas: " + (f"{len(names)} worth following, {', '.join(names[:5])}" if names else "none met the rules"))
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


def build(day: str, acc: dict, spx, problems: list, failed: list | None = None, root: Path = ROOT) -> dict:
    why, lt = long_term(day, root)
    pct = lambda v: "unknown" if v is None else f"{v:+.2%}"  # noqa: E731
    fills = [(n, f) for n, a in acc.items() for f in a["fills"]]
    head = (f"The bots made {len(fills)} paper trade{'s' * (len(fills) != 1)} today." if fills else "The bots made no paper trades today.") if acc else \
        "I couldn't read the paper accounts today, so I don't know what traded."
    L = [head, ""]
    res = researched(day, root)
    L += ["**Researched**"] + [f"- {x}." for x in res or ["Nothing: no research job ran today"]] + [""]
    from tools import watch as W
    L += ["**Watched**"] + [f"- {x}." for x in W.summary(day, root)] + [""]
    L += ["**Traded, and why**"]
    for n, a in acc.items():
        by = {}
        for f in a["fills"]:
            by[(f["side"], f["symbol"])] = by.get((f["side"], f["symbol"]), 0) + f["value"]
        top = sorted(by.items(), key=lambda x: -x[1])
        if top:
            L.append(f"- {SOURCES[n][0].upper() + SOURCES[n][1:]}: " + ", ".join(f"{'bought' if s == 'buy' else 'sold'} ${v:,.0f} of {sym}" for (s, sym), v in top[:6])
                     + (f" and {len(top) - 6} more" if len(top) > 6 else "") + ".")
    if why:
        L.append(f"- {why}")
    if not fills and not why:
        L.append("- Nothing traded.")
    L += ["", "**Result today**", f"- S&P 500 (SPY): {pct(spx)}."]
    L += [f"- {SOURCES[n][0].upper() + SOURCES[n][1:]}: {pct(a['change'])}, now ${a['equity']:,.0f}." for n, a in acc.items()]
    L += ["", "**Learned**"] + [f"- {x}." for x in learned(day, acc, spx, root)]
    need = needs_owner(lt + problems, root, failed or [])
    L += ["", "**Needs you**"] + ([f"- {x.rstrip('.')}." for x in need] or ["- Nothing."])
    return {"date": day, "generated": datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"), "text": "\n".join(L), "trades": len(fills),
            "spy": spx, "accounts": {n: {"equity": a["equity"], "change": a["change"], "trades": len(a["fills"])} for n, a in acc.items()}, "needs_owner": need}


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
    return ["the list of jobs could not be read"] if problem else HB.failed_runs(runs, day)[0]


def main(argv) -> int:
    day = argv[0] if argv else datetime.now(NY).date().isoformat()
    acc, spx, problems = read_accounts(day, clients())
    rep = build(day, acc, spx, problems, failed_today(day))
    print(write(rep), "\n" + rep["text"])
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main(sys.argv[1:]))
