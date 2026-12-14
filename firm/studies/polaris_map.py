"""Map every CUSIP held from the Feb 2016 filing on to a US ticker with OpenFIGI's free public mapping API (no key)."""
import json, os, sys, time, urllib.request

D = sys.argv[1]
f = json.load(open(os.path.join(D, "filings.json")))
cus = sorted({r["cusip"] for q in f if q["filed"] >= "2016-01-01" for r in q["rows"] if not r["putcall"]})
path = os.path.join(D, "cusip_map.json")
m = json.load(open(path)) if os.path.exists(path) else {}
todo = [c for c in cus if c not in m]
print("unique", len(cus), "to map", len(todo))
for k in range(0, len(todo), 10):
    batch = todo[k:k + 10]
    body = json.dumps([{"idType": "ID_CUSIP", "idValue": c, "exchCode": "US"} for c in batch]).encode()
    req = urllib.request.Request("https://api.openfigi.com/v3/mapping", data=body, headers={"Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.loads(r.read())
            break
        except Exception as e:  # noqa: BLE001
            time.sleep(15)
    else:
        print("failed batch", k); continue
    for c, x in zip(batch, res):
        d = (x.get("data") or [{}])[0]
        m[c] = {"ticker": d.get("ticker"), "name": d.get("name"), "type": d.get("securityType2") or d.get("securityType")}
    json.dump(m, open(path, "w"), indent=0)
    time.sleep(2.6)
print("mapped", sum(1 for v in m.values() if v.get("ticker")), "of", len(m))
