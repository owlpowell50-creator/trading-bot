"""Download every 13F information table of CIK 1582968 into the polaris folder as JSON rows. User agent from env."""
import json, os, re, sys, time, urllib.request

D = sys.argv[1]
UA = os.environ["SEC_EDGAR_USER_AGENT"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


sub = json.load(open(os.path.join(D, "sub.json")))
r = sub["filings"]["recent"]
out = []
for i, form in enumerate(r["form"]):
    if not form.startswith("13F"):
        continue
    acc = r["accessionNumber"][i].replace("-", "")
    idx = json.loads(get(f"https://www.sec.gov/Archives/edgar/data/1582968/{acc}/index.json"))
    time.sleep(0.25)
    xmls = [it["name"] for it in idx["directory"]["item"] if it["name"].endswith(".xml") and it["name"] != "primary_doc.xml"]
    if not xmls:
        print("no table", r["accessionNumber"][i]); continue
    s = get(f"https://www.sec.gov/Archives/edgar/data/1582968/{acc}/{xmls[0]}")
    time.sleep(0.25)
    rows = []
    for blk in re.findall(r"<(?:\w+:)?infoTable>(.*?)</(?:\w+:)?infoTable>", s, re.S):
        g = lambda t: (re.search(rf"<(?:\w+:)?{t}>(.*?)</", blk, re.S) or [None, ""])[1].strip()  # noqa: E731
        rows.append({"name": g("nameOfIssuer"), "cls": g("titleOfClass"), "cusip": g("cusip").upper(),
                     "value": float(g("value") or 0), "putcall": g("putCall")})
    out.append({"filed": r["filingDate"][i], "period": r["reportDate"][i], "rows": rows})
    print(r["filingDate"][i], r["reportDate"][i], len(rows))
json.dump(out, open(os.path.join(D, "filings.json"), "w"))
