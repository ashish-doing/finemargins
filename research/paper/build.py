"""Rebuild both analysis samples from StatsBomb Open Data.  usage: python build.py <open-data/data>"""
import sys, json, pandas as pd
root = sys.argv[1]
COMPS = {"2018 WC": "43/3", "2022 WC": "43/106", "WWC 2023": "72/107"}
pens, late, total = [], [], 0
for tour, path in COMPS.items():
    for m in sorted(json.load(open(f"{root}/matches/{path}.json")), key=lambda x: x["match_id"]):
        mid, stage = m["match_id"], m["competition_stage"]["name"]
        kick = 0
        for e in sorted(json.load(open(f"{root}/events/{mid}.json")), key=lambda x: x["index"]):
            if e["type"]["name"] != "Shot": continue
            total += 1
            s = e["shot"]; end = s.get("end_location", [])
            pen = s["type"]["name"] == "Penalty"
            row = dict(tournament=tour, match_id=mid, stage=stage, period=e["period"], minute=e["minute"],
                       is_goal=int(s["outcome"]["name"] == "Goal"), outcome=s["outcome"]["name"],
                       xg=s["statsbomb_xg"], x=e["location"][0], y=e["location"][1],
                       end_y=end[1] if len(end) > 1 else None, end_z=end[2] if len(end) > 2 else None,
                       is_knockout=int(stage != "Group Stage"))
            if e["period"] == 5: kick += 1
            if pen:
                row["is_shootout"] = int(e["period"] == 5)
                row["is_sudden_death"] = int(e["period"] == 5 and kick >= 11)
                pens.append(row)
            elif e["period"] in (3, 4) or (e["period"] == 2 and e["minute"] >= 75):
                row["is_extra_time"] = int(e["period"] in (3, 4))
                late.append(row)
p, l = pd.DataFrame(pens), pd.DataFrame(late)
p.to_csv("penalties.csv", index=False); l.to_csv("late_shots.csv", index=False)
print("total shots", total, "| penalties", len(p), "shootout", p.is_shootout.sum(), "SD", p.is_sudden_death.sum(), "| late", len(l))
print(p.groupby(["tournament","is_shootout"]).is_goal.agg(["sum","count","mean"]))
print("late knockout", l.is_knockout.sum(), "goals", l.is_goal.sum(), "xg", round(l.xg.sum(),2))
print(l.stage.value_counts()); print("penalty xg", p.xg.describe().round(4).to_dict()); print("missing end_y", p.end_y.isna().sum())
