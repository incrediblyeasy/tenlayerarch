"""Comparison figures from saved results (no retraining). Simulated data.

fig_baseline_comparison: results/baselines_tuned.json (sealed sim_t3_test4) -> detection (Wilson 95%), event-based false-alarm
ratio FAR_event = FP/(TP+FP) in % (Wilson 95%), delay median and p90. fig_delay_far_tradeoff: Table V values (older validation).
    python paper/make_journal_plots.py"""
import json, sys
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, ".")
from ten_layer_detector.metrics import wilson_interval

R = json.loads(Path("results/baselines_tuned.json").read_text())
NAMES = [("B_default", "Set B (ours), default"), ("B_tuned", "Set B (ours), tuned"), ("Xie12", "Layer-1 stats of [12], tuned"), ("Gormus13", "Features of [13], tuned"), ("KF14", "Kalman innovation [14]")]
lab = [n for _, n in NAMES]; y = np.arange(len(NAMES)); col = ["#1f6f5c", "#4c9a86"] + ["#9aa5b8"] * 3


def wil(k, n):
    lo, hi = wilson_interval(int(k), int(n))
    return k / n - lo, hi - k / n


fig, ax = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
for j, (key, nm) in enumerate((("overall", "Overall detection"), ("consistent_takeover", "Consistent takeover"))):
    v, e = [], []
    for k, _ in NAMES:
        t = R[k]["test"]; b = t["overall"] if key == "overall" else t["by_type"][key]
        v.append(b["recall"]); e.append(wil(round(b["recall"] * b["n"]), b["n"]))
    ax[0].barh(y + (j - .5) * .38, v, .38, xerr=np.array(e).T, color=["#4c72b0", "#dd8452"][j], error_kw=dict(lw=.8, capsize=2), label=nm)
ax[0].set_yticks(y); ax[0].set_yticklabels(lab); ax[0].invert_yaxis(); ax[0].set_xlim(0, 1.05); ax[0].set_xlabel("detection rate (95% Wilson)"); ax[0].set_title("(a) Detection"); ax[0].legend(fontsize=8, loc="lower right")
far, e = [], []
for k, _ in NAMES:
    t = R[k]["test"]; o = t["overall"]; tp = round(o["recall"] * o["n"]); fp = t["fa_events"]
    p = fp / (tp + fp); lo, hi = wilson_interval(fp, tp + fp)
    far.append(100 * p); e.append((100 * (p - lo), 100 * (hi - p)))
ax[1].barh(y, far, .6, xerr=np.array(e).T, color=col, error_kw=dict(lw=.8, capsize=2))
ax[1].set_xlabel("event-based false-alarm ratio FP/(TP+FP), % (95% Wilson)"); ax[1].set_title("(b) False alarms")
for i, (k, _) in enumerate(NAMES):
    ax[1].text(far[i] + e[i][1] + .4, i, f"{R[k]['test']['fa_per_hour']:.2f}/h", va="center", fontsize=7, color="#444")
med = [R[k]["test"]["overall"]["delay_median_s"] for k, _ in NAMES]; p90 = [R[k]["test"]["overall"]["delay_p90_s"] for k, _ in NAMES]
ax[2].barh(y, med, .6, color=col); ax[2].scatter(p90, y, marker="|", s=200, color="k", zorder=3, label="90th percentile")
ax[2].set_xlabel("detection delay (s): bar median, tick 90th percentile"); ax[2].set_title("(c) Delay"); ax[2].legend(fontsize=7)
for a in ax: a.grid(axis="x", alpha=.3)
fig.tight_layout(); fig.savefig("paper/figs/fig_baseline_comparison.pdf"); fig.savefig("paper/figs/fig_baseline_comparison.png", dpi=200)

# delay against false alarms per hour (Table V values; lower left is better)
ROWS = [("Ten-layer (ours)", 1.1, .34), ("+ drift-corr. residual", 1.5, .62), ("+ strapdown", 1.3, .65), ("+ Xie layer-1", 1.1, .72), ("XGBoost [13], our feat.", 2.1, .82),
        ("XGBoost, receiver", 4.4, 1.06), ("LightGBM, receiver", 3.6, 1.42), ("Kalman innovation", 1.3, .79), ("Direct comparison", .8, 1.01), ("Two-layer [12]", 3.1, .86)]
fig2, a2 = plt.subplots(figsize=(5.2, 3.8))
for i, (n, dl, fa) in enumerate(ROWS):
    a2.scatter(fa, dl, s=40, color="#1f6f5c" if i == 0 else "#9aa5b8", zorder=3)
    a2.annotate(n, (fa, dl), fontsize=6.5, xytext=(4, 3), textcoords="offset points")
a2.set_xscale("log"); a2.set_xlabel("false alarms per hour (log scale)"); a2.set_ylabel("median detection delay (s)"); a2.grid(alpha=.3)
fig2.tight_layout(); fig2.savefig("paper/figs/fig_delay_far_tradeoff.pdf"); fig2.savefig("paper/figs/fig_delay_far_tradeoff.png", dpi=200)
