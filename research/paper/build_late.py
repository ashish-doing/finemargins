"""Late-shot sample for any regulation-time cut-off (used for the sensitivity check)."""
import json, sys, os, pandas as pd
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SB_DATA", "open-data/data")
def late(cut):
    rows=[]
    for path in ["43/3","43/106","72/107"]:
        for m in sorted(json.load(open(f"{ROOT}/matches/{path}.json")),key=lambda x:x["match_id"]):
            for e in sorted(json.load(open(f"{ROOT}/events/{m['match_id']}.json")),key=lambda x:x["index"]):
                if e["type"]["name"]!="Shot" or e["shot"]["type"]["name"]=="Penalty": continue
                if e["period"] in (3,4) or (e["period"]==2 and e["minute"]>=cut):
                    rows.append(dict(xg=e["shot"]["statsbomb_xg"],is_goal=int(e["shot"]["outcome"]["name"]=="Goal"),
                                     is_knockout=int(m["competition_stage"]["name"]!="Group Stage")))
    return pd.DataFrame(rows)
