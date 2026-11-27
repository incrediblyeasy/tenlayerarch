"""PNG plots of the Xie and Spanghero validation results (simulated data). Reads results/v7_*_val.json.

    .venv/bin/python paper/make_v7_plots.py"""
import json
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("reports_v7")
g = json.loads(Path("results/v7_gormus_val.json").read_text())["arms"]["R0"]
R0 = {"det": g["val"]["detection"]["rate"], "ci": g["val"]["detection"]["ci95"], "ct": g["val"]["consistent_takeover"]["rate"],
      "weak": g["weak"]["detection"]["rate"], "fa": g["fahold"]["upper95"], "type": {t: v["rate"] for t, v in g["val"]["per_type"].items()}}


def norm_xie(r):
    v = r["val"]
    return {"det": v["detection"], "ci": v["detection_ci95"], "ct": v["consistent_takeover"], "weak": r["weak"]["detection"], "fa": r["fahold"]["fa_upper95"], "type": v["per_type"]}


def norm_sp(r):
    v = r["val"]
    return {"det": v["detection"]["rate"], "ci": v["detection"]["ci95"], "ct": v["consistent_takeover"]["rate"], "weak": r["weak"]["detection"]["rate"],
            "fa": r["fahold"]["upper95"], "type": {t: x["rate"] for t, x in v["per_type"].items()}}


def plot(name, title, arms, fname, note):
    arms = {**arms, "R0 (ours)": R0}
    labels = list(arms)
    cols = ["#9aa5b8"] * (len(labels) - 1) + ["#1f6f5c"]
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.2), gridspec_kw={"width_ratios": [1.1, 1, 1.5]})
    x = np.arange(len(labels)); w = 0.27
    for k, (key, lab, c) in enumerate((("det", "validation", None), ("weak", "weak validation", None), ("ct", "consistent takeover", None))):
        vals = [arms[a][key] for a in labels]
        b = ax[0].bar(x + (k - 1) * w, vals, w, label=lab, color=["#4c72b0", "#dd8452", "#55a868"][k])
        if key == "det":
            err = np.array([[arms[a]["det"] - arms[a]["ci"][0], arms[a]["ci"][1] - arms[a]["det"]] for a in labels]).T
            ax[0].errorbar(x + (k - 1) * w, vals, yerr=err, fmt="none", ecolor="k", capsize=2, lw=.8)
    ax[0].set_xticks(x); ax[0].set_xticklabels(labels, rotation=35, ha="right"); ax[0].set_ylim(0, 1.3)
    ax[0].set_ylabel("detection rate"); ax[0].set_title("Detection (95% interval on validation)"); ax[0].legend(fontsize=8, loc="upper center", ncol=3)
    fa = [arms[a]["fa"] for a in labels]
    ax[1].bar(x, fa, color=cols); ax[1].set_yscale("log"); ax[1].set_ylim(0.1, max(fa) * 4); ax[1].axhline(1.0, color="r", ls="--", lw=1)
    ax[1].text(-0.45, 1.1, "limit 1.0 / h", color="r", ha="left", fontsize=8)
    for i, v in enumerate(fa):
        ax[1].text(i, v * 1.1, f"{v:.2f}", ha="center", fontsize=8)
    ax[1].set_xticks(x); ax[1].set_xticklabels(labels, rotation=35, ha="right"); ax[1].set_ylabel("false alarms per clean hour, upper 95%")
    ax[1].set_title("False alarms (sim_v4_fahold)")
    types = sorted(R0["type"]); M = np.array([[arms[a]["type"].get(t, np.nan) for t in types] for a in labels])
    im = ax[2].imshow(M, vmin=0, vmax=1, cmap="viridis", aspect="auto")
    ax[2].set_xticks(range(len(types))); ax[2].set_xticklabels(types, rotation=35, ha="right"); ax[2].set_yticks(range(len(labels))); ax[2].set_yticklabels(labels)
    for i in range(len(labels)):
        for j in range(len(types)):
            ax[2].text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8, color="w" if M[i, j] < .6 else "k")
    ax[2].set_title("Detection by attack type (validation)"); fig.colorbar(im, ax=ax[2], fraction=.03)
    fig.suptitle(title + "  [simulated data, validation sets only]", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.01, note, fontsize=8, color="#444")
    fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig(OUT / fname, dpi=150); plt.close(fig)
    print("wrote", OUT / fname)


x = json.loads(Path("results/v7_xie_val.json").read_text())["arms"]
plot("xie", "Xie et al. two-layer method vs our detector", {k: norm_xie(v) for k, v in x.items()}, "xie_validation.png",
     "Budget arms not run: no threshold on the grid keeps calibration false alarms <= 0.5/h. Alarm rule: Xie's native decision, no persistence.")
s = json.loads(Path("results/v7_spanghero_val.json").read_text())["arms"]
plot("sp", "Spanghero local-oscillator check vs our detector", {k: norm_sp(v) for k, v in s.items() if k != "R0"}, "spanghero_validation.png",
     "External time cross-check not applicable (no external source in data). Simulated clock model is assumed, not measured.")
