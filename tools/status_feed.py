"""tools/status_feed.py -> state/status.json: what the home page needs to know, in one file.

    python tools/status_feed.py            # write state/status.json and print what needs a look
    python tools/status_feed.py --print    # print the file's content, write nothing

The file is a snapshot: "made_at" says when. It never says more than it could read:
  * a stop file that exists but cannot be read is "unknown", never "clear";
  * a trading day without a record is named;
  * a file that is missing is listed under "missing", and no number is made up to stand in for it.

It reads only. It never writes or removes a stop file, never calls the broker and never touches the network.

Sections
  stops       the day trader's kill switch (state/halt.json), the risk officer's stop (state/fb46/kill.json) and the
              owner's off switch (state/off_switch.json): "clear", "on" or "unknown"
  mode        paper or not, from 02 - Risk Limits.md
  data        last day of every price series the live signal uses, and the bot's own data check word for word
  records     whether each account has a record for each of the last 5 trading days before today
  scoreboard  each account's policy (in cash or trading) and its figures, copied from state/paper_report.json
  lines       everything above that needs a look, in plain English, most important first
  overall     "ok" when there are no lines, otherwise "attention"
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot import config, data                 # noqa: E402
from tools.scoreboard import HOLIDAYS        # noqa: E402

OUT = "state/status.json"
NOTE = "02 - Risk Limits.md"
PRICES = "data/history.csv"
REPORT = "state/paper_report.json"
LOOKBACK = 5                                  # trading days before today that must have a record
# key, file, the field that says the stop is on, what a record without that field means, who it stops, plain name
STOPS = (
    ("day_trader_halt", "state/halt.json", "halted", False, "the day trader", "Day trader's kill switch"),
    ("risk_officer_stop", "state/fb46/kill.json", "tripped", False, "both bots", "Risk officer's stop"),
    ("owner_off_switch", "state/off_switch.json", "off", True, "both bots", "Owner's off switch"),
)
ACCOUNTS = (("long_term", "state/runs.json", "runs", "Long-term bot"),
            ("day_trader", "state/daytrade_live.json", "days", "Day trader"))
LIVE_SERIES = [legs[-1][0] for legs in data.SPLICE.values()] + [data.CASH_SYMBOL]


def _record(path: Path):
    """(record, None) for a JSON object; (None, None) when there is no file; (None, why) when it cannot be read."""
    if not path.exists():
        return None, None
    try:
        value = json.loads(path.read_text())
    except Exception as e:  # noqa: BLE001
        return None, f"cannot be read ({type(e).__name__})"
    if not isinstance(value, dict):
        return None, "is not a JSON record"
    return value, None


def stops(root: Path) -> dict:
    out = {}
    for key, rel, flag, default, who, _name in STOPS:
        rec, why = _record(root / rel)
        entry = {"file": rel, "stops": who}
        if why:
            entry.update(state="unknown", why=f"{rel} exists but {why}")
        elif rec is not None and rec.get(flag, default):
            entry.update(state="on", reason=rec.get("reason"), since=rec.get("at") or rec.get("since"))
        else:
            entry["state"] = "clear"
        out[key] = entry
    return out


def mode(root: Path) -> dict:
    if not (root / NOTE).exists():
        return {"state": "unknown", "file": NOTE, "why": f"{NOTE} is not there"}
    cfg = config.load(root / NOTE)
    name = str(cfg.get("mode"))
    confirmed = str(cfg.get("live_trading_confirmed")).strip().lower() == "true"
    paper = not name.endswith("-live") and not confirmed
    return {"state": "paper" if paper else "not_paper", "file": NOTE, "mode": name, "live_trading_confirmed": confirmed}


def prices(root: Path, day: date, max_age: int) -> dict:
    try:
        hist = data.load_history(root / PRICES)
    except Exception as e:  # noqa: BLE001
        return {"state": "unknown", "file": PRICES, "why": f"{PRICES} cannot be read ({type(e).__name__})"}
    series = {}
    for sym in LIVE_SERIES:
        rows = hist.get(sym)
        if not rows:
            series[sym] = {"last": None, "age_days": None, "stale": True}
            continue
        last = max(rows)
        age = (day - date.fromisoformat(last)).days
        series[sym] = {"last": last, "age_days": age, "stale": age > max_age}
    bot_check = data.sanity_check(hist, max_age, day)
    known = [s["last"] for s in series.values() if s["last"]]
    bad = bool(bot_check) or any(s["stale"] for s in series.values())
    return {"state": "problems" if bad else "ok", "file": PRICES, "max_age_days": max_age,
            "through": min(known) if known else None, "series": series, "bot_check": bot_check}


def trading_days_before(day: date, n: int = LOOKBACK) -> list:
    out, d = [], day - timedelta(days=1)
    while len(out) < n:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


def records(root: Path, day: date) -> dict:
    out = {}
    for key, rel, list_key, _name in ACCOUNTS:
        rec, why = _record(root / rel)
        rows = rec.get(list_key) if rec else None
        rows = [r for r in rows if isinstance(r, dict) and r.get("date")] if isinstance(rows, list) else []
        if not rows:
            reason = why or ("is not there" if rec is None else "holds no dated record")
            out[key] = {"state": "unknown", "file": rel, "why": f"{rel} {reason}"}
            continue
        dates = sorted({str(r["date"]) for r in rows})
        checked = [d for d in trading_days_before(day) if d >= dates[0]]
        missing = [d for d in checked if d not in dates]
        entry = {"state": "missing_days" if missing else "ok", "file": rel, "last": dates[-1],
                 "checked_days": checked, "missing_days": missing}
        last_row = [r for r in rows if str(r["date"]) == dates[-1]][-1]
        if last_row.get("status") is not None:
            entry["last_status"] = last_row["status"]
        for extra in ("last_morning", "last_close"):
            if rec.get(extra):
                entry[extra] = rec[extra]
        out[key] = entry
    return out


def scoreboard(root: Path, day: date) -> dict:
    rec, why = _record(root / REPORT)
    if rec is None:
        return {"state": "unknown", "file": REPORT, "why": f"{REPORT} {why}"} if why else {"state": "missing", "file": REPORT}
    quarter = rec.get("quarter") or {}
    as_of = rec.get("as_of")
    expected = trading_days_before(day, 1)[0]
    out = {"state": "ok" if as_of and str(as_of) >= expected else "old", "file": REPORT, "as_of": as_of,
           "quarter_running": quarter.get("running"), "quarter_days": quarter.get("days_needed")}
    for key in ("long_term", "day_trader"):
        account = rec.get(key) or {}
        pol = account.get("policy") if isinstance(account.get("policy"), dict) else {}
        clk = account.get("clock") if isinstance(account.get("clock"), dict) else {}
        state = pol.get("state") if pol.get("state") in ("cash", "validated", "experimental") else "unknown"
        period = account.get("under_current_policy") or {}
        row = {"benchmark": (account.get("benchmark") or {}).get("name"),
               "period": "since the cash policy began" if state == "cash" else "under the current strategy",
               "return": period.get("return"), "benchmark_return": period.get("benchmark_return"),
               "excess_return": period.get("excess_return"), "too_early": period.get("too_early"),
               "policy": state, "in_cash": {"cash": True, "unknown": None}.get(state, False), "policy_since": pol.get("since"),
               "quarter_day": clk.get("day") if clk.get("running") else None, "headline": _headline(state, pol, clk)}
        with_payouts = account.get("under_current_policy_with_payouts")
        if with_payouts:
            row["excess_return_with_payouts"] = with_payouts.get("excess_return")
        out[key] = row
    return out


def _headline(state: str, pol: dict, clk: dict) -> str:
    since = pol.get("since") or "an unrecorded day"
    active = ", ".join(pol.get("active") or []) or "a strategy"
    if state == "cash":
        return f"In cash by policy since {since}: the evidence quarter is not running."
    if state == "validated" and clk.get("running"):
        return f"Trading {active} on paper: day {clk.get('day')} of {clk.get('of')} of its evidence quarter."
    if state in ("validated", "experimental"):
        return f"Trading {active} on paper as an experiment since {since}: these days do not count towards an evidence quarter."
    return "What this account is set to trade is unknown: the paper report could not read it."


def _lines(s: dict) -> list:
    """What needs a look, most important first."""
    out = []
    m = s["mode"]
    if m["state"] == "not_paper":
        out.append(f"NOT PAPER: {NOTE} says mode={m['mode']}, live_trading_confirmed={str(m['live_trading_confirmed']).lower()}. "
                   "This project trades paper accounts only.")
    names = {key: name for key, _rel, _flag, _default, _who, name in STOPS}
    for key, stop in s["stops"].items():
        if stop["state"] == "on":
            out.append(f"{names[key]} is ON (stops {stop['stops']}) since {stop.get('since') or 'an unrecorded time'}: "
                       f"{stop.get('reason') or 'no reason recorded'}.")
    for key, stop in s["stops"].items():
        if stop["state"] == "unknown":
            out.append(f"{names[key]}: UNKNOWN. {stop['why']}, so this file cannot say whether it is on.")
    if m["state"] == "unknown":
        out.append(f"Trading mode: UNKNOWN. {m['why']}.")
    d = s["data"]
    if d["state"] == "unknown":
        out.append(f"Prices: UNKNOWN. {d['why']}.")
    else:
        for sym, row in d["series"].items():
            if row["last"] is None:
                out.append(f"Prices: {sym} has no prices in {PRICES}.")
            elif row["stale"]:
                out.append(f"Prices: {sym} was last updated {row['last']}, {row['age_days']} days before this file was made "
                           f"(the limit is {d['max_age_days']}).")
        if d["bot_check"]:
            out.append("The bot's own data check reports: " + "; ".join(d["bot_check"]) + ".")
    account_names = {key: name for key, _rel, _list, name in ACCOUNTS}
    for key, row in s["records"].items():
        if row["state"] == "unknown":
            out.append(f"{account_names[key]}: records UNKNOWN. {row['why']}.")
        elif row["missing_days"]:
            out.append(f"{account_names[key]}: no record for {', '.join(row['missing_days'])} ({row['file']}).")
    sb = s["scoreboard"]
    if sb["state"] == "missing":
        out.append(f"Performance against the benchmarks: MISSING. {REPORT} is not there.")
    elif sb["state"] == "unknown":
        out.append(f"Performance against the benchmarks: UNKNOWN. {sb['why']}.")
    elif sb["state"] == "old":
        out.append(f"Performance against the benchmarks is from {sb['as_of']}; it has not been refreshed since.")
    if sb["state"] in ("ok", "old"):
        for key in ("long_term", "day_trader"):
            if sb[key]["policy"] == "unknown":
                out.append(f"{account_names[key]}: what it is set to trade is UNKNOWN in {REPORT}, so no evidence quarter is counted.")
    return out


def _missing(s: dict) -> list:
    out = [stop["file"] for stop in s["stops"].values() if stop["state"] == "unknown"]
    out += [s["mode"]["file"]] if s["mode"]["state"] == "unknown" else []
    out += [s["data"]["file"]] if s["data"]["state"] == "unknown" else []
    out += [row["file"] for row in s["records"].values() if row["state"] == "unknown"]
    out += [s["scoreboard"]["file"]] if s["scoreboard"]["state"] in ("missing", "unknown") else []
    return out


def build(root: Path = ROOT, now: Optional[datetime] = None) -> dict:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    day = now.date()
    root = Path(root)
    m = mode(root)
    max_age = config.load(root / NOTE)["data_max_age_days"] if m["state"] != "unknown" else config.DEFAULTS["data_max_age_days"]
    s = {"made_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "day": day.isoformat(), "overall": "ok", "lines": [],
         "stops": stops(root), "mode": m, "data": prices(root, day, int(max_age)), "records": records(root, day),
         "scoreboard": scoreboard(root, day), "missing": []}
    s["lines"] = _lines(s)
    s["missing"] = _missing(s)
    s["overall"] = "attention" if s["lines"] else "ok"
    return s


def write(status: dict, root: Path = ROOT) -> Path:
    path = Path(root) / OUT
    path.write_text(json.dumps(status, indent=1) + "\n")
    return path


def main(argv) -> int:
    status = build()
    if "--print" in argv:
        print(json.dumps(status, indent=1))
        return 0
    path = write(status)
    print(f"status: {status['overall']} ({path.relative_to(ROOT)}, made {status['made_at']})")
    for line in status["lines"]:
        print("  - " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
