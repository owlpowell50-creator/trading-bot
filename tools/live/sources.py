"""The three things the updater reads: the Alpaca paper accounts, GitHub Actions run lists, and the repo itself.

Every network call goes through `http_get` (GET only). Alpaca calls are limited to the paper host and an allow-list
of read paths, the same rule as bot/reality/brokers.py; there is no code path that sends POST, PATCH or DELETE.
Keys are read from the environment or from the key files the bots already use (~/.config/tradingbot/); this module
never writes, prints or logs a key, and never keeps an account number or an order id."""
from __future__ import annotations

import json
import os
import re
import ssl
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PAPER = "https://paper-api.alpaca.markets"
ALPACA_READ = ("/v2/account", "/v2/positions", "/v2/orders", "/v2/clock")
GH_API = "https://api.github.com/repos/owlpowell50-creator/trading-bot/"
REPO_URL = "https://github.com/owlpowell50-creator/trading-bot.git"
UA = "financial-brain-live-updater"

# Which key belongs to which paper account: the names the bots use in GitHub Actions (bot/reality/brokers.py).
ACCOUNTS = {
    "long-term": {"title": "Long-term bot", "env": ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"), "file": "alpaca.json"},
    "day-trader": {"title": "Day trader", "env": ("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY"), "file": "alpaca_daytrader.json"},
}
KEY_DIR = Path.home() / ".config" / "tradingbot"

ACCOUNT_FIELDS = ("status", "currency", "equity", "last_equity", "cash", "buying_power", "portfolio_value",
                  "long_market_value", "short_market_value")
POSITION_FIELDS = ("symbol", "side", "qty", "avg_entry_price", "current_price", "lastday_price", "market_value",
                   "cost_basis", "unrealized_pl", "unrealized_plpc", "unrealized_intraday_pl", "change_today")
ORDER_FIELDS = ("symbol", "side", "qty", "notional", "filled_qty", "type", "time_in_force", "status", "limit_price",
                "stop_price", "filled_avg_price", "submitted_at", "filled_at", "canceled_at")


class Refused(PermissionError):
    """A call outside the read-only allow-list. Raised before anything is sent."""


class HttpError(RuntimeError):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def _tls() -> ssl.SSLContext:
    """Certificate check always on. The python.org build ships without root certificates, so macOS's own bundle
    (/etc/ssl/cert.pem) is added when it exists."""
    ctx = ssl.create_default_context()
    if os.path.exists("/etc/ssl/cert.pem"):
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


_CTX = None


def http_get(url: str, headers: dict | None = None, timeout: float = 20.0):
    """GET only. Returns (status, headers dict lower-cased, body text). 304 is a normal answer."""
    global _CTX
    _CTX = _CTX or _tls()
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        hdrs = {k.lower(): v for k, v in (e.headers or {}).items()}
        if e.code == 304:
            return 304, hdrs, ""
        raise HttpError(e.code, f"HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise HttpError(0, f"network: {getattr(e, 'reason', e)}") from None
    except TimeoutError:
        raise HttpError(0, "network: timed out") from None


# --------------------------------------------------------------------------------------------------- Alpaca (paper)
def find_keys(account: str, env=None, key_dir: Path | None = None):
    """(key_id, secret, where) or (None, None, why-not). `where` names the place, never the value."""
    env = os.environ if env is None else env
    spec = ACCOUNTS[account]
    k, s = (env.get(n, "").strip() for n in spec["env"])
    if k and s:
        return k, s, f"environment ({spec['env'][0]})"
    key_dir = KEY_DIR if key_dir is None else key_dir
    for name in (spec["file"], "alpaca.json"):
        p = key_dir / name
        if not p.is_file():
            continue
        try:
            d = json.loads(p.read_text())
        except (OSError, ValueError):
            return None, None, f"{p.name} could not be read"
        if isinstance(d, dict) and isinstance(d.get(account), dict):
            d = d[account]
        elif name == "alpaca.json" and account != "long-term":
            continue  # a bare key in alpaca.json is the long-term account's (bot/broker.py)
        k, s = str(d.get("key_id") or "").strip(), str(d.get("secret") or "").strip()
        if k and s:
            return k, s, f"~/.config/tradingbot/{p.name}"
    return None, None, (f"no paper key on this Mac for the {spec['title'].lower()} "
                        f"({spec['env'][0]} not set, no ~/.config/tradingbot/{spec['file']})")


class PaperReader:
    """Read-only view of one Alpaca paper account."""

    def __init__(self, key: str, secret: str, get=http_get):
        self._h = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
        self._get = get

    def read(self, path: str, params: dict | None = None):
        if path not in ALPACA_READ:   # exact paths only: /v2/account/configurations is not /v2/account
            raise Refused(f"{path} is not on the read-only allow-list")
        url = PAPER + path + ("?" + urllib.parse.urlencode(params) if params else "")
        if not url.startswith(PAPER + "/"):
            raise Refused("only the paper host is allowed")
        status, _, body = self._get(url, self._h)
        return json.loads(body) if body else None

    def clock(self) -> dict:
        return self.read("/v2/clock") or {}

    def snapshot(self, today_utc_start: str) -> dict:
        acct = self.read("/v2/account") or {}
        pos = self.read("/v2/positions") or []
        open_orders = self.read("/v2/orders", {"status": "open", "limit": 50, "direction": "desc"}) or []
        recent = self.read("/v2/orders", {"status": "all", "limit": 50, "direction": "desc", "after": today_utc_start}) or []
        return shape(acct, pos, open_orders, recent)


def _f(v):
    try:
        x = float(v)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None


def shape(acct: dict, pos: list, open_orders: list, recent: list) -> dict:
    """Keep only the whitelisted fields, as numbers where they are numbers. No ids, no account number."""
    a = {k: (acct.get(k) if k in ("status", "currency") else _f(acct.get(k))) for k in ACCOUNT_FIELDS}
    eq, le = a.get("equity"), a.get("last_equity")
    a["day_pl"] = None if eq is None or le is None else round(eq - le, 2)
    a["day_pl_pct"] = None if not le or eq is None else (eq - le) / le

    def one(o, fields):
        out = {}
        for k in fields:
            v = o.get(k)
            out[k] = v if k in ("symbol", "side", "type", "time_in_force", "status", "submitted_at", "filled_at",
                                "canceled_at") else _f(v)
        return out

    positions = sorted((one(p, POSITION_FIELDS) for p in pos if isinstance(p, dict) and p.get("symbol")),
                       key=lambda p: -abs(p.get("market_value") or 0))
    seen, orders = set(), []
    for o in list(open_orders or []) + list(recent or []):
        if not isinstance(o, dict) or not o.get("symbol"):
            continue
        sig = (o.get("id"), o.get("submitted_at"), o.get("symbol"))
        if sig in seen:
            continue
        seen.add(sig)
        orders.append(one(o, ORDER_FIELDS))
    orders.sort(key=lambda o: o.get("submitted_at") or "", reverse=True)
    return {"account": a, "positions": positions, "orders": orders[:50]}


# --------------------------------------------------------------------------------------------------- GitHub Actions
# Exactly the calls the home page and the performance view make (Home/src/js/app.js and perfapp.js, loadActions).
GH_ENDPOINTS = ("actions/runs?per_page=100",
                "actions/workflows/daily.yml/runs?per_page=8",
                "actions/workflows/daytrade.yml/runs?per_page=8")


def gh_refresh(cache: dict, get=http_get) -> dict:
    """Refresh each endpoint with its ETag (a 304 costs nothing against the hourly limit). Returns
    {'changed': bool, 'errors': [..], 'remaining': int|None, 'reset': int|None}; `cache` is updated in place:
    {endpoint: {'etag', 'body', 'fetched_ms'}}. A failed endpoint keeps its last good body."""
    import time
    out = {"changed": False, "errors": [], "remaining": None, "reset": None}
    for ep in GH_ENDPOINTS:
        rec = cache.get(ep) or {}
        hdr = {"Accept": "application/vnd.github+json"}
        if rec.get("etag"):
            hdr["If-None-Match"] = rec["etag"]
        try:
            status, h, body = get(GH_API + ep, hdr)
        except HttpError as e:
            out["errors"].append(f"{ep.split('?')[0]}: {e}")
            continue
        if h.get("x-ratelimit-remaining") is not None:
            out["remaining"], out["reset"] = int(h["x-ratelimit-remaining"]), int(h.get("x-ratelimit-reset") or 0)
        if status == 304:
            rec["fetched_ms"] = int(time.time() * 1000)
            cache[ep] = rec
            continue
        try:
            json.loads(body)
        except ValueError:
            out["errors"].append(f"{ep.split('?')[0]}: answer was not JSON")
            continue
        if body != rec.get("body"):
            out["changed"] = True
        cache[ep] = {"etag": h.get("etag"), "body": body, "fetched_ms": int(time.time() * 1000)}
        if out["remaining"] is not None and out["remaining"] < 3:
            out["errors"].append("GitHub hourly limit nearly used: the rest waits for the next cycle")
            break
    return out


# --------------------------------------------------------------------------------------------------- the repo
# What the tabs read from the repo. Non-cone sparse patterns: only these files are ever downloaded.
SPARSE = [
    "/*.md", "/.github/workflows/", "/data/history.csv",
    "/state/*.json", "/state/*.csv", "/state/fb46/", "/state/fb64/registry.jsonl", "/state/fb70/registry.jsonl",
    "/state/titan/experiments.jsonl", "/state/learn/strategies.jsonl", "/state/learn/challengers.jsonl",
    "/state/risk/", "/state/regime/today.json", "/state/loop/", "/state/golive/", "/state/desk/", "/state/risklock/",
    "/state/gate/", "/state/tradelearn/",
    "/Research Loop/", "/Go-Live/", "/Desk/", "/Risk Lock/", "/Trade Lessons/", "/Backlog/",
]


def _git(repo: Path, *args, timeout=180) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/usr/bin/true"}
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout, env=env)
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip().splitlines()
        raise RuntimeError("git " + args[0] + ": " + (msg[-1] if msg else f"exit {r.returncode}"))
    return r.stdout.strip()


def repo_sync(repo: Path, url: str = REPO_URL, branch: str = "main") -> dict:
    """Make `repo` a shallow, sparse copy of `branch` and bring it up to date. Returns
    {'commit', 'commit_time', 'changed': bool}. Only this updater writes to `repo`."""
    if not (repo / ".git").exists():
        repo.mkdir(parents=True, exist_ok=True)
        _git(repo, "init", "-q")
        _git(repo, "remote", "add", "origin", url)
        _git(repo, "config", "core.sparseCheckout", "true")
        _git(repo, "config", "extensions.partialClone", "origin")
        _git(repo, "config", "remote.origin.promisor", "true")
        _git(repo, "config", "remote.origin.partialclonefilter", "blob:none")
    (repo / ".git" / "info").mkdir(parents=True, exist_ok=True)
    want = "\n".join(SPARSE) + "\n"
    sp = repo / ".git" / "info" / "sparse-checkout"
    patterns_changed = not sp.exists() or sp.read_text() != want
    if patterns_changed:
        sp.write_text(want)
    try:
        before = _git(repo, "rev-parse", "HEAD")
    except RuntimeError:
        before = None
    _git(repo, "fetch", "-q", "--depth", "1", "--no-tags", "--filter=blob:none", "origin", branch, timeout=300)
    head = _git(repo, "rev-parse", "FETCH_HEAD")
    if head != before or patterns_changed:
        _git(repo, "checkout", "-q", "-f", "-B", branch, "FETCH_HEAD", timeout=600)
        _git(repo, "read-tree", "-mu", "HEAD", timeout=600)
    when = _git(repo, "log", "-1", "--format=%cI", "HEAD")
    return {"commit": head, "commit_time": when, "changed": head != before}


# --------------------------------------------------------------------------------------------------- risk limits
LIMIT_KEYS = ("mode", "strategy", "capital", "worst_month_loss", "max_single_asset", "max_drawdown_halt",
              "max_daily_loss", "max_order_risk", "daily_loss_limit", "max_drawdown", "risk_per_trade",
              "max_positions", "max_gross_exposure", "live_trading_confirmed")


def read_limits(repo: Path) -> dict:
    """The limits as written in the repo's '02 - Risk Limits.md' front matter (read only; they are sealed there)."""
    p = repo / "02 - Risk Limits.md"
    if not p.is_file():
        return {}
    text = p.read_text(errors="replace")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        mm = re.match(r"^([a-z_]+):\s*([^#\n]*?)\s*(#.*)?$", line)
        if not mm or mm.group(1) not in LIMIT_KEYS or not mm.group(2):
            continue
        v = mm.group(2).strip().strip('"\'')
        out[mm.group(1)] = (v.lower() == "true") if v.lower() in ("true", "false") else (_f(v) if _f(v) is not None else v)
    return out
