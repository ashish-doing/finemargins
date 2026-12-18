"""
pipeline/stats_tests.py

Statistical robustness additions for the FineMargins paper (Gaps 2 and 3).
Drop this into pipeline/ alongside train_pressure_model.py and features.py.
Run AFTER pipeline/features.py has produced the two feature parquets —
this script recomputes the CV prediction arrays because metrics.json only
stores summary scalars (AUC, Brier), not the underlying probability
vectors that a hypothesis test needs.

Uses the exact same StratifiedKFold(5, shuffle=True, random_state=42)
setup as train_pressure_model.py, so the probs here are IDENTICAL to what
produced your reported cv_auc values — this is not a re-derivation with
different assumptions, it's the same CV run, captured this time.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict


# ---------------------------------------------------------------------------
# GAP 2 — DeLong test for two correlated ROC AUCs on the same outcomes
# ---------------------------------------------------------------------------
# Implementation follows Sun & Xu (2014), "Fast Implementation of DeLong's
# Algorithm for Comparing the Areas Under Correlated Receiver Operating
# Characteristic Curves." IEEE Signal Processing Letters, 21(11), 1389-1393.
# This is the standard closed-form method. Note: I could not verify a real
# PyPI package called "delongpy" — don't cite that name in your methods
# section unless you've personally confirmed it exists and is what you used.
# This implementation is self-contained (numpy + scipy only).

def _compute_midrank(x):
    J = np.argsort(x)
    Z = x[J]
    N = len(x)
    T = np.zeros(N, dtype=float)
    i = 0
    while i < N:
        j = i
        while j < N and Z[j] == Z[i]:
            j += 1
        T[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    T2 = np.empty(N, dtype=float)
    T2[J] = T
    return T2


def _fast_delong(preds_sorted_transposed, label_1_count):
    m = label_1_count
    n = preds_sorted_transposed.shape[1] - m
    positive_examples = preds_sorted_transposed[:, :m]
    negative_examples = preds_sorted_transposed[:, m:]
    k = preds_sorted_transposed.shape[0]

    tx = np.empty([k, m], dtype=float)
    ty = np.empty([k, n], dtype=float)
    tz = np.empty([k, m + n], dtype=float)
    for r in range(k):
        tx[r, :] = _compute_midrank(positive_examples[r, :])
        ty[r, :] = _compute_midrank(negative_examples[r, :])
        tz[r, :] = _compute_midrank(preds_sorted_transposed[r, :])
    aucs = tz[:, :m].sum(axis=1) / m / n - float(m + 1) / (2 * n)
    v01 = (tz[:, :m] - tx[:, :]) / n
    v10 = 1.0 - (tz[:, m:] - ty[:, :]) / m
    sx = np.cov(v01)
    sy = np.cov(v10)
    delongcov = sx / m + sy / n
    return aucs, delongcov


def delong_roc_test(y_true, probs_a, probs_b):
    """
    Two-sided DeLong test comparing AUC(probs_a) vs AUC(probs_b) on the
    SAME outcomes y_true. This is a paired/correlated test — the correct
    choice here because Model B and the xG-alone baseline are scored
    against the identical 1,228 shots, not independent samples.

    Returns: auc_a, auc_b, z_statistic, p_value
    """
    y_true = np.asarray(y_true)
    order = np.argsort(-y_true)  # positives first
    y_sorted = y_true[order]
    label_1_count = int(y_sorted.sum())

    preds = np.vstack([
        np.asarray(probs_a)[order],
        np.asarray(probs_b)[order],
    ])
    aucs, delongcov = _fast_delong(preds, label_1_count)
    auc_a, auc_b = aucs[0], aucs[1]

    l = np.array([[1, -1]])
    var = l @ delongcov @ l.T
    z = (auc_a - auc_b) / np.sqrt(var[0, 0])
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    return float(auc_a), float(auc_b), float(z), float(p)


# ---------------------------------------------------------------------------
# GAP 3 — Minimum detectable AUC / post-hoc power, Hanley & McNeil method
# ---------------------------------------------------------------------------
# Hanley, J. A., & McNeil, B. J. (1982). "The Meaning and Use of the Area
# under a Receiver Operating Characteristic (ROC) Curve." Radiology, 143,
# 29-36. Closed-form SE of AUC — not a bootstrap simulation, an exact
# calculation under the method's normal-approximation assumptions (which
# hold reasonably well once n_pos, n_neg are both above ~30, as here).

def hanley_mcneil_se(auc, n_pos, n_neg):
    q1 = auc / (2 - auc)
    q2 = (2 * auc ** 2) / (1 + auc)
    var = (
        auc * (1 - auc)
        + (n_pos - 1) * (q1 - auc ** 2)
        + (n_neg - 1) * (q2 - auc ** 2)
    ) / (n_pos * n_neg)
    return np.sqrt(var)


def minimum_detectable_auc(n_pos, n_neg, alpha=0.05, power=0.80, null_auc=0.5):
    """
    Smallest AUC (above null_auc) detectable with the given power, found
    by searching candidate AUC values and checking:
        (AUC - null_auc) >= (z_alpha + z_power) * SE(AUC)
    SE is evaluated AT each candidate AUC, not just at the null — this is
    the more conservative, standard approach (see Obuchowski, 1994).
    """
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_power = stats.norm.ppf(power)
    for auc in np.arange(null_auc + 0.0005, 0.999, 0.0005):
        se = hanley_mcneil_se(auc, n_pos, n_neg)
        required_effect = (z_alpha + z_power) * se
        if (auc - null_auc) >= required_effect:
            return round(float(auc), 4)
    return None


if __name__ == "__main__":
    pen = pd.read_parquet("data/processed/penalty_features.parquet")
    late = pd.read_parquet("data/processed/late_shot_features.parquet")

    # ===================== GAP 2: DeLong test on Model B =====================
    features_b = ["xg", "is_knockout", "is_extra_time", "stage_weight", "minutes_remaining"]
    X_b = late[features_b].values
    y_b = late["is_goal"].values

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    model_b = LogisticRegression(max_iter=1000)
    probs_b = cross_val_predict(model_b, X_b, y_b, cv=cv, method="predict_proba")[:, 1]
    probs_xg_baseline = late["xg"].values

    auc_b, auc_xg, z, p = delong_roc_test(y_b, probs_b, probs_xg_baseline)
    print("=== GAP 2: DeLong test — Model B vs xG-alone baseline ===")
    print(f"AUC Model B:        {auc_b:.4f}")
    print(f"AUC xG-alone:       {auc_xg:.4f}")
    print(f"z statistic:        {z:.4f}")
    print(f"p-value (2-sided):  {p:.4f}")
    print("Interpretation: if p > .05, the two AUCs are NOT distinguishable —")
    print("this SUPPORTS your claim that Model B adds no lift over xG alone.")
    print("If p < .05, report the direction honestly, even if it complicates the story.\n")

    # ================ GAP 3: minimum detectable AUC, Model A =================
    features_a = ["is_shootout", "is_sudden_death", "is_knockout", "stage_weight"]
    y_a = pen["is_goal"].values
    n_pos = int(y_a.sum())
    n_neg = int(len(y_a) - n_pos)

    mde = minimum_detectable_auc(n_pos, n_neg, alpha=0.05, power=0.80, null_auc=0.5)
    se_observed = hanley_mcneil_se(0.5183, n_pos, n_neg)
    se_null = hanley_mcneil_se(0.5, n_pos, n_neg)
    z_vs_null = (0.5183 - 0.5) / se_null
    p_vs_null = 2 * (1 - stats.norm.cdf(abs(z_vs_null)))

    print("=== GAP 3: Minimum detectable AUC — Model A, n=202 ===")
    print(f"n_pos (goals) = {n_pos}, n_neg (misses) = {n_neg}")
    print(f"Minimum AUC detectable at 80% power, alpha=.05: {mde}")
    print(f"SE at observed AUC (0.5183): {se_observed:.4f}")
    print(f"z (observed 0.5183 vs null 0.5): {z_vs_null:.4f}, p={p_vs_null:.4f}")
    print("Interpretation: your study could reliably detect an AUC of "
          f"~{mde} or higher. The observed 0.518 is statistically")
    print("indistinguishable from chance (p={:.2f}), which is the honest, correct finding —".format(p_vs_null))
    print("not evidence of a broken model. State the MDE explicitly as a limitation.")