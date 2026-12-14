"""The live updater: one small loop that keeps the data behind every vault tab fresh.

  python3 -m tools.live.updater           run until stopped (what launchd runs)
  python3 -m tools.live.updater --once    one full pass, then exit (for checks)

Schedule
  - Alpaca paper accounts (positions, P&L, orders): every 60 s while the US market is open, every 5 min otherwise.
  - GitHub Actions run lists and the repo: every 5 min. Heavy work (mirroring dashboards, rebuilding notes and
    limits) runs only when the repo has a new commit.
  - A heartbeat in data/status.json every 15 s; on a stop signal the status says "stopped" with the reason.

Files (all under --root, default ~/Library/Application Support/FinancialBrain/live)
  data/status.json   heartbeat, market state and, per source: ok, stale, last good time, last error
  data/alpaca.json   per paper account: the last good snapshot (no ids, no account numbers)
  data/gh.json       the GitHub Actions answers the pages ask for, with ETags
  data/risk.json     the risk limits as sealed in the repo (read only)
  data/vault.json    manifest of vault-out/: {path: sha1}; the Obsidian host copies changed files into the vault
  vault-out/         the notes for the vault (Live/..., Bot/<dashboard folders>/...), same paths as in the vault
  repo/              a shallow sparse copy of the repo (only the files the tabs read)
  logs/updater.log   errors and changes (rotated at 1 MB)
The Obsidian host (the fb-home plugin) reads these files and hands them to the pages; nothing here listens on a port
and nothing here writes inside the vault (macOS guards the Desktop from background jobs).
"""
from __future__ import annotations

import argparse
import json
import logging
import logging.handlers
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import market, notes, sources

DEFAULT_ROOT = Path.home() / "Library" / "Application Support" / "FinancialBrain" / "live"
HEARTBEAT_S, MARKET_S, OPEN_S, CLOSED_S, GITHUB_S, REPO_S = 15, 60, 60, 300, 300, 300
SCHEMA = 1
log = logging.getLogger("fb-live")


def now_ms(clock=time.time) -> int:
    return int(clock() * 1000)


