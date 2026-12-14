# Live updater (`tools/live`)

One small process on the owner's Mac that keeps the data behind every Financial Brain tab fresh, so no tab needs a
manual refresh. It only reads: paper accounts only, no order is placed, changed or cancelled, no strategy or risk
limit is changed, no key is added, copied or stored.

## What it reads, and how often

| Source | When | What |
|---|---|---|
| Alpaca **paper** accounts (long-term, day trader) | every 60 s while the US market is open, every 5 min otherwise | account (equity, day P&L, cash), positions, open orders and today's orders. GET on an exact allow-list of four paths, paper host only. No ids or account numbers are kept. |
| GitHub Actions | every 5 min | the three run lists the home page and Performance view use, with ETags (a 304 costs nothing against the hourly limit) |
| The repo | every 5 min | `git fetch --depth 1` into a shallow, sparse copy (only the files the tabs read). Heavy work (mirroring dashboards, rebuilding notes and limits) runs only when there is a new commit. |
| Risk limits | on each new commit | the front matter of `02 - Risk Limits.md`, read only |

Market hours come from Alpaca's clock when a paper key is present, otherwise from the NYSE 2026-2027 calendar
(holidays and 1 pm closes) in `market.py`.

Keys: `APCA_API_KEY_ID`/`APCA_API_SECRET_KEY` (long-term) and `APCA_DT_KEY_ID`/`APCA_DT_SECRET_KEY` (day trader)
from the environment, or the bots' own key files `~/.config/tradingbot/alpaca.json` and
`~/.config/tradingbot/alpaca_daytrader.json` (`{"key_id": "...", "secret": "..."}`). If none is there, the
accounts show "no data" with that reason and the dot is amber; nothing is invented.

## Where things go

Everything is under `~/Library/Application Support/FinancialBrain/live/`:

- `data/status.json`: heartbeat every 15 s, market state, and per source `ok`, `stale`, last good time, last error
- `data/alpaca.json`, `data/gh.json`, `data/risk.json`: the last good data of each source
- `data/vault.json` + `vault-out/`: the notes for the vault and their hashes
- `repo/`: the sparse copy of the repo; `logs/updater.log`: errors and changes (rotated at 1 MB)

The updater never writes inside the vault: the vault is on the Desktop, which macOS guards from background jobs.
The Obsidian host plugin `fb-home` (vault: `Home/host/fb-home`) does the vault side:

- hands the home page and the Performance view the files they used to fetch from GitHub (`Home/src/js/live.js`),
  and tells them when a source has new data, so they redraw themselves;
- copies the prepared notes into the vault in place, only when their text changed (`Live/`, and the dashboard
  folders that the Vault Galaxy `Bot/` mirror leaves out: `Research Loop`, `Go-Live`, `Desk`, `Risk Lock`,
  `Trade Lessons`); a `Bot/` file edited by hand is kept;
- shows **Last updated HH:MM:SS (Chicago time)** and a dot in the status bar of every tab, on top of every `.html`
  dashboard (which it opens as a tab), and in every note with an `fb-live` block;
- asks Vault Galaxy to refresh its `Bot/` mirror as soon as there is a new commit.

The dot: green fresh; amber older than 5 min in market hours (11 min otherwise) or a source failed and its last
good copy is shown, with the reason; red the updater has stopped (status says so, with the reason) or has had no
heartbeat for 90 s.

## Install, stop, restart

```bash
bash tools/live/install.sh                       # install or update, start now and at every login
launchctl bootout gui/$(id -u)/com.financialbrain.live                                   # stop
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.financialbrain.live.plist     # start again
bash tools/live/install.sh --remove              # remove the agent (data and notes stay)
```

launchd restarts it if it crashes (`KeepAlive`), runs it at low priority (`ProcessType Background`, `Nice 10`).

Tests: `python3 -m unittest tests.test_live` (no network; every source is faked).
