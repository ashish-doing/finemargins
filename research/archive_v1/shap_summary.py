"""
research/shap_summary.py

Summarizes the existing SHAP output (data/processed/penalty_shap.parquet)
for the paper's Results section: mean |SHAP| per feature (standard
importance ranking) and a sanity check that SHAP values sum correctly
(base + feature contributions = model's log-odds output), since
LinearExplainer's whole value proposition is exact additivity.

Run from repo root: python research/shap_summary.py
"""

import numpy as np
import pandas as pd


def logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


if __name__ == "__main__":
    df = pd.read_parquet("data/processed/penalty_shap.parquet")

    shap_cols = ["shap_is_shootout", "shap_is_sudden_death", "shap_is_knockout", "shap_stage_weight"]

    print("=== Mean |SHAP| per feature (importance ranking) ===")
    importance = df[shap_cols].abs().mean().sort_values(ascending=False)
    for feat, val in importance.items():
        print(f"  {feat:25s} {val:.4f}")
    print()

    print("=== Mean SHAP (signed — shows direction, not just magnitude) ===")
    signed = df[shap_cols].mean().sort_values(key=lambda s: s.abs(), ascending=False)
    for feat, val in signed.items():
        direction = "pushes toward GOAL" if val > 0 else "pushes toward MISS"
        print(f"  {feat:25s} {val:+.4f}  ({direction})")
    print()

    print("=== Additivity check: base + sum(shap) should equal logit(model_prob) ===")
    df["shap_sum_plus_base"] = df[shap_cols].sum(axis=1) + df["shap_base"]
    df["logit_model_prob"] = logit(df["model_prob"])
    df["additivity_diff"] = (df["shap_sum_plus_base"] - df["logit_model_prob"]).abs()
    max_diff = df["additivity_diff"].max()
    mean_diff = df["additivity_diff"].mean()
    print(f"  Max |difference| across all 202 kicks: {max_diff:.6f}")
    print(f"  Mean |difference|: {mean_diff:.6f}")
    if max_diff < 1e-3:
        print("  PASS — SHAP values are exactly additive, as expected for LinearExplainer.")
        print("  Safe to report mean |SHAP| ranking above as exact, not approximate.")
    else:
        print("  WARNING — additivity doesn't hold as expected. Check shap_base's units")
        print("  (log-odds vs probability space) before reporting these numbers in the paper.")
    print()

    print("=== Unique feature-value combinations (context) ===")
    context_cols = ["is_shootout", "is_sudden_death", "is_knockout", "stage_weight"]
    combos = df[context_cols].drop_duplicates()
    print(f"  {len(combos)} distinct pressure-context combinations across 202 kicks")
    print("  (identical SHAP values across kicks sharing a combination is expected —")
    print("  LinearExplainer's attribution depends only on feature values, not on xg,")
    print("  player, or outcome, since Model A never sees those as features.)")