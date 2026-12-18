"""Download only the StatsBomb Open Data files this paper uses (3 match lists + 192 event files).
usage: python fetch_data.py <output folder>      e.g.  python fetch_data.py ../../../sb-data
Pinned to statsbomb/open-data commit 4b73468fc5b0f1950f9f66fada70ad3a4f9327cb. Skips files that already exist.
Data: StatsBomb Open Data (https://github.com/statsbomb/open-data), under the StatsBomb Public Data User Agreement."""
import sys, json, pathlib, urllib.request
from concurrent.futures import ThreadPoolExecutor
SHA = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
BASE = f"https://raw.githubusercontent.com/statsbomb/open-data/{SHA}/data"
out = pathlib.Path(sys.argv[1])
def get(rel):
    p = out / rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{BASE}/{rel}", timeout=120) as r: p.write_bytes(r.read())
    return p
ids = []
for rel in ["matches/43/3.json", "matches/43/106.json", "matches/72/107.json"]:
    ids += [m["match_id"] for m in json.load(open(get(rel), encoding="utf8"))]
print(len(ids), "matches")
with ThreadPoolExecutor(8) as ex: list(ex.map(lambda i: get(f"events/{i}.json"), ids))
print("done ->", out)
