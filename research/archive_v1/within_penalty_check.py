"""
research/within_penalty_check.py -- exploratory test INSIDE penalties (R2/R3 'best' tier)
    python research/within_penalty_check.py <path to StatsBomb events dir>
The events dir holds one JSON per match (open-data/data/events/<match_id>.json). Adapt EVENTS_GLOB if
your repo stores raw events elsewhere. Shootout kicks are period 5. Goal mouth: posts at y=36 and y=44,
centre y=40, bar at z=2.67. 'Central' = within the middle third of the goal width (|y-40| <= 1.33).
Prints placement share (central), miss types and off-target share, shootout vs in-game, with Wilson CIs + Fisher p.
"""
import sys, json, glob, os
import numpy as np, pandas as pd
from scipy import stats

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(float(c - m), 3), round(float(c + m), 3)

root = sys.argv[1]
rows = []
for f in glob.glob(os.path.join(root, "*.json")):
    for e in json.load(open(f)):
        if e.get("type", {}).get("name") != "Shot": continue
        sh = e.get("shot", {})
        if sh.get("type", {}).get("name") != "Penalty": continue
        el = sh.get("end_location") or [None, None, None]
        rows.append(dict(match=os.path.basename(f), period=e.get("period"), outcome=sh.get("outcome", {}).get("name"),
                         end_y=el[1] if len(el) > 1 else None, end_z=el[2] if len(el) > 2 else None))
d = pd.DataFrame(rows)
d["shootout"] = (d.period == 5).astype(int)
print(f"penalties found: {len(d)} (paper uses 202) | shootout {d.shootout.sum()} | in-game {(1-d.shootout).sum()}")
print("outcome counts:"); print(pd.crosstab(d.outcome, d.shootout).to_string())
print(f"end_location missing: {d.end_y.isna().sum()} of {len(d)}  <-- if large, placement test is not possible")

def compare(label, flag, sub):
    out = []
    for g, name in [(1, "shootout"), (0, "in-game")]:
        x = sub[sub.shootout == g]; k = int(flag[x.index].sum()); n = len(x)
        out.append((name, k, n, k / n if n else np.nan, wilson(k, n)))
    tab = [[out[0][1], out[0][2] - out[0][1]], [out[1][1], out[1][2] - out[1][1]]]
    p = stats.fisher_exact(tab)[1]
    print(f"\n{label}")
    for name, k, n, r, ci in out: print(f"  {name}: {k}/{n} = {r:.3f}  95% CI {ci}")
    print(f"  Fisher exact p = {p:.3f}   (exploratory; small n)")

pl = d.dropna(subset=["end_y"]).copy()
central = (pl.end_y - 40).abs() <= 1.33
compare("Central placement share (selection: do takers aim more centrally under pressure?)", central, pl)
miss = d[d.outcome != "Goal"].copy()
offt = miss.outcome.isin(["Off T", "Post", "Wayward"])
compare("Among MISSES: off-target / post / wayward share (execution failure) vs saved", offt, miss)