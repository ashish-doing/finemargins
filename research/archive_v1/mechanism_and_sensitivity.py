"""
research/mechanism_and_sensitivity.py

Three analyses flagged as missing by a second-round review:

1. xG DISTRIBUTION COMPARISON (the most important one). Model B / the CMH test
   showed conversion is unaffected by pressure at matched xG. This analysis
   tests the other half of the selection-effect claim directly: do knockout-
   stage shots actually have LOWER xG than group-stage shots (i.e. is pressure
   changing WHICH shots get taken)? If yes, that's positive evidence for
   selection, not just absence of evidence against conversion.

2. xG CALIBRATION CHECK. Tests whether StatsBomb's xG is well-calibrated in
   your specific late-game sample (predicted rate vs actual rate by decile).
   This matters because if xG itself is miscalibrated in high-pressure
   situations, it undermines using it as your matching variable.

3. SENSITIVITY ANALYSIS: MEN'S WC ONLY. Re-runs Model A on just 2018+2022 WC
   (n=138 penalties), dropping WWC 2023, to check the finding isn't an
   artifact of pooling different competitive levels.

Run from repo root: python research/mechanism_and_sensitivity.py
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict


def analysis_1_xg_distribution(late: pd.DataFrame):
    print("=== ANALYSIS 1: xG distribution, knockout vs group stage ===")
    ko = late.loc[late["is_knockout"] == 1, "xg"]
    gr = late.loc[late["is_knockout"] == 0, "xg"]

    print(f"Knockout: mean xG = {ko.mean():.4f}, SD = {ko.std():.4f}, n = {len(ko)}")
    print(f"Group stage: mean xG = {gr.mean():.4f}, SD = {gr.std():.4f}, n = {len(gr)}")

    # Two-sample KS test: are the two xG distributions different?
    ks_stat, ks_p = stats.ks_2samp(ko, gr)
    print(f"KS test: statistic = {ks_stat:.4f}, p = {ks_p:.4f}")

    # Mann-Whitney U as a robustness complement to KS (tests central tendency
    # specifically, less sensitive to shape differences than KS)
    mw_stat, mw_p = stats.mannwhitneyu(ko, gr, alternative="two-sided")
    print(f"Mann-Whitney U test: statistic = {mw_stat:.1f}, p = {mw_p:.4f}")

    if ko.mean() < gr.mean() and ks_p < 0.05:
        print("RESULT: knockout shots have significantly LOWER mean xG than group-stage")
        print("shots. This is positive, direct evidence for the selection-effect claim:")
        print("pressure appears to change which shots are attempted, not just fail to")
        print("change how they're converted. Report this prominently in Results/Discussion.")
    elif ks_p >= 0.05:
        print("RESULT: no significant difference in xG distributions. This means the")
        print("selection-effect account is NOT directly confirmed by this test — you")
        print("should soften the Discussion's selection-effect language accordingly,")
        print("or explicitly note this as an open question rather than a resolved one.")
    else:
        print("RESULT: knockout shots have HIGHER mean xG - unexpected direction, look")
        print("into this before writing it up; it complicates the simple selection story.")
    print()


def analysis_2_calibration_check(late: pd.DataFrame):
    print("=== ANALYSIS 2: xG calibration check (predicted vs actual, by decile) ===")
    df = late.copy()
    df["xg_decile"] = pd.qcut(df["xg"], q=10, duplicates="drop")
    calib = df.groupby("xg_decile", observed=True).agg(
        predicted_xg=("xg", "mean"),
        actual_rate=("is_goal", "mean"),
        n=("is_goal", "size"),
    )
    calib["diff"] = calib["actual_rate"] - calib["predicted_xg"]
    print(calib.to_string())
    mean_abs_diff = calib["diff"].abs().mean()
    print(f"\nMean absolute calibration error across deciles: {mean_abs_diff:.4f}")
    if mean_abs_diff < 0.03:
        print("xG appears reasonably well-calibrated in this sample — using it as the")
        print("stratification variable for the CMH test is well justified.")
    else:
        print("Noticeable miscalibration in at least some deciles — worth a sentence in")
        print("Limitations noting xG's own calibration is imperfect in this sample,")
        print("which is a caveat on using it as a clean matching variable.")
    print()


def analysis_3_sensitivity_mens_only(pen: pd.DataFrame):
    print("=== ANALYSIS 3: Sensitivity — Model A on men's WC only (drop WWC 2023) ===")
    mens = pen[pen["tournament"] != "WWC 2023"].copy()
    print(f"n = {len(mens)} penalties (2018 + 2022 WC only)")

    features = ["is_shootout", "is_sudden_death", "is_knockout", "stage_weight"]
    X = mens[features].values
    y = mens["is_goal"].values

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    model = LogisticRegression(max_iter=1000)
    probs = cross_val_predict(model, X, y, cv=cv, method="predict_proba")[:, 1]
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score(y, probs)
    print(f"AUC (men's WC only, 5-fold CV): {auc:.4f}")
    print(f"(full pooled sample, for comparison: AUC = 0.518)")

    shootout_rate = mens.loc[mens.is_shootout == 1, "is_goal"].mean()
    ingame_rate = mens.loc[mens.is_shootout == 0, "is_goal"].mean()
    print(f"Shootout conversion (men's only): {shootout_rate:.4f}")
    print(f"In-game conversion (men's only): {ingame_rate:.4f}")
    print(f"Gap: {(shootout_rate - ingame_rate)*100:.2f}pp (full pooled sample: -9.64pp)")
    print()
    print("If the AUC and gap here are close to the full-sample numbers, the finding")
    print("is stable to dropping WWC 2023 and you can state that stability explicitly")
    print("as a footnote or one sentence in Limitations. If they diverge substantially,")
    print("report that honestly — it would mean the pooled result is partly driven by")
    print("differences between the men's and women's competitions.")


if __name__ == "__main__":
    late = pd.read_parquet("data/processed/late_shot_features.parquet")
    pen = pd.read_parquet("data/processed/penalty_features.parquet")

    analysis_1_xg_distribution(late)
    analysis_2_calibration_check(late)
    analysis_3_sensitivity_mens_only(pen)