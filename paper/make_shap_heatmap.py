"""SHAP summary and Spearman heatmap of the locked set B (simulated, sim_t3_val). Descriptive; no model is changed.
    python paper/make_shap_heatmap.py"""
import sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shap
from ten_layer_detector.v4_study import Scorer
from ten_layer_detector.v9_stack import B
from ten_layer_detector.v9_kinematic_week3 import CFG, load, splits_from

d = load("sim_t3_val")
tr, ca, va = splits_from(d)
sc = Scorer("lightgbm", B, CFG).fit(tr)
X = np.vstack([f[B].to_numpy(float)[a] for (s, f), a in zip(va.items, va.active)])
rng = np.random.default_rng(0)
X = X[rng.choice(len(X), 4000, replace=False)]
sv = shap.TreeExplainer(sc.model).shap_values(X)
sv = sv[1] if isinstance(sv, list) else sv
if sv.ndim == 3:
    sv = sv[..., 1]
plt.figure(figsize=(7, 6.5))
shap.summary_plot(sv, pd.DataFrame(X, columns=B), show=False, max_display=20)
plt.tight_layout(); plt.savefig("paper/figs/feature_shap.pdf", bbox_inches="tight"); plt.savefig("paper/figs/feature_shap.png", dpi=200, bbox_inches="tight"); plt.close()
imp = pd.Series(np.abs(sv).mean(0), index=B).sort_values(ascending=False)
print(imp.head(10).round(3).to_string())
Xt = np.vstack([f[B].to_numpy(float)[a] for (s, f), a in zip(tr.items, tr.active)])
Xt = Xt[rng.choice(len(Xt), min(len(Xt), 100000), replace=False)]
corr = pd.DataFrame(Xt, columns=B).corr(method="spearman").abs()
fig, ax = plt.subplots(figsize=(8.5, 7))
m = np.triu(np.ones_like(corr, bool))
im = ax.imshow(np.ma.array(corr.to_numpy(), mask=m), cmap="RdYlGn_r", vmin=0, vmax=1)
ax.set_xticks(range(len(B))); ax.set_xticklabels(B, rotation=90, fontsize=7); ax.set_yticks(range(len(B))); ax.set_yticklabels(B, fontsize=7)
fig.colorbar(im, label="Spearman |rho|"); ax.set_title("Pairwise Spearman |rho| of the 26 features of set B")
fig.tight_layout(); fig.savefig("paper/figs/feature_heatmap.pdf"); fig.savefig("paper/figs/feature_heatmap.png", dpi=200)
hi = [(a, b, round(corr.loc[a, b], 2)) for i, a in enumerate(B) for b in B[i + 1:] if corr.loc[a, b] > 0.85]
print("pairs above 0.85 in B:", hi)
