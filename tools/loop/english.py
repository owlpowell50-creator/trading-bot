"""Plain-English rules to code. The owner writes a rule; the loop says back how it read it and WAITS: nothing is coded
until the owner confirms that reading in his own words. Then it writes the strategy module and its test and the rule
enters the pipeline like any other idea (one trial: the owner's parameters are used as written, nothing is tuned).

    python -m tools.loop english "buy SPY when 14-day RSI is under 30 and price is above the 200-day average; sell when RSI is above 50"
        -> request E-xxxxxxxx: the restatement, status AWAITING CONFIRMATION (in state/loop/experiments.jsonl)
    python -m tools.loop confirm E-xxxxxxxx --by "Oliver, <date>: yes, that is my rule"
        -> tools/loop/strategies/user_e_xxxxxxxx.py and tests/test_loop_user_e_xxxxxxxx.py, queued for the next cycle

What it understands (anything else is refused with the words it could not read; it never guesses):
    N-day RSI is under|below|over|above X              (RSI alone means the last RSI named, or 14 days)
    price|close is above|below the N-day (moving) average
    the N-day average is above|below the M-day average
    price|close is above|below the N-day high|low      (the highest or lowest close of the N days before)
    N-day return is above|below X%
    conditions joined by "and" (all must hold); exits joined by "or" (any one ends the trade)
    the ticker: an upper-case symbol of data/history.csv (default SPY); long only, all in when in (the locked
    per-ETF limit cuts it to that limit)
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import data as D
from . import memory as M
from .strategies import base as SB

ROOT = Path(__file__).resolve().parents[2]
STRAT_DIR = Path(__file__).resolve().parent / "strategies"
TEST_DIR = ROOT / "tests"
NUM = r"(\d+(?:\.\d+)?)"
UNDER = r"(?:is\s+)?(?:under|below|less than|<)"
OVER = r"(?:is\s+)?(?:over|above|greater than|more than|>)"


class NotUnderstood(ValueError):
    """Part of the rule could not be read. The message names it; nothing is guessed."""


def _cond(text: str, last_rsi: List[int]) -> dict:
    t = text.strip().lower().replace("’", "'")
    t = re.sub(r"^(the|its|and)\s+", "", t)
    m = re.fullmatch(rf"(?:(\d+)[- ]day\s+)?rsi(?:\s*\((\d+)\))?\s+({UNDER}|{OVER})\s+{NUM}", t)
    if m:
        n = int(m.group(1) or m.group(2) or (last_rsi[-1] if last_rsi else 14))
        last_rsi.append(n)
        return {"ind": "rsi", "n": n, "op": "<" if re.match(UNDER, m.group(3)) else ">", "value": float(m.group(4))}
    m = re.fullmatch(rf"(?:the\s+)?(?:price|close|it)\s+({UNDER}|{OVER})\s+(?:the|its)\s+(\d+)[- ]day\s+(?:moving\s+|simple\s+)?(?:average|ma|sma)", t)
    if m:
        return {"ind": "price_vs_sma", "n": int(m.group(2)), "op": "<" if re.match(UNDER, m.group(1)) else ">"}
    m = re.fullmatch(rf"(?:the\s+)?(\d+)[- ]day\s+(?:moving\s+)?average\s+({UNDER}|{OVER})\s+(?:the\s+)?(\d+)[- ]day\s+(?:moving\s+)?average", t)
    if m:
        return {"ind": "sma_vs_sma", "n": int(m.group(1)), "m": int(m.group(3)), "op": "<" if re.match(UNDER, m.group(2)) else ">"}
    m = re.fullmatch(rf"(?:the\s+)?(?:price|close|it)\s+(?:closes\s+)?({UNDER}|{OVER})\s+(?:the|its)\s+(\d+)[- ]day\s+(high|low)", t)
    if m:
        return {"ind": "price_vs_" + m.group(3), "n": int(m.group(2)), "op": "<" if re.match(UNDER, m.group(1)) else ">"}
    m = re.fullmatch(rf"(?:the\s+)?(\d+)[- ]day\s+return\s+({UNDER}|{OVER})\s+(-?{NUM})\s*%", t)
    if m:
        return {"ind": "return", "n": int(m.group(1)), "op": "<" if re.match(UNDER, m.group(2)) else ">", "value": float(m.group(3)) / 100}
    raise NotUnderstood(f"could not read the condition: '{text.strip()}'")


def parse(rule: str) -> dict:
    """The rule as data: {"symbol", "entry": [conditions, all must hold], "exit": [conditions, any one]}."""
    txt = " ".join(rule.replace("\n", " ").split())
    syms = [s for s in re.findall(r"\b[A-Z]{2,5}\b", txt) if s not in ("RSI", "SMA", "MA", "AND", "OR")]
    known = set(D._load(str(D.HISTORY)))
    bad = [s for s in syms if s not in known]
    if bad:
        raise NotUnderstood(f"no prices for {', '.join(sorted(set(bad)))} in data/history.csv")
    if len(set(syms)) > 1:
        raise NotUnderstood(f"one ticker per rule (found {', '.join(sorted(set(syms)))})")
    sym = syms[0] if syms else "SPY"
    low = re.sub(rf"\b{sym}\b", "", txt) if syms else txt
    low = low.lower()
    m = re.search(r"\bbuy\b(.*?)\bwhen\b(.*?)(?:[;.]|,?\s+and\s+)?\s*\b(?:sell|exit)\b(.*?)\bwhen\b(.*)$", low)
    if not m:
        raise NotUnderstood("the rule needs the form 'buy when ...; sell when ...'")
    entry_txt, exit_txt = m.group(2), m.group(4).strip().rstrip(".")
    last: List[int] = []
    entry = [_cond(c, last) for c in re.split(r"\s+and\s+", entry_txt.strip().rstrip(";,. ")) if c.strip()]
    exit_ = [_cond(c, last) for c in re.split(r"\s+or\s+", exit_txt) if c.strip()]
    if not entry or not exit_:
        raise NotUnderstood("both a buy condition and a sell condition are needed")
    return {"symbol": sym, "entry": entry, "exit": exit_, "text": txt}


def say(c: dict) -> str:
    op = "below" if c["op"] == "<" else "above"
    if c["ind"] == "rsi":
        return f"the {c['n']}-day RSI (Wilder) is {op} {c['value']:g}"
    if c["ind"] == "price_vs_sma":
        return f"the close is {op} its {c['n']}-day simple moving average"
    if c["ind"] == "sma_vs_sma":
        return f"the {c['n']}-day simple moving average is {op} the {c['m']}-day one"
    if c["ind"] in ("price_vs_high", "price_vs_low"):
        return f"the close is {op} the {'highest' if c['ind'].endswith('high') else 'lowest'} close of the {c['n']} days before"
    return f"the {c['n']}-day return is {op} {c['value']:.1%}"


def restate(spec: dict) -> str:
    return (f"I read your rule as: every trading day at the close, if I hold no {spec['symbol']}, BUY when "
            + " AND ".join(say(c) for c in spec["entry"]) + f"; while I hold {spec['symbol']}, SELL when "
            + " OR ".join(say(c) for c in spec["exit"]) + ". Orders at that close; long only; otherwise in cash (BIL); "
            f"costs of {10:g} bp per unit traded; the account's per-ETF limit caps the holding. Is that your rule?")


def _value(c: dict, col, i: int, cache: dict) -> bool:
    def get(key, fn):
        if key not in cache:
            cache[key] = fn()
        return cache[key]
    x = col[i]
    if x is None:
        return False
    if c["ind"] == "rsi":
        v = get(("rsi", c["n"]), lambda: SB.rsi(col, c["n"]))[i]
    elif c["ind"] == "price_vs_sma":
        v, x2 = get(("sma", c["n"]), lambda: SB.sma(col, c["n"]))[i], x
        return v is not None and (x2 < v if c["op"] == "<" else x2 > v)
    elif c["ind"] == "sma_vs_sma":
        a = get(("sma", c["n"]), lambda: SB.sma(col, c["n"]))[i]
        b = get(("sma", c["m"]), lambda: SB.sma(col, c["m"]))[i]
        return a is not None and b is not None and (a < b if c["op"] == "<" else a > b)
    elif c["ind"] == "price_vs_high":
        v = SB.highest(col, i, c["n"])
        return v is not None and (x < v if c["op"] == "<" else x > v)
    elif c["ind"] == "price_vs_low":
        v = SB.lowest(col, i, c["n"])
        return v is not None and (x < v if c["op"] == "<" else x > v)
    else:
        v = SB.ret_over(col, i, c["n"])
        return v is not None and (v < c["value"] if c["op"] == "<" else v > c["value"])
    return v is not None and (v < c["value"] if c["op"] == "<" else v > c["value"])


def signals(spec: dict, col) -> List[bool]:
    """Held (True) or not after each day's close, following the confirmed rule exactly."""
    cache: dict = {}
    held, out = False, []
    for i in range(len(col)):
        if not held and all(_value(c, col, i, cache) for c in spec["entry"]):
            held = True
        elif held and any(_value(c, col, i, cache) for c in spec["exit"]):
            held = False
        out.append(held)
    return out


