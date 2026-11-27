"""Row-level precision-recall curves on the sealed sim_t3_test3: clean rows plus consistent-takeover sessions.
Feature-set variants (not re-implemented baselines): X = four layer-1 statistics of [12], A, B (locked LightGBM), tuned stack.
    python paper/make_pr_curves.py"""
import sys
sys.path.insert(0, ".")
import json
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_curve, average_precision_score
from ten_layer_detector.layers.base import is_clean_session
from ten_layer_detector.splits import session_type
from ten_layer_detector.v4_study import Scorer, Split
from ten_layer_detector.v9_phase12 import XIE, with_xie
from ten_layer_detector.v9_stack import B, LOCKF, Stack
from ten_layer_detector.v9_kinematic_week3 import CFG, LOCK, load, splits_from, whole

dv, dt = with_xie(load("sim_t3_val")), with_xie(load("sim_t3_test3"))
tr, ca, va = splits_from(dv)
A = json.loads(LOCK.read_text())["sets"]["A"]
sp = whole(dt)
keep = [(s, f) for s, f in sp.items if is_clean_session(s) or session_type(s) == "consistent_takeover"]
ct = Split(keep, CFG)
models = {"X: layer-1 statistics of [12]": Scorer("lightgbm", list(XIE), CFG).fit(tr), "A: receiver and inertial": Scorer("lightgbm", A, CFG).fit(tr),
          "B: A + kinematic estimator (locked)": Scorer("lightgbm", B, CFG).fit(tr), "Stack, tuned": Stack(json.loads(LOCKF.read_text())["params"]).fit(tr)}
fig, ax = plt.subplots(figsize=(5.2, 4.2))
for name, m in models.items():
    ys, ss = [], []
    for (s, f), a in zip(ct.items, ct.active):
        sc = m.score(f[m.cols].to_numpy(float))
        ys.append(s["label"].to_numpy()[a]); ss.append(np.asarray(sc)[a])
    y, sc = np.concatenate(ys), np.concatenate(ss)
    p, r, _ = precision_recall_curve(y, sc)
    ax.plot(r, p, label=f"{name} (AP {average_precision_score(y, sc):.2f})")
ax.set_xlabel("recall (rows)"); ax.set_ylabel("precision (rows)"); ax.set_ylim(0, 1.02); ax.grid(alpha=.3); ax.legend(fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig("paper/figs/fig_pr_curves.pdf"); fig.savefig("paper/figs/fig_pr_curves.png", dpi=200)
print("ok")
