"""
research/revision_checks.py  -- post-review checks (run from repo root)
    python research/revision_checks.py
Needs: data/processed/penalty_features.parquet, data/processed/late_shot_features.parquet
Prints 4 blocks: (1) shootout-vs-in-game gap test + CI, (2) gap-by-tournament interaction,
(3) AUC ceiling for a shootout-flag model, (4) Mantel-Haenszel odds ratio + 95% CI at matched xG.
"""
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

pen = pd.read_parquet("data/processed/penalty_features.parquet")
late = pd.read_parquet("data/processed/late_shot_features.parquet")

# ---------- (1) gap test ----------
s = pen[pen.is_shootout == 1].is_goal; i = pen[pen.is_shootout == 0].is_goal
gs, ns, gi, ni = int(s.sum()), len(s), int(i.sum()), len(i)
ps, pi_ = gs / ns, gi / ni
tab = [[gs, ns - gs], [gi, ni - gi]]
chi2, p_chi, _, _ = stats.chi2_contingency(tab, correction=False)
_, p_fisher = stats.fisher_exact(tab)
se = np.sqrt(ps * (1 - ps) / ns + pi_ * (1 - pi_) / ni)
gap = ps - pi_
print("=== (1) Gap test: shootout vs in-game ===")
print(f"shootout {gs}/{ns} = {ps:.4f} | in-game {gi}/{ni} = {pi_:.4f} | gap = {gap*100:.2f} pp")
print(f"chi2 = {chi2:.3f}, p = {p_chi:.4f} | Fisher exact p = {p_fisher:.4f}")
print(f"95% CI for gap (Wald): [{(gap-1.96*se)*100:.1f}, {(gap+1.96*se)*100:.1f}] pp")

# ---------- (2) gap x tournament interaction (LR test) ----------
def nll(X, y):
    m = LogisticRegression(penalty=None, max_iter=5000).fit(X, y)
    p = m.predict_proba(X)[:, 1]
    return -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
T = pd.get_dummies(pen.tournament, drop_first=True).astype(float).values
sh = pen[["is_shootout"]].values.astype(float)
y = pen.is_goal.values
X0 = np.hstack([sh, T]); X1 = np.hstack([sh, T, sh * T])
lr = 2 * (nll(X0, y) - nll(X1, y)); df = T.shape[1]
print("\n=== (2) Does the GAP differ by tournament? (shootout x tournament LR test) ===")
print(f"LR chi2 = {lr:.3f}, df = {df}, p = {1 - stats.chi2.cdf(lr, df):.4f}  (large p = consistent gap)")

# ---------- (3) AUC ceiling ----------
print("\n=== (3) AUC ceiling for a model using only the shootout flag ===")
auc_flag = roc_auc_score(pen.is_goal, -pen.is_shootout)
print(f"in-sample AUC of the shootout flag alone = {auc_flag:.4f}  (paper's CV AUC for Model A = 0.518; MDE = 0.616)")
if "xg" in pen.columns:
    print("penalty xG summary (is it ~constant?):"); print(pen.xg.describe().round(4).to_string())

# ---------- (4) Mantel-Haenszel OR + CI at matched xG ----------
late = late.copy(); late["bin"] = pd.qcut(late.xg, 4, duplicates="drop")
A = B = C = D = 0.0; R = S = PR = PS_QR = QS = 0.0  # RGB variance terms
num = den = 0.0; sumP = sumPR_QS = sumQ = 0.0
tables = []
for _, g in late.groupby("bin", observed=True):
    a = ((g.is_knockout == 1) & (g.is_goal == 1)).sum(); b = ((g.is_knockout == 1) & (g.is_goal == 0)).sum()
    c = ((g.is_knockout == 0) & (g.is_goal == 1)).sum(); d = ((g.is_knockout == 0) & (g.is_goal == 0)).sum()
    tables.append((a, b, c, d))
Rs = Ss = 0.0; sPR = sPS_QR = sQS = 0.0
for a, b, c, d in tables:
    n = a + b + c + d; r = a * d / n; s_ = b * c / n
    P = (a + d) / n; Q = (b + c) / n
    Rs += r; Ss += s_; sPR += P * r; sPS_QR += P * s_ + Q * r; sQS += Q * s_
or_mh = Rs / Ss
var_ln = sPR / (2 * Rs ** 2) + sPS_QR / (2 * Rs * Ss) + sQS / (2 * Ss ** 2)
lo, hi = np.exp(np.log(or_mh) - 1.96 * np.sqrt(var_ln)), np.exp(np.log(or_mh) + 1.96 * np.sqrt(var_ln))
print("\n=== (4) Mantel-Haenszel common odds ratio, knockout vs group stage, matched on xG quartile ===")
print(f"strata (a,b,c,d) = {[tuple(int(x) for x in t) for t in tables]}")
print(f"OR_MH = {or_mh:.3f}, 95% CI [{lo:.3f}, {hi:.3f}]")
print("Reading: CI contains 1 = no detectable effect; the CI ends are the largest effects you can NOT exclude.")