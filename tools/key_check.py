"""Read-only check of the three Alpaca PAPER key pairs. GET only, paper host only; prints verdicts, never values."""
import json
import os
import sys
import urllib.error
import urllib.request

HOST = "https://paper-api.alpaca.markets"
PAIRS = {"theme-baskets": ("THEMES_APCA_KEY_ID", "THEMES_APCA_SECRET_KEY"),
         "long-term": ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"),
         "day-trader": ("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY")}


def get(path, key, sec):
    req = urllib.request.Request(HOST + path, method="GET",
                                 headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:  # a bad header value or network fault: the type only, its text could hold a value
        return type(e).__name__, None


IDS = ['ALPACA_API_THEMES_KEY', 'APCA_API_KEY_ID', 'THEMES_APCA_KEY_ID', 'APCA_DT_KEY_ID', 'ALPACA_API_KEY', 'APCA_THEMES_API_KEY', 'APCA_THEMES_API_KEY_ID', 'APCA_THEMES_KEY', 'APCA_THEMES_KEY_ID', 'APCA_THEMES_ID', 'APCA_THEMES_API_ID', 'APCA_THEMES_API', 'APCA_THEMES_KEYID', 'ALPACA_THEMES_API_KEY', 'ALPACA_THEMES_API_KEY_ID', 'ALPACA_THEMES_KEY', 'ALPACA_THEMES_KEY_ID', 'ALPACA_THEMES_ID', 'ALPACA_THEMES_API_ID', 'ALPACA_THEMES_API', 'ALPACA_THEMES_KEYID', 'APCA_THEME_API_KEY', 'APCA_THEME_API_KEY_ID', 'APCA_THEME_KEY', 'APCA_THEME_KEY_ID', 'APCA_THEME_ID', 'APCA_THEME_API_ID', 'APCA_THEME_API', 'APCA_THEME_KEYID', 'ALPACA_THEME_API_KEY', 'ALPACA_THEME_API_KEY_ID', 'ALPACA_THEME_KEY', 'ALPACA_THEME_KEY_ID', 'ALPACA_THEME_ID', 'ALPACA_THEME_API_ID', 'ALPACA_THEME_API', 'ALPACA_THEME_KEYID', 'THEMES_ALPACA_API_KEY', 'THEMES_ALPACA_API_KEY_ID', 'THEMES_ALPACA_KEY', 'THEMES_ALPACA_KEY_ID', 'THEMES_ALPACA_ID', 'THEMES_ALPACA_API_ID', 'THEMES_ALPACA_API', 'THEMES_ALPACA_KEYID', 'THEMES_KEY_ID', 'THEMES_API_KEY', 'THEMES_API_KEY_ID', 'THEME_KEY_ID', 'THEMES_APCA_API_KEY', 'THEMES_APCA_API_KEY_ID', 'THEMES_APCA_KEY', 'APCA_API_KEY', 'APCA_KEY_ID', 'APCA_API_THEMES_KEY_ID', 'APCA_API_KEY_ID_THEMES', 'APCA_THEMES_KEYS_ID', 'APCA_THEMES_KEY_IDS', 'APCA_THEMES', 'THEMES']
SECRETS = ['APCA_DT_SECRET_KEY', 'THEMES_APCA_SECRET_KEY', 'APCA_API_SECRET_KEY', 'APCA_THEMES_SECRET_KEY', 'ALPACA_SECRET_KEY', 'ALPACA_API_SECRET_KEY', 'ALPACA_API_SECRET', 'APCA_SECRET_KEY', 'APCA_THEMES_API_SECRET_KEY', 'APCA_THEMES_SECRET', 'ALPACA_THEMES_SECRET_KEY', 'THEMES_SECRET_KEY', 'THEMES_API_SECRET_KEY']


def names_check():
    from firm import themes
    long_term = json.load(open("state/reality/broker_long-term.json"))["account"]["created_at"]
    have = {n: os.environ.get(n, "").strip() for n in IDS + SECRETS}
    seen = {}
    print("== saved under these names:", ", ".join(n for n, v in have.items() if v))
    for i in IDS:
        k = have[i]
        if k and k != os.environ.get(i):
            print(f'   {i} has a stray space or line break')
        if not k:
            continue
        print(f"   {i} looks like a paper key ID: {k.startswith('PK')}")
        if not k.startswith("PK"):
            continue                       # anything else is not sent anywhere
        for n in SECRETS:
            if not have[n]:
                continue
            code, a = get("/v2/account", k, have[n])
            if code != 200:
                print(f"   {i} + {n}: REFUSED ({code})")
                continue
            pcode, pos = get("/v2/positions", k, have[n])
            seen[f"{i} + {n}"] = a.get("id")
            held = {x["symbol"] for x in pos or []}
            print(f"   {i} + {n}: ACCEPTED (200), status {a.get('status')}, positions held {len(held)}, "
                  f"is the long-term bot's account: {a.get('created_at') == long_term}, "
                  f"holdings all theme names: {bool(held) and held <= set(themes.ALL)}")
    print(f"== accepted pairs: {len(seen)}, different accounts: {len(set(seen.values()))}")


if sys.argv[1:] == ["names"]:
    names_check()
    raise SystemExit


raw = {b: tuple(os.environ.get(n, "") for n in names) for b, names in PAIRS.items()}
val = {b: tuple(x.strip() for x in v) for b, v in raw.items()}
acct = {}
for b, (k, s) in val.items():
    print(f"== {b}")
    for n, r, v in zip(PAIRS[b], raw[b], val[b]):
        print(f"   {n}: {'EMPTY' if not v else 'present'}{', has a stray space or line break' if v and r != v else ''}")
    if k:
        print(f"   key ID looks like: {'paper' if k.startswith('PK') else 'live' if k.startswith('AK') else 'neither a paper nor a live key ID'}")
    if not (k and s):
        print("   VERDICT: not tested (empty)")
        continue
    code, a = get("/v2/account", k, s)
    if code != 200:
        print(f"   VERDICT: REFUSED, GET /v2/account answered {code}")
        continue
    acct[b] = a
    pcode, pos = get("/v2/positions", k, s)
    print(f"   VERDICT: ACCEPTED, GET /v2/account answered 200, status {a.get('status')}, trading_blocked {a.get('trading_blocked')}, "
          f"account_blocked {a.get('account_blocked')}, positions held {len(pos) if pcode == 200 else pcode}")
    try:
        want = json.load(open(f"state/reality/broker_{b}.json"))["account"]["created_at"]
        print(f"   same account this bot used before: {a.get('created_at') == want}")
    except OSError:
        if pcode == 200:
            from firm import themes
            held = {p["symbol"] for p in pos}
            print(f"   holdings all belong to the theme baskets: {bool(held) and held <= set(themes.ALL)}")

print("== overlaps")
names = list(PAIRS)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        same = [w for w, j in (("key ID", 0), ("secret", 1)) if val[a][j] and val[a][j] == val[b][j]]
        print(f"   {a} / {b}: saved values shared: {', '.join(same) or 'none'}; same Alpaca account: "
              f"{acct[a].get('id') == acct[b].get('id') if a in acct and b in acct else 'not known'}")
bad = [b for b in names if b not in acct and all(val[b])]
for a in bad:            # a refused pair: does its key ID go with a secret saved under another bot's name?
    for b in names:
        if a != b and val[b][1]:
            print(f"   {a} key ID with {b} secret: {'accepted' if get('/v2/account', val[a][0], val[b][1])[0] == 200 else 'refused'}")
