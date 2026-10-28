"""Figures for the paper draft. Numbers come from results/ and reports_v4, reports_v5 (all simulated except the real-flight rates)."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.linewidth": 0.6})
OUT = Path(__file__).parent / "figs"
ROOT = Path(__file__).parent.parent


def box(ax, x, y, w, h, text, fc="#eef3fa", ec="#33506f", fs=6.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015", fc=fc, ec=ec, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", lw=0.8, color="#33506f"))


def architecture():
    fig, ax = plt.subplots(figsize=(3.5, 3.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, 0.02, 0.84, 0.28, 0.12, "GNSS receiver\n(PVT, DOP, C/N0,\nclock, carrier)")
    box(ax, 0.36, 0.84, 0.28, 0.12, "IMU\n(accel., gyro,\nattitude)")
    box(ax, 0.70, 0.84, 0.28, 0.12, "Barometer\n(altitude)")
    layers = "Ten evidence layers\n1 time   2 signal quality   3 geometry\n4 multi-constellation   5 cross-sensor\n6 physical   7 carrier phase   8 temporal\n9 clock stability   10 learned fusion"
    box(ax, 0.02, 0.48, 0.96, 0.27, layers, fc="#e8f4ea", ec="#2f6b3a", fs=6.2)
    box(ax, 0.02, 0.28, 0.46, 0.14, "Causal score\n(20 features,\nper sample)")
    box(ax, 0.54, 0.28, 0.44, 0.14, "Persistence rule\n(k consecutive\nsamples)")
    box(ax, 0.54, 0.04, 0.44, 0.14, "ALARM", fc="#fdecea", ec="#9b2c2c")
    box(ax, 0.02, 0.04, 0.46, 0.14, "Threshold from\nclean flights\n(false-alarm budget)", fc="#fff6e0", ec="#8a6d1d")
    for x in (0.16, 0.50, 0.84):
        arrow(ax, x, 0.84, x, 0.74)
    arrow(ax, 0.25, 0.48, 0.25, 0.42)
    arrow(ax, 0.48, 0.35, 0.54, 0.35)
    arrow(ax, 0.76, 0.28, 0.76, 0.18)
    arrow(ax, 0.48, 0.11, 0.54, 0.11)
    fig.savefig(OUT / "architecture.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def nuisance():
    nz = json.loads((ROOT / "results/nuisance_v5.json").read_text())
    cal = json.loads((ROOT / "configs/sim_v5.json").read_text())["calibration_check_per_min"]
    fams = [("sat_drop>=1", "Satellite\ndrop"), ("sat_rise>=1", "Satellite\nrise"), ("hdop_jump>=0.2", "HDOP jump\n(>=0.2)")]
    real = [nz["real"]["rates"][k]["rate_per_min"] for k, _ in fams]
    lo = [nz["real"]["rates"][k]["lo"] for k, _ in fams]
    hi = [nz["real"]["rates"][k]["hi"] for k, _ in fams]
    orig = [nz["sim_fa2_clean"]["rates"][k]["rate_per_min"] for k, _ in fams]
    v4 = [nz["sim_v4_fahold"]["rates"][k]["rate_per_min"] for k, _ in fams]
    after = [cal[k]["sim"] for k, _ in fams]
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    w = 0.2
    xs = range(len(fams))
    ax.bar([x - 1.5 * w for x in xs], real, w, yerr=[[r - l for r, l in zip(real, lo)], [h - r for r, h in zip(real, hi)]], capsize=2, label="Real flights", color="#33506f")
    ax.bar([x - 0.5 * w for x in xs], orig, w, label="Original simulator", color="#9bb3cf")
    ax.bar([x + 0.5 * w for x in xs], v4, w, label="Harder simulator", color="#c9d6e6")
    ax.bar([x + 1.5 * w for x in xs], after, w, label="Calibrated simulator", color="#2f6b3a")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([n for _, n in fams])
    ax.set_ylabel("Events per minute")
    ax.set_ylim(0, 17)
    ax.legend(fontsize=6.5, frameon=False, loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "nuisance_rates.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def by_attack_type():
    t = json.loads((ROOT / "results/v4_test.json").read_text())["primary_M2_ensemble_0.25"]["main"]["per_type"]
    names = {"static": "Static", "step": "Step", "step_then_ramp": "Step-\nramp", "ramp_then_step": "Ramp-\nstep", "ramp": "Ramp", "dynamic_takeover": "Dynamic\ntakeover", "consistent_takeover": "Consistent\ntakeover"}
    order = ["static", "step", "step_then_ramp", "ramp_then_step", "ramp", "dynamic_takeover", "consistent_takeover"]
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    ax.bar(range(len(order)), [t[k] for k in order], color="#33506f")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([names[k] for k in order], fontsize=5.6)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Detection rate")
    for i, k in enumerate(order):
        ax.text(i, t[k] + 0.02, f"{t[k]:.2f}", ha="center", fontsize=6.5)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "detection_by_type.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    nuisance()
    by_attack_type()
    print("ok")
