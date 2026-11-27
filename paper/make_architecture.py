"""Figure 1: threat scene (left) and detection pipeline (right), drawn with matplotlib shapes. python paper/make_architecture.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon, FancyArrowPatch

fig, ax = plt.subplots(figsize=(11, 5.4)); ax.set_xlim(0, 22); ax.set_ylim(0, 11); ax.axis("off")
G, R, BL, GR = "#2e7d5b", "#c0392b", "#2b5d8a", "#6b7280"


def box(x, y, w, h, t, fc="#eef3f8", ec=BL, fs=8, bold=False, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.15", fc=fc, ec=ec, lw=1.2, ls=ls))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")


def arrow(p, q, c="k", ls="-", lw=1.3):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, color=c, lw=lw, ls=ls))


def sat(x, y):
    ax.add_patch(Rectangle((x - .35, y - .18), .7, .36, fc="#d9a441", ec="k", lw=.8))
    for dx in (-1.0, .45):
        ax.add_patch(Rectangle((x + dx, y - .12), .55, .24, fc="#4a76b0", ec="k", lw=.6))
    ax.plot([x, x], [y - .18, y - .5], c="k", lw=.8)


# ---- left panel: scene
ax.text(5.2, 10.6, "Threat scene", ha="center", fontsize=10, fontweight="bold")
for x in (2.2, 5.2, 8.2):
    sat(x, 9.4)
ax.text(5.2, 10.05, "GNSS satellites", ha="center", fontsize=7.5)
ground = Rectangle((0.2, 0.5), 10.0, 0.6, fc="#c8b79a", ec="k", lw=.8); ax.add_patch(ground); ax.text(5.2, 0.8, "Earth's surface", ha="center", fontsize=7.5)
# spoofer
ax.add_patch(Polygon([[1.2, 1.1], [1.9, 1.1], [1.55, 2.4]], fc=R, ec="k", lw=.8)); ax.plot([1.55, 1.55], [2.4, 3.0], c="k"); ax.plot([1.2, 1.9], [3.0, 3.0], c="k")
ax.text(2.1, 1.55, "Ground spoofer", ha="left", fontsize=7.5, color=R)
# UAV
ux, uy = 6.2, 6.4
for dx in (-1.1, 1.1):
    ax.add_patch(Circle((ux + dx, uy + .55), .45, fc="#dde3ea", ec="k", lw=.8))
ax.plot([ux - 1.1, ux + 1.1], [uy + .55, uy + .55], c="k", lw=2)
ax.add_patch(Rectangle((ux - .6, uy - .25), 1.2, .6, fc="#eef3f8", ec="k", lw=1))
ax.text(ux + 1.9, uy + 1.15, "Quadrotor UAV", ha="left", fontsize=7.5)
for i, t in enumerate(("IMU", "Baro", "GNSS", "FC")):
    bx = ux - 2.05 + i * 1.12
    box(bx, uy - 1.45, .98, .55, t, fc="#fff8e6", ec="#b58900", fs=7)
    ax.plot([bx + .49, bx + .49], [uy - .9, uy - .25], c="#b58900", lw=.6)
ax.text(ux, uy - 1.75, "GCS command link (velocity setpoints)", ha="center", fontsize=6.5, color=GR)
# signals
for x in (2.2, 5.2, 8.2):
    arrow((x, 8.85), (ux + (x - 5.2) * .12, uy + 1.05), c=G, lw=1)
arrow((1.8, 3.1), (ux - .6, uy - .1), c=R, ls="--")
ax.text(0.6, 7.6, "authentic RF", fontsize=7, color=G); ax.text(1.0, 5.3, "spoofed RF", fontsize=7, color=R)
# trajectories
ax.plot([3.4, 10.0], [3.7, 3.75], c=G, lw=2); ax.text(9.9, 4.05, "true path", fontsize=7.5, color=G, ha="right")
ax.plot([3.4, 5.2, 10.0], [3.7, 3.7, 1.9], c=R, lw=2, ls="--"); ax.text(9.9, 2.25, "spoofed GPS path", fontsize=7.5, color=R, ha="right")

# ---- right panel: pipeline
ax.text(16.4, 10.6, "Detection pipeline", ha="center", fontsize=10, fontweight="bold")
box(12.0, 8.7, 8.8, 1.3, "Inputs: receiver (position, velocity, DOP, C/N0, clock),\nIMU, barometer, attitude, velocity commands", fs=8)
box(12.0, 6.6, 4.2, 1.5, "Receiver and sensor layers\n(time, signal, geometry,\nmulti-constellation, IMU, baro,\nclock, carrier phase)", fs=7.5)
box(16.6, 6.6, 4.2, 1.5, "Kinematic consistency estimator\n(IMU / baro / commands; Kalman\nresidual, rate, CUSUM, variance)", fs=7.5, fc="#e9f5ee", ec=G)
box(12.0, 4.6, 8.8, 1.3, "Optional stage 1: two clean-only one-class SVMs\n(kinematic and signal subspaces) give two distances", fs=7.5, fc="#f4f4f4", ec=GR, ls="--")
box(12.0, 2.7, 8.8, 1.3, "Feature set B (26) → LightGBM score", fs=9, bold=True)
box(12.0, 0.9, 8.8, 1.2, "Alarm: k consecutive scores above a threshold\ncalibrated on clean flights (0.5 false alarms/h)", fs=8)
for x in (14.1, 18.7):
    arrow((x, 8.7), (x, 8.1))
arrow((14.1, 6.6), (14.1, 5.95), c=GR); arrow((18.7, 6.6), (18.7, 5.95), c=GR)
arrow((16.4, 4.6), (16.4, 4.05), c=GR, ls="--"); arrow((16.4, 2.7), (16.4, 2.15))
arrow((11.9, 7.35), (11.9, 3.35), c=GR, lw=.8)
ax.add_patch(Rectangle((12.0, 0.0), 0, 0))
box(21.0, 0.9, 0.9, 1.2, "ALERT", fc="#fdecea", ec=R, fs=6.5, bold=True); arrow((20.8, 1.5), (21.0, 1.5))
fig.savefig("paper/figs/architecture.pdf", bbox_inches="tight"); fig.savefig("paper/figs/architecture.png", dpi=200, bbox_inches="tight")
