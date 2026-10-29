"""Per-layer score traces for one clean and one spoofed simulated session (simulated data)."""
import sys, warnings
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ten_layer_detector.dataset import load_sessions
from ten_layer_detector.pipeline import TenLayerDetector
from ten_layer_detector.layers.base import is_clean_session

warnings.filterwarnings("ignore")
ATTACK = sys.argv[1] if len(sys.argv) > 1 else None
sess, _ = load_sessions("datasets/sim_dev")
clean = [s for s in sess if is_clean_session(s)]
att = [s for s in sess if not is_clean_session(s)]
print("attack types:", sorted({s["attack_type"].iloc[0] for s in att}))
train = clean[:40] + att[:80]
calib = clean[40:80]
det = TenLayerDetector().fit(train, calib)
print("not evaluated:", det.not_evaluated)
test_att = [s for s in att[80:] if ATTACK is None or s["attack_type"].iloc[0] == ATTACK][0]
test_clean = clean[80]
names = det.layer_names
rows = names + ["vote"]
fig, axes = plt.subplots(len(rows), 2, figsize=(11, 1.35 * len(rows)), sharex="col")
for col, (s, title) in enumerate([(test_clean, "Clean flight"), (test_att, f"Spoofed: {test_att['attack_type'].iloc[0]}")]):
    sc = det.score_session(s)
    t = s["t_gnss_s"].to_numpy(float)
    for r, n in enumerate(rows):
        ax = axes[r, col]
        y = np.where(np.isfinite(sc[n]), sc[n], np.nan)
        ax.plot(t, y, lw=0.8, color="#1f77b4")
        ax.axhline(det.thresholds[n], color="#d62728", lw=0.8, ls="--")
        if col == 1:
            ax.axvline(float(s["attack_onset_s"].dropna().iloc[0]) if s["attack_onset_s"].notna().any() else np.nan, color="k", lw=0.8, ls=":")
        if col == 0:
            ax.set_ylabel(n, fontsize=7, rotation=0, ha="right", va="center")
        ax.tick_params(labelsize=6)
    axes[0, col].set_title(title, fontsize=9)
    axes[-1, col].set_xlabel("time (s)", fontsize=8)
fig.suptitle("Layer scores (blue), clean-calibrated thresholds (red dashed), attack onset (dotted). Simulated data.", fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig("paper/figs/layer_scores.png", dpi=160)
print("saved")
