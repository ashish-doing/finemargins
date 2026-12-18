"""
research/xg_matched_analysis.py

Gap 5 — xG-matched shot comparison. Tests whether conversion rates differ
by pressure context (knockout vs group stage) WITHIN bins of equivalent
shot difficulty (xG). This is the mechanism check for the paper's core
claim: does pressure suppress conversion of equivalent-quality chances, or
only the volume/quality of chances created (selection effect)?

Run from repo root: python research/xg_matched_analysis.py

STEP 1 of this script just prints bin counts under two schemes so you can
pick sensible bins for YOUR actual data before running the real test —
don't skip straight to the CMH test without checking these numbers first.
"""

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------------------
# STEP 1 — diagnostic: how many shots actually land in each bin?
# ---------------------------------------------------------------------------

def diagnose_bins(late: pd.DataFrame):
    print("=== Bin diagnostic: FIXED thresholds (0-.1, .1-.3, .3-.6, .6+) ===")
    fixed_edges = [0, 0.1, 0.3, 0.6, 1.01]
    fixed_labels = ["0.0-0.1", "0.1-0.3", "0.3-0.6", "0.6+"]
    late = late.copy()
    late["xg_bin_fixed"] = pd.cut(late["xg"], bins=fixed_edges, labels=fixed_labels, right=False)
    print(pd.crosstab(late["xg_bin_fixed"], late["is_knockout"], margins=True))
    print()

    print("=== Bin diagnostic: QUANTILE-based (4 roughly equal-sized bins) ===")
    late["xg_bin_quantile"] = pd.qcut(late["xg"], q=4, duplicates="drop")
    print(pd.crosstab(late["xg_bin_quantile"], late["is_knockout"], margins=True))
    print()
    print("Look at the cell counts above. Any cell under ~15-20 is too sparse")
    print("for a reliable per-bin comparison. If the FIXED scheme has a very")
    print("thin 0.6+ row, switch BIN_SCHEME below to 'quantile' and rerun.")
    print("=" * 70)
    print()


# ---------------------------------------------------------------------------
# STEP 2 — the actual test, once you've picked a bin scheme
# ---------------------------------------------------------------------------

BIN_SCHEME = "quantile"


def build_bins(late: pd.DataFrame, scheme: str) -> pd.DataFrame:
    late = late.copy()
    if scheme == "fixed":
        edges = [0, 0.1, 0.3, 0.6, 1.01]
        labels = ["0.0-0.1", "0.1-0.3", "0.3-0.6", "0.6+"]
        late["xg_bin"] = pd.cut(late["xg"], bins=edges, labels=labels, right=False)
    elif scheme == "quantile":
        late["xg_bin"] = pd.qcut(late["xg"], q=4, duplicates="drop")
    else:
        raise ValueError("scheme must be 'fixed' or 'quantile'")
    return late


def per_bin_rates(late: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for xg_bin, grp in late.groupby("xg_bin", observed=True):
        for pressure_label, pressure_val in [("knockout", 1), ("group_stage", 0)]:
            sub = grp[grp["is_knockout"] == pressure_val]
            n = len(sub)
            goals = int(sub["is_goal"].sum())
            rate = goals / n if n > 0 else None
            rows.append({
                "xg_bin": str(xg_bin),
                "context": pressure_label,
                "n": n,
                "goals": goals,
                "conversion_rate": round(rate, 4) if rate is not None else None,
            })
    return pd.DataFrame(rows)


def cochran_mantel_haenszel(late: pd.DataFrame):
    """
    Tests for association between pressure (is_knockout) and outcome
    (is_goal), stratified by xG bin (controlling for shot difficulty).
    Uses scipy's StratifiedContingency (Cochran-Mantel-Haenszel test).

    Returns the test statistic and p-value. A non-significant result
    means: no evidence that pressure affects conversion once xG-matched
    difficulty is held constant — supports the selection-effect claim.
    """
    tables = []
    for xg_bin, grp in late.groupby("xg_bin", observed=True):
        # 2x2 table: rows = knockout(1)/group(0), cols = goal(1)/miss(0)
        table = pd.crosstab(grp["is_knockout"], grp["is_goal"])
        # CMH requires every stratum to be a full 2x2 table; skip degenerate strata
        if table.shape == (2, 2):
            tables.append(table.values)
        else:
            print(f"  [skipping bin {xg_bin}: not a full 2x2 table, "
                  f"likely missing a category — check bin sparsity]")

    if len(tables) < 2:
        return None  # not enough valid strata to run CMH meaningfully

    stacked = np.stack(tables, axis=-1)  # shape (2,2,n_strata)

    # scipy doesn't ship a one-call CMH test, so this implements the standard
    # CMH statistic directly (Mantel & Haenszel, 1959 formula).
    a = stacked[0, 0, :]
    b = stacked[0, 1, :]
    c = stacked[1, 0, :]
    d = stacked[1, 1, :]
    n = a + b + c + d

    numerator = (np.sum(a) - np.sum((a + b) * (a + c) / n)) ** 2
    # guard against any stratum with n=1, which would divide by zero
    denominator = np.sum([
        ((a[i] + b[i]) * (c[i] + d[i]) * (a[i] + c[i]) * (b[i] + d[i])) / (n[i]**2 * (n[i] - 1))
        for i in range(len(n)) if n[i] > 1
    ])

    chi2_cmh = numerator / denominator
    p_value = 1 - stats.chi2.cdf(chi2_cmh, df=1)

    return {"cmh_chi2": round(float(chi2_cmh), 4), "p_value": round(float(p_value), 4),
            "n_strata_used": len(tables)}


if __name__ == "__main__":
    late = pd.read_parquet("data/processed/late_shot_features.parquet")

    diagnose_bins(late)

    late_binned = build_bins(late, BIN_SCHEME)
    print(f"=== Using BIN_SCHEME = '{BIN_SCHEME}' ===\n")

    print("=== Per-bin conversion rates: knockout vs group stage ===")
    rates = per_bin_rates(late_binned)
    print(rates.to_string(index=False))
    print()

    print("=== Cochran-Mantel-Haenszel test (pressure vs conversion, controlling for xG bin) ===")
    cmh = cochran_mantel_haenszel(late_binned)
    if cmh is None:
        print("Not enough valid strata to run CMH — check bin sparsity above, "
              "try BIN_SCHEME = 'quantile' if using 'fixed', or vice versa.")
    else:
        print(cmh)
        if cmh["p_value"] > 0.05:
            print("\np > .05: no evidence pressure affects conversion once xG-matched —")
            print("this SUPPORTS the selection-effect interpretation.")
        else:
            print("\np < .05: pressure IS associated with conversion even at matched xG.")
            print("Report this honestly — it complicates the pure selection-effect story")
            print("and needs to be discussed as a genuine limitation/nuance, not hidden.")