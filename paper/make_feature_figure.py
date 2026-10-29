"""How well each of the 20 per-sample features separates attacked rows from clean rows (simulated data).

Score per feature: AUC of |x - clean median| (two-sided), attacked rows after onset vs clean-session rows,
on b1_consumer_eval (seed 92000, never used for fitting). 0.5 = no separation, 1.0 = perfect."""
import warnings
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import rankdata
from ten_layer_detector.config import ProjectConfig
from ten_layer_detector.dataset import load_sessions
from ten_layer_detector.features import compute_features, available_features
from ten_layer_detector.v4_study import feature_sets
from ten_layer_detector.layers.base import is_clean_session

warnings.filterwarnings("ignore")
cfg = ProjectConfig.load("configs/sim_v5.json").detector
sess, _ = load_sessions("datasets/b1_consumer_eval")
rng = np.random.default_rng(0)
sess = [sess[i] for i in rng.permutation(len(sess))[:900]]
F = [compute_features(s, list(available_features(s)), cfg) for s in sess]
cols = feature_sets(list(F[0].columns))["S_v3"]
print(len(cols), cols)
clean = np.vstack([f[cols].to_numpy(float)[100:] for s, f in zip(sess, F) if is_clean_session(s)])
med = np.nanmedian(clean, axis=0)
def auc(pos, neg):
    x = np.concatenate([pos, neg]); x = x[np.isfinite(x)] if False else x
    ok = np.isfinite(pos); ok2 = np.isfinite(neg)
    pos, neg = pos[ok], neg[ok2]
    if len(pos) < 20 or len(neg) < 20: return np.nan
    r = rankdata(np.concatenate([pos, neg]))
    return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))
types = sorted({s["attack_type"].iloc[0] for s in sess if not is_clean_session(s)})
A = np.full((len(cols), len(types) + 1), np.nan)
neg_all = np.abs(clean - med)
sub = rng.choice(len(neg_all), min(60000, len(neg_all)), replace=False)
for ti, t in enumerate(types + ["ALL"]):
    rows = [f[cols].to_numpy(float)[s["label"].to_numpy() == 1] for s, f in zip(sess, F)
            if not is_clean_session(s) and (t == "ALL" or s["attack_type"].iloc[0] == t)]
    P = np.abs(np.vstack(rows) - med)
    for j in range(len(cols)):
        A[j, ti] = auc(P[:, j], neg_all[sub, j])
order = np.argsort(-A[:, -1])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.5), gridspec_kw={"width_ratios": [1, 1.5]})
a1.barh([cols[i] for i in order][::-1], A[order, -1][::-1], color="#1f77b4")
a1.axvline(0.5, color="k", lw=0.8, ls=":")
a1.set_xlim(0.4, 1.0); a1.set_xlabel("AUC, all attack types pooled"); a1.set_title("Each feature alone", fontsize=10)
im = a2.imshow(A[order][:, :-1], aspect="auto", cmap="viridis", vmin=0.5, vmax=1.0)
a2.set_xticks(range(len(types))); a2.set_xticklabels(types, rotation=35, ha="right", fontsize=8)
a2.set_yticks(range(len(cols))); a2.set_yticklabels([cols[i] for i in order], fontsize=8)
for i in range(len(cols)):
    for j in range(len(types)):
        v = A[order[i], j]
        if np.isfinite(v): a2.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=6.5, color="w" if v < 0.8 else "k")
a2.set_title("By attack type", fontsize=10)
fig.colorbar(im, ax=a2, fraction=0.03)
fig.suptitle("Single-feature separation of attacked from clean rows (AUC; 0.5 = none). Simulated data, consumer IMU, eval set.", fontsize=9)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig("paper/figs/feature_auc.png", dpi=160)
np.savetxt("results/feature_auc.csv", np.column_stack([A]), delimiter=",", header=",".join(types + ["ALL"]), comments="")
open("results/feature_auc_rows.txt", "w").write("\n".join(cols))
print("saved")