def atomic_json(path: Path, obj) -> None:
    """Write JSON through a temporary file and a rename, so a reader never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
    os.replace(tmp, path)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def source_rec(interval_s: int) -> dict:
    return {"ok": None, "stale": False, "last_ok_ms": None, "last_try_ms": None, "changed_ms": None,
            "error": None, "error_ms": None, "interval_s": interval_s, "detail": None}


class Updater:
    def __init__(self, root: Path, clock=time.time, gh_get=None, alpaca_factory=None, repo_sync=None,
                 env=None, key_dir=None):
        self.root, self.clock = Path(root), clock
        self.data, self.repo, self.vault = self.root / "data", self.root / "repo", self.root / "vault-out"
        self.gh_get = gh_get or sources.http_get
        self.alpaca_factory = alpaca_factory or (lambda k, s: sources.PaperReader(k, s))
        self.repo_sync = repo_sync or sources.repo_sync
        self.env, self.key_dir = env, key_dir
        old = load_json(self.data / "status.json", {})
        self.status = {
            "schema": SCHEMA, "state": "starting", "reason": None, "pid": os.getpid(), "started_ms": now_ms(clock),
            "heartbeat_ms": now_ms(clock), "tz": "America/Chicago", "generation": int(old.get("generation") or 0),
            "market": {"open": None, "source": None, "next_change": None},
            "sources": {"alpaca": source_rec(OPEN_S), "github": source_rec(GITHUB_S), "repo": source_rec(REPO_S)},
            "tabs": [], "repo": {"commit": None, "commit_time": None}, "vault_ms": None,
        }
        for k, rec in (old.get("sources") or {}).items():   # keep the last good times across restarts
            if k in self.status["sources"]:
                for f in ("last_ok_ms", "changed_ms"):
                    self.status["sources"][k][f] = rec.get(f)
        self.status["repo"] = old.get("repo") or self.status["repo"]
        self.status["vault_ms"] = old.get("vault_ms")
        self.alpaca = load_json(self.data / "alpaca.json", {"accounts": {}})
        self.gh = load_json(self.data / "gh.json", {})
        self.due = {"market": 0, "alpaca": 0, "github": 0, "repo": 0, "beat": 0}
        self.stop_reason = None

    # ----------------------------------------------------------------------------------------- bookkeeping
    def _ok(self, name, changed, detail=None):
        s, t = self.status["sources"][name], now_ms(self.clock)
        s.update(ok=True, stale=False, last_ok_ms=t, last_try_ms=t, error=None, detail=detail)
        if changed or s["changed_ms"] is None:
            s["changed_ms"] = t
            self.status["generation"] += 1

    def _fail(self, name, err):
        s, t = self.status["sources"][name], now_ms(self.clock)
        s.update(ok=False, stale=s["last_ok_ms"] is not None, last_try_ms=t, error=str(err)[:300], error_ms=t)
        log.warning("%s failed: %s (keeping the last good data%s)", name, s["error"],
                    "" if s["stale"] else "; there is none yet")

    def write_status(self, state=None):
        if state:
            self.status["state"] = state
        self.status["heartbeat_ms"] = now_ms(self.clock)
        atomic_json(self.data / "status.json", self.status)

    # ----------------------------------------------------------------------------------------- sources
    def _keys(self):
        return {a: sources.find_keys(a, env=self.env, key_dir=self.key_dir) for a in sources.ACCOUNTS}

    def check_market(self):
        now = datetime.fromtimestamp(self.clock(), timezone.utc)
        for acct, (k, s, _) in self._keys().items():
            if not k:
                continue
            try:
                c = self.alpaca_factory(k, s).clock()
                if "is_open" in c:
                    nxt = c.get("next_close") if c["is_open"] else c.get("next_open")
                    self.status["market"] = {"open": bool(c["is_open"]), "source": "alpaca clock", "next_change": nxt}
                    return
            except Exception as e:  # fall back to the calendar
                log.info("alpaca clock unavailable (%s): using the NYSE calendar", type(e).__name__)
            break
        c = market.clock(now)
        self.status["market"] = {"open": c["open"], "source": "NYSE calendar" + ("" if c["calendar_known"] else " (weekends only)"),
                                 "next_change": c["next_change"].isoformat() if c["next_change"] else None}

    def refresh_alpaca(self):
        t = now_ms(self.clock)
        start = datetime.now(market.ET).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        changed, errors, configured = False, [], 0
        accts = self.alpaca.setdefault("accounts", {})
        for acct, spec in sources.ACCOUNTS.items():
            k, s, where = self._keys()[acct]
            rec = accts.setdefault(acct, {})
            rec.update(title=spec["title"], configured=bool(k), last_try_ms=t)
            if not k:
                rec.update(ok=False, error=where)
                errors.append(where)
                continue
            configured += 1
            try:
                snap = self.alpaca_factory(k, s).snapshot(start.strftime("%Y-%m-%dT%H:%M:%SZ"))
            except Exception as e:
                msg = str(e) if isinstance(e, (sources.HttpError, sources.Refused)) else type(e).__name__
                rec.update(ok=False, error=f"{spec['title']}: {msg}")
                errors.append(rec["error"])
                continue
            if snap != rec.get("data"):
                changed = True
            rec.update(ok=True, error=None, data=snap, last_ok_ms=t, key_from=where)
        atomic_json(self.data / "alpaca.json", self.alpaca)
        if errors and not any(r.get("ok") for r in accts.values()):
            self._fail("alpaca", "; ".join(errors))
        else:
            self._ok("alpaca", changed, detail=("; ".join(errors) or None))
            if errors:  # one account read, the other not: say so
                self.status["sources"]["alpaca"]["stale"] = True
                self.status["sources"]["alpaca"]["error"] = "; ".join(errors)
        self.status["sources"]["alpaca"]["interval_s"] = OPEN_S if self.status["market"]["open"] else CLOSED_S
        if changed:
            self.rebuild_accounts()

    def refresh_github(self):
        try:
            res = sources.gh_refresh(self.gh, get=self.gh_get)
        except Exception as e:
            return self._fail("github", e)
        atomic_json(self.data / "gh.json", self.gh)
        if res["errors"] and not res["changed"] and not any(self.gh.values()):
            return self._fail("github", "; ".join(res["errors"]))
        if res["errors"]:
            self._fail("github", "; ".join(res["errors"]))
            if res["changed"]:
                self.status["sources"]["github"]["changed_ms"] = now_ms(self.clock)
                self.status["generation"] += 1
            return
        self._ok("github", res["changed"], detail=None if res["remaining"] is None else f"{res['remaining']} GitHub calls left this hour")

    def refresh_repo(self):
        try:
            r = self.repo_sync(self.repo)
        except Exception as e:
            return self._fail("repo", e)
        first = self.status["repo"].get("commit") != r["commit"]
        self.status["repo"] = {"commit": r["commit"], "commit_time": r["commit_time"]}
        self._ok("repo", r["changed"] or first, detail="commit " + r["commit"][:7])
        if r["changed"] or first or not self.status["tabs"]:
            self.rebuild_from_repo()

    # ----------------------------------------------------------------------------------------- heavy work (new results only)
    def rebuild_from_repo(self):
        t0 = time.time()
        limits = {"limits": sources.read_limits(self.repo), "commit": self.status["repo"].get("commit")}
        atomic_json(self.data / "risk.json", limits)
        states = notes.tab_states(self.repo)
        self.status["tabs"] = [{k: t[k] for k in ("key", "title", "kind", "where", "sources", "state", "waits_on", "pr")} for t in states]
        n = notes.hub(self.vault) + notes.tabs(self.vault, states)
        m = notes.mirror(self.repo, self.vault)
        n += self.rebuild_accounts(publish=False)
        self.publish(force=True)
        log.info("new results (commit %s): %d notes, %d dashboard files updated, %d removed in %.1fs",
                 (self.status["repo"].get("commit") or "?")[:7], n, len(m["changed"]), len(m["removed"]), time.time() - t0)

    def rebuild_accounts(self, publish=True) -> int:
        n = notes.accounts(self.vault, self.alpaca, load_json(self.data / "risk.json", {}), now_ms(self.clock))
        if n and publish:
            self.publish()
        return n

    def publish(self, force=False):
        """Write the manifest the Obsidian host applies; vault_ms tells it there is something new."""
        files = notes.manifest(self.vault)
        old = load_json(self.data / "vault.json", {}).get("files")
        if force or files != old:
            atomic_json(self.data / "vault.json", {"files": files})
            if files != old or not self.status.get("vault_ms"):
                self.status["vault_ms"] = now_ms(self.clock)

    # ----------------------------------------------------------------------------------------- loop
    def step(self) -> float:
        """Run whatever is due. Returns seconds until the next thing is due."""
        t = self.clock()
        if t >= self.due["market"]:
            self.check_market()
            self.due["market"] = t + MARKET_S
        if t >= self.due["repo"]:
            self.refresh_repo()
            self.due["repo"] = t + REPO_S
        if t >= self.due["github"]:
            self.refresh_github()
            self.due["github"] = t + GITHUB_S
        if t >= self.due["alpaca"]:
            self.refresh_alpaca()
            self.due["alpaca"] = t + (OPEN_S if self.status["market"]["open"] else CLOSED_S)
        if self.status["state"] != "running" or t >= self.due["beat"]:
            self.write_status("running")
            self.due["beat"] = t + HEARTBEAT_S
        return max(0.5, min(self.due.values()) - self.clock())

    def stop(self, reason: str):
        self.stop_reason = reason

    def run(self, once=False):
        log.info("updater started (pid %d): %s", os.getpid(), self.root)
        while self.stop_reason is None:
            try:
                wait = self.step()
            except Exception as e:  # never die on one bad pass; say it and try again next cycle
                log.exception("pass failed: %s", e)
                self.status["reason"] = f"last pass failed: {type(e).__name__}"
                wait = HEARTBEAT_S
            if once:
                break
            end = self.clock() + wait
            while self.stop_reason is None and self.clock() < end:
                time.sleep(min(1.0, max(0.05, end - self.clock())))
        reason = self.stop_reason or "ran once"
        self.status["reason"] = reason
        self.write_status("stopped")
        log.info("updater stopped: %s", reason)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    (root / "logs").mkdir(parents=True, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(root / "logs" / "updater.log", maxBytes=1_000_000, backupCount=3)
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    if sys.stderr.isatty():
        log.addHandler(logging.StreamHandler(sys.stderr))
    log.setLevel(logging.INFO)
    u = Updater(root)
    names = {signal.SIGTERM: "stop command received (launchctl bootout or logout)", signal.SIGINT: "interrupted (Ctrl-C)",
             signal.SIGHUP: "hang-up signal"}
    for sig, why in names.items():
        signal.signal(sig, lambda *_, why=why: u.stop(why))
    try:
        u.run(once=a.once)
    except BaseException as e:  # a crash still leaves a red status with the reason
        u.status["reason"] = f"crashed: {type(e).__name__}: {e}"[:300]
        u.write_status("stopped")
        log.exception("updater crashed")
        raise


if __name__ == "__main__":
    main()
