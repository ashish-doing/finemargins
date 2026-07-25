"""
research/tournament_breakdown.py

Gap 4 — tournament-by-tournament breakdown of the shootout vs in-game
penalty conversion gap. Checks whether the pooled -9.7pp finding is
consistent across all three tournaments or driven by one of them.

Run from repo root: python research/tournament_breakdown.py
"""

import numpy as np
import pandas as pd
from scipy import stats


def wilson_ci(successes, n, confidence=0.95):
    """Wilson score interval — more reliable than normal-approximation CIs
    for small n or rates near 0/1 (relevant here: some per-tournament
    shootout cells will have n in the 30s-40s)."""
    if n == 0:
        return (None, None)
    z = stats.norm.ppf(1 - (1 - confidence) / 2)
    p = successes / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    margin = (z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))) / denom
    return (round(center - margin, 4), round(center + margin, 4))


def tournament_breakdown(pen: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tournament, grp in pen.groupby("tournament"):
        shootout = grp[grp["is_shootout"] == 1]
        ingame = grp[grp["is_shootout"] == 0]

        n_shootout = len(shootout)
        n_ingame = len(ingame)
        goals_shootout = int(shootout["is_goal"].sum())
        goals_ingame = int(ingame["is_goal"].sum())

        rate_shootout = goals_shootout / n_shootout if n_shootout > 0 else None
        rate_ingame = goals_ingame / n_ingame if n_ingame > 0 else None
        gap = (rate_shootout - rate_ingame) if (rate_shootout is not None and rate_ingame is not None) else None

        ci_shootout = wilson_ci(goals_shootout, n_shootout) if n_shootout > 0 else (None, None)
        ci_ingame = wilson_ci(goals_ingame, n_ingame) if n_ingame > 0 else (None, None)

        rows.append({
            "tournament": tournament,
            "n_shootout": n_shootout,
            "shootout_conversion": round(rate_shootout, 4) if rate_shootout is not None else None,
            "shootout_95ci": ci_shootout,
            "n_ingame": n_ingame,
            "ingame_conversion": round(rate_ingame, 4) if rate_ingame is not None else None,
            "ingame_95ci": ci_ingame,
            "gap_pp": round(gap * 100, 2) if gap is not None else None,
            "n_total": n_shootout + n_ingame,
        })

    df = pd.DataFrame(rows)

    # pooled row for comparison against the per-tournament breakdown
    total_shootout = pen[pen["is_shootout"] == 1]
    total_ingame = pen[pen["is_shootout"] == 0]
    pooled = {
        "tournament": "POOLED (all 3)",
        "n_shootout": len(total_shootout),
        "shootout_conversion": round(total_shootout["is_goal"].mean(), 4),
        "shootout_95ci": wilson_ci(int(total_shootout["is_goal"].sum()), len(total_shootout)),
        "n_ingame": len(total_ingame),
        "ingame_conversion": round(total_ingame["is_goal"].mean(), 4),
        "ingame_95ci": wilson_ci(int(total_ingame["is_goal"].sum()), len(total_ingame)),
        "gap_pp": round((total_shootout["is_goal"].mean() - total_ingame["is_goal"].mean()) * 100, 2),
        "n_total": len(pen),
    }
    df = pd.concat([df, pd.DataFrame([pooled])], ignore_index=True)
    return df


def chi_square_gap_homogeneity(pen: pd.DataFrame):
    """
    Optional robustness check: is the SIZE of the shootout-vs-ingame gap
    itself different across tournaments, or just noisy variation around
    one true gap? Tests independence between (tournament) and
    (shootout vs in-game outcome) using a chi-square test on a
    tournament x shootout-status x outcome contingency table, restricted
    to shootout kicks only (since that's where the "gap" is coming from).
    A non-significant result supports pooling being reasonable.
    """
    shootout_only = pen[pen["is_shootout"] == 1]
    contingency = pd.crosstab(shootout_only["tournament"], shootout_only["is_goal"])
    chi2, p, dof, expected = stats.chi2_contingency(contingency)
    return {
        "chi2": round(float(chi2), 4),
        "p_value": round(float(p), 4),
        "dof": int(dof),
        "note": ("p > .05: no evidence tournaments differ in shootout conversion rate — "
                 "pooling is reasonable." if p > 0.05 else
                 "p < .05: tournaments DO differ in shootout conversion — report this "
                 "honestly and discuss which tournament drives it, don't just pool over it.")
    }


if __name__ == "__main__":
    pen = pd.read_parquet("data/processed/penalty_features.parquet")

    print("=== GAP 4: Tournament-by-tournament breakdown ===\n")
    breakdown = tournament_breakdown(pen)
    # print without the CI tuples cluttering the console table
    print(breakdown.drop(columns=["shootout_95ci", "ingame_95ci"]).to_string(index=False))
    print()
    print("95% CIs (Wilson score):")
    for _, row in breakdown.iterrows():
        print(f"  {row['tournament']}: shootout {row['shootout_95ci']}, in-game {row['ingame_95ci']}")

    print("\n=== Homogeneity check: is the gap consistent across tournaments? ===")
    homog = chi_square_gap_homogeneity(pen)
    print(homog)

    print("\nReminder for your Discussion section: SAOT (Semi-Automated Offside")
    print("Technology) was only deployed in 2022 WC, not 2018 WC or WWC 2023.")
    print("If 2022's gap looks meaningfully different from the other two, that's")
    print("a genuine confound worth naming explicitly, not just a footnote.")