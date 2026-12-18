"""
research/shot_geometry_analysis.py

Extends the selection-effect mechanism test beyond xG using actual shot
geometry (distance-to-goal and shot angle), computed from StatsBomb's raw
location field -- something the paper's original pipeline never extracted.

This re-fetches events for the same three tournaments already used (2018 WC,
2022 WC, WWC 2023) rather than joining against existing parquets, so it's
self-contained and doesn't depend on file layout elsewhere in the repo.

Only applies to the late-game shot sample: penalty kicks are always taken
from a fixed spot, so distance/angle is ~constant for penalties and this
analysis wouldn't be meaningful there.

Run from repo root: python research/shot_geometry_analysis.py
Takes a similar amount of time to the original fetch (~30-60s for 192 matches).
"""

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats

# StatsBomb pitch: 120 (x) x 80 (y) yards. Goal center at (120, 40).
# Goal width ~8 yards -> posts at (120, 36) and (120, 44).
GOAL_X = 120.0
POST_1 = (120.0, 36.0)
POST_2 = (120.0, 44.0)


def shot_distance(x, y):
    return np.sqrt((GOAL_X - x) ** 2 + (40.0 - y) ** 2)


def shot_angle(x, y):
    """Angle (radians) subtended by the goal mouth at the shot location,
    via the law of cosines -- the standard geometric shot-angle definition
    used throughout the xG literature (e.g. Rathke 2017)."""
    a = np.sqrt((POST_1[0] - x) ** 2 + (POST_1[1] - y) ** 2)
    b = np.sqrt((POST_2[0] - x) ** 2 + (POST_2[1] - y) ** 2)
    c = 8.0  # goal width
    cos_angle = (a ** 2 + b ** 2 - c ** 2) / (2 * a * b)
    cos_angle = np.clip(cos_angle, -1, 1)  # guard floating-point drift
    return np.arccos(cos_angle)


def fetch_and_extract():
    tournaments = [(43, 106, "2022 WC"), (43, 3, "2018 WC"), (72, 107, "WWC 2023")]
    all_match_ids, match_meta = [], {}
    for comp, season, label in tournaments:
        url = f"https://raw.githubusercontent.com/statsbomb/open-data/master/data/matches/{comp}/{season}.json"
        data = json.loads(urllib.request.urlopen(url).read())
        for m in data:
            all_match_ids.append(m["match_id"])
            match_meta[m["match_id"]] = {
                "tournament": label,
                "stage": m["competition_stage"]["name"],
            }
        print(f"  {label}: {len(data)} matches")

    def fetch(mid):
        url = f"https://raw.githubusercontent.com/statsbomb/open-data/master/data/events/{mid}.json"
        try:
            return mid, json.loads(urllib.request.urlopen(url, timeout=20).read())
        except Exception:
            return mid, None

    print(f"Fetching events for {len(all_match_ids)} matches...")
    events_all = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        for mid, data in ex.map(fetch, all_match_ids):
            events_all[mid] = data

    late_shots = []
    for mid, events in events_all.items():
        if not events:
            continue
        meta = match_meta[mid]
        for e in events:
            if e.get("type", {}).get("name") != "Shot":
                continue
            shot = e["shot"]
            if shot.get("type", {}).get("name") == "Penalty":
                continue  # geometry not meaningful for fixed-spot penalties
            loc = e.get("location")
            if not loc:
                continue
            period, minute = e.get("period"), e.get("minute")
            is_late = (period in (1, 2) and minute >= 75) or period in (3, 4)
            if not is_late:
                continue
            x, y = loc[0], loc[1]
            late_shots.append({
                "match_id": mid,
                "tournament": meta["tournament"],
                "stage": meta["stage"],
                "is_knockout": int(meta["stage"] != "Group Stage"),
                "outcome": shot["outcome"]["name"],
                "is_goal": int(shot["outcome"]["name"] == "Goal"),
                "xg": shot.get("statsbomb_xg"),
                "x": x, "y": y,
                "distance": shot_distance(x, y),
                "angle_rad": shot_angle(x, y),
            })
    return pd.DataFrame(late_shots)


def compare_geometry(df):
    print(f"\nTotal late-game shots with location data: {len(df)}")
    ko = df[df.is_knockout == 1]
    gr = df[df.is_knockout == 0]

    print("\n=== DISTANCE to goal ===")
    print(f"Knockout: mean={ko.distance.mean():.2f} yd, SD={ko.distance.std():.2f}, n={len(ko)}")
    print(f"Group stage: mean={gr.distance.mean():.2f} yd, SD={gr.distance.std():.2f}, n={len(gr)}")
    d_ks, d_p = stats.ks_2samp(ko.distance, gr.distance)
    d_mw, d_mwp = stats.mannwhitneyu(ko.distance, gr.distance, alternative="two-sided")
    print(f"KS test: D={d_ks:.4f}, p={d_p:.4f}")
    print(f"Mann-Whitney: p={d_mwp:.4f}")

    print("\n=== ANGLE (radians; larger = better/easier chance) ===")
    print(f"Knockout: mean={ko.angle_rad.mean():.4f}, SD={ko.angle_rad.std():.4f}")
    print(f"Group stage: mean={gr.angle_rad.mean():.4f}, SD={gr.angle_rad.std():.4f}")
    a_ks, a_p = stats.ks_2samp(ko.angle_rad, gr.angle_rad)
    a_mw, a_mwp = stats.mannwhitneyu(ko.angle_rad, gr.angle_rad, alternative="two-sided")
    print(f"KS test: D={a_ks:.4f}, p={a_p:.4f}")
    print(f"Mann-Whitney: p={a_mwp:.4f}")

    print("\n=== Sanity check: does distance/angle predict goals in this sample? ===")
    # if these variables have basically no relationship to scoring here,
    # that would itself be worth knowing before reporting them as "shot quality"
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score
    X = df[["distance", "angle_rad"]].values
    y = df["is_goal"].values
    auc = cross_val_score(LogisticRegression(max_iter=1000), X, y, cv=5, scoring="roc_auc").mean()
    print(f"AUC predicting goal from distance+angle alone (5-fold CV): {auc:.4f}")
    print("(for reference: xG-alone baseline AUC on this sample was 0.807)")

    print("\n=== Interpretation guide ===")
    print("If distance is significantly GREATER (shots taken from further out) and/or")
    print("angle is significantly SMALLER (worse angle) for knockout shots, that IS")
    print("positive, direct evidence for the selection-effect mechanism -- report it")
    print("prominently, it would meaningfully strengthen the paper.")
    print("If neither is significant, this is a second independent null result on the")
    print("same question the xG-distribution test already asked -- report it as further")
    print("(not new) support for treating the mechanism as an open question, and note")
    print("that TWO independent measures of shot difficulty (xG and raw geometry) now")
    print("agree, which is itself worth a sentence -- it rules out xG-measurement-error")
    print("as an explanation for the earlier null result.")


if __name__ == "__main__":
    df = fetch_and_extract()
    compare_geometry(df)
    df.to_parquet("data/processed/late_shot_geometry.parquet", index=False)
    print("\nSaved to data/processed/late_shot_geometry.parquet")