def request_id(text: str) -> str:
    return "E-" + hashlib.sha256(" ".join(text.split()).encode()).hexdigest()[:8]


def request(text: str, log_path: Path = M.LOG) -> dict:
    """Read the rule and record the restatement, awaiting the owner's confirmation. Raises NotUnderstood."""
    spec = parse(text)
    rid = request_id(text)
    rec = {"request_id": rid, "status": "AWAITING CONFIRMATION", "spec": spec, "restatement": restate(spec),
           "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if not any(r.get("request_id") == rid for r in M.records(log_path, "english")):
        M.append("english", rec, log_path)
    return rec


MODULE = '''"""The owner's own rule, generated by tools/loop/english.py from request {rid} after he confirmed the reading.

Rule as written: {text}
Read as: {restatement}
Confirmed by: {by}
"""
from __future__ import annotations

from tools.loop import english as _EN
from tools.loop.strategies.base import apply_filters

ID = "{sid}"
LIBRARY_ID = "{rid}"
NAME = "Owner's rule {rid}"
HYPOTHESIS = {text_r}
UNIVERSE = ("{sym}",)
SPEC = {spec_r}
PARAMS = {{"as_written": 1}}
GRID = {{"as_written": [1]}}      # the owner's numbers as written: nothing is tuned
RULES = {restatement_r}


def targets(closes, days, p, filters=()):
    held = _EN.signals(SPEC, closes["{sym}"])
    return [apply_filters({{"{sym}": 1.0}} if h else {{}}, closes, days, i, filters) for i, h in enumerate(held)]
'''

TEST = '''"""Generated with {sid}: the coded rule must match the confirmed reading, checked with independent, naive formulas."""
import random
import unittest

from tools.loop.strategies import {sid} as S


def naive_sma(c, i, n):
    return None if i + 1 < n else sum(c[i - n + 1:i + 1]) / n


def naive_rsi(c, i, n):
    if i < n:
        return None
    g = sum(max(c[k] - c[k - 1], 0) for k in range(1, n + 1)) / n
    l = sum(max(c[k - 1] - c[k], 0) for k in range(1, n + 1)) / n
    for k in range(n + 1, i + 1):
        ch = c[k] - c[k - 1]
        g = (g * (n - 1) + max(ch, 0)) / n
        l = (l * (n - 1) + max(-ch, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def holds(cond, c, i):
    op = (lambda a, b: a < b) if cond["op"] == "<" else (lambda a, b: a > b)
    if cond["ind"] == "rsi":
        v = naive_rsi(c, i, cond["n"])
        return v is not None and op(v, cond["value"])
    if cond["ind"] == "price_vs_sma":
        v = naive_sma(c, i, cond["n"])
        return v is not None and op(c[i], v)
    if cond["ind"] == "sma_vs_sma":
        a, b = naive_sma(c, i, cond["n"]), naive_sma(c, i, cond["m"])
        return a is not None and b is not None and op(a, b)
    if cond["ind"] in ("price_vs_high", "price_vs_low"):
        if i < cond["n"]:
            return False
        w = c[i - cond["n"]:i]
        return op(c[i], max(w) if cond["ind"].endswith("high") else min(w))
    if i < cond["n"]:
        return False
    return op(c[i] / c[i - cond["n"]] - 1, cond["value"])


class GeneratedRule(unittest.TestCase):
    def test_matches_the_confirmed_rule(self):
        rng = random.Random(7)
        for trial in range(3):
            c, x = [], 100.0
            for _ in range(600):
                x *= 1 + rng.gauss(0.0003, 0.015)
                c.append(x)
            days = [f"d{{k:04d}}" for k in range(len(c))]
            t = S.targets({{"{sym}": c, "BIL": [1.0] * len(c)}}, days, S.PARAMS)
            held = False
            for i in range(len(c)):
                if not held and all(holds(k, c, i) for k in S.SPEC["entry"]):
                    held = True
                elif held and any(holds(k, c, i) for k in S.SPEC["exit"]):
                    held = False
                self.assertEqual(bool(t[i]), held, f"day {{i}}: code and rule disagree")

    def test_long_only_and_one_symbol(self):
        c = [100 + k for k in range(300)]
        for w in S.targets({{"{sym}": c, "BIL": [1.0] * 300}}, [str(k) for k in range(300)], S.PARAMS):
            self.assertTrue(set(w) <= {{"{sym}"}} and all(v >= 0 for v in w.values()))


if __name__ == "__main__":
    unittest.main()
'''


def confirm(rid: str, by: str, log_path: Path = M.LOG, strat_dir: Path = STRAT_DIR, test_dir: Path = TEST_DIR) -> dict:
    """Write the module and its test for a request the owner confirmed. `by` must carry his words and the date."""
    if not by or len(by.split()) < 3:
        raise ValueError("the confirmation must quote the owner's own words (who, when, what he said)")
    reqs = [r for r in M.records(log_path, "english") if r.get("request_id") == rid]
    if not reqs:
        raise LookupError(f"no request {rid}: run 'english' first")
    if any(r.get("request_id") == rid for r in M.records(log_path, "english_confirmed")):
        raise ValueError(f"{rid} is already confirmed")
    req = reqs[-1]
    spec = req["spec"]
    sid = "user_" + rid.lower().replace("-", "_")
    src = MODULE.format(rid=rid, text=spec["text"].replace('"""', "'"), restatement=req["restatement"], by=by.replace('"""', "'"),
                        sid=sid, text_r=repr(spec["text"]), sym=spec["symbol"], spec_r=repr(spec),
                        restatement_r=repr(req["restatement"]))
    (Path(strat_dir) / f"{sid}.py").write_text(src)
    (Path(test_dir) / f"test_loop_{sid}.py").write_text(TEST.format(sid=sid, sym=spec["symbol"]))
    M.append("english_confirmed", {"request_id": rid, "strategy": sid, "by": by, "recorded_at":
                                   datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, log_path)
    return {"request_id": rid, "strategy": sid, "module": f"tools/loop/strategies/{sid}.py",
            "test": f"tests/test_loop_{sid}.py"}
