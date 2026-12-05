"""
marketdata.py - verified market data for the Trading Opportunity Analyst (Financial Brain 41.0).

Live provider: Alpaca Market Data v2 through the bots' own client (bot.daytrade_live.Alpaca, keys from the
APCA_DT_* GitHub secrets; it never runs where the keys are absent and never invents a price).
  daily bars     /v2/stocks/bars timeframe 1Day, feed sip (consolidated tape), adjustment all (splits and dividends);
                 completed sessions only; the request ends 16 minutes before now (the free plan's SIP delay)
  intraday bars  /v2/stocks/bars timeframe 5Min, feed iex (real-time on the free plan; IEX volume is a fraction of the
                 market's), fetched with bot.skill_trader.fetch_bars; completed bars only
  assets         /v2/assets (status active, us_equity): id, exchange, tradable, shortable, easy_to_borrow
  news           /v1beta1/news: dated headlines, used only as dated catalyst evidence
Offline provider: labelled HISTORICAL or SYNTHETIC data for tests and demonstrations. Its outputs are never presented
as a live scan.
"""
from __future__ import annotations

import urllib.parse
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def ny_date(ts: str) -> str:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY).date().isoformat()


class Unavailable(Exception):
    pass


class AlpacaData:
    name = "Alpaca Market Data v2"
    label = "LIVE"

    def __init__(self, api=None):
        if api is None:
            from ..daytrade_live import Alpaca, MissingKeys
            try:
                api = Alpaca()
            except MissingKeys as e:
                raise Unavailable("no Alpaca data keys here (APCA_DT_KEY_ID / APCA_DT_SECRET_KEY live only in GitHub secrets)") from e
        self.api = api
        self.calls = []

    def _get(self, path, q):
        self.calls.append({"endpoint": path, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        return self.api.call("GET", path + "?" + urllib.parse.urlencode(q), data=path.startswith("/v2/stocks") or path.startswith("/v1beta1"))

    def daily_bars(self, symbols, start: str, now: datetime):
        """{SYM: [{'d','o','h','l','c','v','vw','n'}]} completed sessions only, oldest first."""
        end = (now - timedelta(minutes=16)).astimezone(timezone.utc)
        today = now.astimezone(NY).date().isoformat()
        closed = now.astimezone(NY).hour * 60 + now.astimezone(NY).minute >= 16 * 60 + 15
        out = {}
        for k in range(0, len(symbols), 100):
            q = {"symbols": ",".join(symbols[k:k + 100]), "timeframe": "1Day", "feed": "sip", "adjustment": "all", "limit": 10000,
                 "start": f"{start}T00:00:00Z", "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"), "sort": "asc"}
            token = None
            while True:
                if token:
                    q["page_token"] = token
                r = self._get("/v2/stocks/bars", q)
                for s, bs in (r.get("bars") or {}).items():
                    for b in bs:
                        d = ny_date(b["t"])
                        if d > today or (d == today and not closed):
                            continue
                        out.setdefault(s, []).append({"d": d, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b.get("v", 0),
                                                      "vw": b.get("vw"), "n": b.get("n")})
                token = r.get("next_page_token")
                if not token:
                    break
        for s in out:
            seen = {}
            for b in out[s]:
                seen[b["d"]] = b
            out[s] = [seen[d] for d in sorted(seen)]
        return out

    def intraday_bars(self, symbols, day: date, now: datetime):
        from ..skill_trader import fetch_bars
        start = datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY)
        raw = fetch_bars(self.api, symbols, start, now.astimezone(timezone.utc), "iex")
        self.calls.append({"endpoint": "/v2/stocks/bars 5Min iex", "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        out = {}
        for s, bs in raw.items():
            done = []
            for b in sorted(bs, key=lambda x: x["t"]):
                t = datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
                if t + timedelta(minutes=5) > now:
                    continue
                et = t.astimezone(NY)
                if et.date() != day:
                    continue
                done.append({"t": b["t"], "start": et.replace(tzinfo=None), "hm": et.strftime("%H:%M"), "o": b["o"], "h": b["h"],
                             "l": b["l"], "c": b["c"], "v": b.get("v", 0)})
            out[s] = done
        return out

    def assets(self):
        r = self.api.call("GET", "/v2/assets?" + urllib.parse.urlencode({"status": "active", "asset_class": "us_equity"}))
        self.calls.append({"endpoint": "/v2/assets", "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        return {a["symbol"]: {k: a.get(k) for k in ("id", "symbol", "name", "exchange", "status", "tradable", "shortable", "easy_to_borrow",
                                                     "fractionable", "class")} for a in r}

    def news(self, sym, since: datetime, limit=10):
        try:
            r = self._get("/v1beta1/news", {"symbols": sym, "start": since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": limit})
        except Exception as e:  # noqa: BLE001 - news is evidence, not a requirement
            return {"error": f"{type(e).__name__}: {str(e)[:80]}", "items": []}
        items = []
        for it in r.get("news") or []:
            syms = it.get("symbols") or []
            if sym in syms and len(syms) <= 3:
                items.append({"time": it.get("created_at"), "headline": (it.get("headline") or "")[:140], "source": it.get("source")})
        return {"items": items[:5]}


class OfflineData:
    """Bars from a dict or file, labelled. Used by tests, the demonstration and the history replay."""

    def __init__(self, daily, assets=None, intraday=None, label="SYNTHETIC", name="offline fixture"):
        self.daily, self._assets, self.intraday = daily, assets or {}, intraday or {}
        self.label, self.name, self.calls = label, name, []

    def daily_bars(self, symbols, start, now):
        today = now.astimezone(NY).date().isoformat()
        closed = now.astimezone(NY).hour * 60 + now.astimezone(NY).minute >= 16 * 60 + 15
        return {s: [b for b in self.daily[s] if b["d"] >= start and (b["d"] < today or (b["d"] == today and closed))]
                for s in symbols if s in self.daily}

    def intraday_bars(self, symbols, day, now):
        return {s: [b for b in self.intraday.get(s, []) if b["hm"] <= (now.astimezone(NY) - timedelta(minutes=5)).strftime("%H:%M")] for s in symbols}

    def assets(self):
        return self._assets

    def news(self, sym, since, limit=10):
        return {"items": [], "note": "offline: no news"}
