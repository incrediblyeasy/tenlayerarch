"""KINEMATIC_CONSISTENCY_PLAN.md Week 1 (configs/kinematic_week1_plan.json).

    python -m ten_layer_detector.v9_kinematic_week1
Writes results/kinematic_week1.json and reports_v7/kinematic_week1.md."""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .config import DEFAULT_DETECTOR_CONFIG
from .sim import generate_session
from .sim.realism import PLATFORMS
from .kinematic import kinematic_residual

import sys

PLAN_PATH = sys.argv[1] if len(sys.argv) > 1 else "configs/kinematic_week1_plan.json"
SUFFIX = sys.argv[2] if len(sys.argv) > 2 else ""
PLAN = json.loads(Path(PLAN_PATH).read_text())
QUIET = json.loads(Path("configs/sim_v5.json").read_text())["quiet"]
D = PLAN["data"]
WIN = PLAN["window_s"]
TREFS = PLAN["T_ref_s"]


def _auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    if not len(pos) or not len(neg):
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def _job(args):
    plat_i, plat, sigma, grade = args
    cm = PLAN["command_model"]
    realism = {"imu": "realistic", "ionosphere": True, "multipath": True, "platform": plat, "quiet": QUIET, "imu_grade": grade,
               "commands": {"wind_sigma_mps": sigma, "wind_tau_s": cm["wind_tau_s"], "lag_s": cm["lag_s"]}}
    plan = [("clean", D["n_clean"]), ("consistent_takeover", D["n_consistent_takeover"]), ("ramp", D["n_ramp"])]
    prng = np.random.default_rng(PLAN["pseudo_onset_seed"] + plat_i)
    rows = []
    for ti, (atype, n) in enumerate(plan):
        seeds = np.random.SeedSequence(D["seed_base"] + 1000 * plat_i + 100 * ti).generate_state(n)
        for i, sd in enumerate(seeds):
            f, meta = generate_session(60.0, 10.0, atype, None, f"{plat}_{atype}_{i:03d}", int(sd), realism=realism, return_metadata=True)
            t = f["t_gnss_s"].to_numpy()
            onset = float(meta["attack_onset_s"]) if atype != "clean" else float(prng.uniform(*PLAN["pseudo_onset_uniform_s"]))
            w = (t >= onset) & (t <= onset + WIN)
            row = {"platform": plat, "type": atype, "sigma": sigma, "grade": grade, "accel": float(meta.get("accel_mps2", np.nan)), "res": {}}
            for tr in TREFS:
                r = kinematic_residual(f, DEFAULT_DETECTOR_CONFIG, sigma, tr, PLAN["init_s"], **{k: PLAN["kinematic"][k] for k in ("sigma_acc", "sigma_bias_walk", "cmd_var_floor", "lag_comp_s") if k in PLAN["kinematic"]})
                if "stat" in PLAN:
                    b0, b1 = PLAN["stat"]["baseline_s"]
                    dt = t[1] - t[0]
                    r = r - r[(t >= b0) & (t < b1)].mean()
                    nsm = max(1, int(round(PLAN["stat"]["smooth_s"] / dt)))
                    r = np.convolve(np.r_[np.full(nsm - 1, r[0]), r], np.ones(nsm) / nsm, mode="valid")
                k10, k20 = np.searchsorted(t, onset + 10.0), min(np.searchsorted(t, onset + 20.0), len(t) - 1)
                row["res"][str(tr)] = {"max": float(r[w].max()), "r10": float(r[k10]), "r20": float(r[k20])}
            rows.append(row)
    return rows


def main():
    jobs = [(i, p, s, g) for i, p in enumerate(PLATFORMS) if p in D["platforms"] for s in PLAN["wind_sigma_mps"] for g in D["imu_grades"]]
    with ProcessPoolExecutor(8) as ex:
        rows = [r for part in ex.map(_job, jobs) for r in part]
    Path(f"results/kinematic_week1{SUFFIX}.json").write_text(json.dumps(rows))
    out, lines = {}, ["# Kinematic estimator Week 1 (simulated)", "", f"Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md`, config `{PLAN_PATH}`. AUC = window-maximum residual, attacked against clean. Clean p95/p99 = window-maximum residual on clean sessions (m).", "",
                      "| grade | wind sigma | T_ref | platform | clean p50 / p95 / p99 | CT r10 / r20 median | CT AUC | CT AUC a<0.15 | CT AUC a>=0.15 | ramp AUC |", "|---|---|---|---|---|---|---|---|---|---|"]
    for g in D["imu_grades"]:
        for s in PLAN["wind_sigma_mps"]:
            for tr in TREFS:
                for p in D["platforms"]:
                    sel = lambda ty: [r for r in rows if r["grade"] == g and r["sigma"] == s and r["platform"] == p and r["type"] == ty]
                    cl = [r["res"][str(tr)]["max"] for r in sel("clean")]
                    ct = sel("consistent_takeover")
                    mx = lambda rs: [r["res"][str(tr)]["max"] for r in rs]
                    lo, hi = [r for r in ct if r["accel"] < 0.15], [r for r in ct if r["accel"] >= 0.15]
                    key = f"{g}|{s}|{tr}|{p}"
                    out[key] = {"clean_p95": float(np.percentile(cl, 95)), "ct_auc": _auc(mx(ct), cl), "ramp_auc": _auc(mx(sel("ramp")), cl)}
                    lines.append(f"| {g} | {s} | {tr} | {p} | {np.percentile(cl, 50):.1f} / {np.percentile(cl, 95):.1f} / {np.percentile(cl, 99):.1f} | {np.median([r['res'][str(tr)]['r10'] for r in ct]):.1f} / {np.median([r['res'][str(tr)]['r20'] for r in ct]):.1f} | {out[key]['ct_auc']:.2f} | {_auc(mx(lo), cl):.2f} | {_auc(mx(hi), cl):.2f} | {out[key]['ramp_auc']:.2f} |")
    rule = PLAN["rule"]
    ok_any = []
    for tr in TREFS:
        n = sum(out[f"consumer|0.3|{tr}|{p}"]["ct_auc"] >= rule["threshold"] for p in D["platforms"])
        ok_any.append((tr, n))
    met = any(n >= rule["platforms_required"] for _, n in ok_any)
    lines += ["", f"Rule (consumer, wind sigma 0.3, AUC >= {rule['threshold']} in >= {rule['platforms_required']} of 4 platforms for at least one T_ref): platforms passing by T_ref {ok_any}. **{'MET' if met else 'NOT MET'}**."]
    Path(f"reports_v7/kinematic_week1{SUFFIX}.md").write_text("\n".join(lines) + "\n")
    Path(f"results/kinematic_week1{SUFFIX}_summary.json").write_text(json.dumps({"by_cell": out, "rule_met": met, "platforms_passing": ok_any}, indent=1))
    print("\n".join(lines[-3:]))


if __name__ == "__main__":
    main()
