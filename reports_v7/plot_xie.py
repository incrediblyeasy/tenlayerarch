"""Paper figures for the Xie comparison (simulated validation data). Reads results/v7_xie_val.json and results/v7_gormus_val.json."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

X = json.load(open("results/v7_xie_val.json"))
G = json.load(open("results/v7_gormus_val.json"))["arms"]["R0"]
OUT = "reports_v7/figures_xie/"
C = {"R0": "#2a78d6", "XC": "#eb6834", "XL1": "#1baf7a", "XL2": "#6250d6"}
INK, MUTED = "#1a1a19", "#6b6a63"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "savefig.dpi": 300})
NAMES = {"R0": "Ours (R0)", "XC": "Xie cascade", "XL1": "Xie Layer 1", "XL2": "Xie Layer 2"}

def save(fig, n):
    fig.savefig(OUT + n + ".pdf", bbox_inches="tight"); fig.savefig(OUT + n + ".png", bbox_inches="tight"); plt.close(fig)

# Fig 1: detection by attack type
types = sorted(X["arms"]["XC"]["val"]["per_type"])
vals = {"R0": [G["val"]["per_type"][t]["rate"] for t in types], "XC": [X["arms"]["XC"]["val"]["per_type"][t] for t in types], "XL1": [X["arms"]["XL1"]["val"]["per_type"][t] for t in types]}
fig, ax = plt.subplots(figsize=(7.2, 3.2))
w, x = 0.26, np.arange(len(types))
for i, k in enumerate(vals):
    ax.bar(x + (i - 1) * (w + 0.02), vals[k], w, color=C[k], label=NAMES[k])
ax.set_xticks(x, [t.replace("_", " ") for t in types], rotation=20, ha="right")
ax.set_ylabel("Session detection rate"); ax.set_ylim(0, 1.05); ax.yaxis.grid(True, color="#e3e2dc", lw=.6); ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.14))
ax.set_title("Detection by attack type, simulated validation sessions", loc="left", y=1.14, fontsize=9, color=MUTED)
save(fig, "fig1_detection_by_type")

# Fig 2: detection vs false alarms
pts = {"R0": (G["fahold"]["fa_per_hour"], G["fahold"]["upper95"], G["val"]["detection"]["rate"])}
for k in ("XC", "XL1", "XL2"):
    r = X["arms"][k]; pts[k] = (r["fahold"]["fa_per_hour"], r["fahold"]["fa_upper95"], r["val"]["detection"])
fig, ax = plt.subplots(figsize=(5.4, 3.4))
ax.axvline(1.0, color=MUTED, ls="--", lw=1); ax.text(1.08, 0.04, "1 FA/h limit", color=MUTED, fontsize=8)
for k, (fa, up, d) in pts.items():
    if k == "XL2":
        ax.plot(fa, d, "o", ms=13, mfc="none", mec=C[k], mew=1.5)
        ax.annotate("Xie Layer 2 (ring, overlaps cascade)", (fa, d), textcoords="offset points", xytext=(-10, -22), fontsize=8.5, color=INK, ha="right")
        continue
    ax.errorbar(fa, d, xerr=[[0], [up - fa]], fmt="o", ms=7, color=C[k], mec="white", mew=1.2, capsize=3, elinewidth=1.2)
    ax.annotate(NAMES[k], (fa, d), textcoords="offset points", xytext=(8, 8), fontsize=8.5, color=INK)
ax.set_xscale("log"); ax.set_xlim(0.3, 400); ax.set_ylim(0, 1.0)
ax.set_xlabel("False alarms per clean hour (fahold; bar = upper 95% bound)"); ax.set_ylabel("Detection rate (validation)")
ax.yaxis.grid(True, color="#e3e2dc", lw=.6); ax.set_axisbelow(True)
save(fig, "fig2_detection_vs_false_alarms")

# Fig 3: paper-style test
fig, ax = plt.subplots(figsize=(4.6, 3.2))
cases = list(X["paper_test"]); arms = ["XC", "XL1"]
for i, a in enumerate(arms):
    d = [X["paper_test"][c][a]["detection"] for c in cases]
    lo = [d[j] - X["paper_test"][c][a]["ci95"][0] for j, c in enumerate(cases)]; hi = [X["paper_test"][c][a]["ci95"][1] - d[j] for j, c in enumerate(cases)]
    ax.bar(np.arange(len(cases)) + (i - .5) * 0.36, d, 0.34, color=C[a], label=NAMES[a], yerr=[lo, hi], error_kw={"lw": 1, "ecolor": INK, "capsize": 2})
ax.set_xticks(range(len(cases)), ["9 m offset", "27 m offset"]); ax.set_ylabel("Detection rate"); ax.set_ylim(0, 1.05)
ax.yaxis.grid(True, color="#e3e2dc", lw=.6); ax.set_axisbelow(True); ax.legend(frameon=False, loc="upper left")
ax.set_title("Ramp-and-step test on injected clean sessions (n=1200)", loc="left", fontsize=9, color=MUTED)
save(fig, "fig3_paper_style_test")
