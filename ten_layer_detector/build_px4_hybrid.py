"""Real PX4 hybrid sessions (configs/px4_hybrid_plan.json).

    python -m ten_layer_detector.build_px4_hybrid --dry-run
    python -m ten_layer_detector.build_px4_hybrid [--logs DIR] [--out data/px4_hybrid]

Per log: load (px4_ulog_loader), run the Week 3 kinematic estimator on the unedited flight and log residual statistics, inject
attacks on the GPS stream only, save clean and hybrid sessions. No detector is trained or scored here.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .dataset import save_sessions
from .features import EARTH_R
from .io.px4_ulog_loader import load_ulog
from .schema import CANONICAL_COLUMNS, schema_problems
from .sim.attacks import attack_offset
from .kinematic import kinematic_residual_ne
from .kinematic_features import CUSUM_K_M, T_REF, W1, WIND_SIGMA, _baseline_removed, _trail
from .features import _dt, _rows

PLAN = json.loads(Path("configs/px4_hybrid_plan.json").read_text())
CFG = ProjectConfig.load("configs/sim_v5.json").detector
ONSET, CROP_S, SEED0 = PLAN["injection"]["onset_s"], 180.0, PLAN["injection"]["seed_base"]
ACCELS = (0.05, 0.10, 0.15, 0.20, 0.30)
UNTOUCHED = ["acc_bx_mps2", "acc_by_mps2", "acc_bz_mps2", "gyr_bx_rps", "gyr_by_rps", "gyr_bz_rps", "roll_rad", "pitch_rad", "yaw_rad", "baro_alt_m", "cmd_vn_mps", "cmd_ve_mps", "hdop", "num_sv", "alt_m"]


def kinematic_stats(f: pd.DataFrame) -> dict:
    """Residual statistics of the Week 3 kinematic estimator on one unedited segment."""
    t = f["t_gnss_s"].to_numpy(float)
    dt = _dt(f)
    kw = {k: W1["kinematic"][k] for k in ("sigma_acc", "sigma_bias_walk", "cmd_var_floor", "lag_comp_s")}
    rn, re = kinematic_residual_ne(f, CFG, WIND_SIGMA, T_REF, W1["init_s"], **kw)
    bad = int((~np.isfinite(rn)).sum() + (~np.isfinite(re)).sum())
    stat = _trail(_baseline_removed(np.hypot(np.nan_to_num(rn), np.nan_to_num(re)), t, dt), _rows(f, W1["stat"]["smooth_s"]))
    live = t >= 15.0
    S = 0.0
    for i in np.flatnonzero(live):
        S = max(0.0, S + (stat[i] - CUSUM_K_M) * dt)
    s = stat[live]
    return {"duration_s": float(t[-1]), "nonfinite": bad, "resid_mean_m": float(s.mean()), "resid_p95_m": float(np.percentile(s, 95)), "resid_max_m": float(s.max()),
            "cusum_end": float(S), "frac_above_k": float(np.mean(s > CUSUM_K_M)), "clean": bool(bad == 0 and np.percentile(s, 95) < 20.0)}


def inject(base: pd.DataFrame, kind: str, rng, accel, sid: str):
    f = base.iloc[: int(CROP_S / 0.1)].copy().reset_index(drop=True)
    t = f["t_gnss_s"].to_numpy(float)
    lat0 = np.deg2rad(f["lat_deg"].iloc[0])
    n = np.deg2rad(f["lat_deg"].to_numpy()) * EARTH_R
    e = np.deg2rad(f["lon_deg"].to_numpy()) * EARTH_R * np.cos(lat0)
    pos = np.c_[n, e, np.zeros(len(f))]
    vel = np.c_[f["vel_n_mps"].to_numpy(), f["vel_e_mps"].to_numpy(), np.zeros(len(f))]
    o, od, par = attack_offset(rng, kind, t, ONSET, pos, vel, {"accel_mps2": accel} if accel else None)
    new = f["gps_new"].to_numpy().astype(bool)
    last = np.maximum.accumulate(np.where(new, np.arange(len(f)), 0))  # hold the offset at GPS update rows
    o, od = o[last], od[last]
    on = t >= ONSET  # rows before onset keep the recorded GPS bit for bit
    f.loc[on, "lat_deg"] = np.rad2deg((n[on] + o[on, 0]) / EARTH_R)
    f.loc[on, "lon_deg"] = np.rad2deg((e[on] + o[on, 1]) / (EARTH_R * np.cos(lat0)))
    f.loc[on, "vel_n_mps"] = f.loc[on, "vel_n_mps"] + od[on, 0]
    f.loc[on, "vel_e_mps"] = f.loc[on, "vel_e_mps"] + od[on, 1]
    f["label"] = (t >= ONSET).astype(int)
    f["attack_type"], f["attack_onset_s"], f["session_id"] = kind, ONSET, sid
    return f, par


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default="data/px4_clean_ulogs")
    ap.add_argument("--out", default="data/px4_hybrid")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    clean, hybrid, meta_c, meta_h, stats, logs = [], [], [], [], [], []
    rng_i = 0
    for p in sorted(Path(a.logs).glob("*.ulg")):
        frames, m = load_ulog(p)
        logs.append(m)
        print(m["log"][:8], m["ver_hw"], m.get("gps_provenance"), f"{m['duration_s']:.0f}s", "segments", [round(s["duration_s"]) for s in m["segments"]], m.get("skipped", ""), flush=True)
        if a.dry_run:
            continue
        for f, sg in zip(frames, m["segments"]):
            probs = schema_problems(f, list(CANONICAL_COLUMNS))
            assert not probs, probs
            st = kinematic_stats(f)
            stats.append({**sg, "log": m["log"], "ver_hw": m["ver_hw"], "gps_provenance": m["gps_provenance"], **st})
            clean.append(f)
            meta_c.append({"session_id": sg["session_id"], "kind": "clean", "source": "px4_ulog", "attack_type": "clean", "attack_start_t_gnss_s": None, "attack_end_t_gnss_s": None, "receiver_model": None, "firmware": None,
                           "rates": {"all_hz": 10.0}, "time_offsets": m.get("time_check", {}), "seed": 0, "source_log": m["log"], "ver_hw": m["ver_hw"], "gps_provenance": m["gps_provenance"]})
            for kind, reps in (("consistent_takeover", 4 * len(ACCELS)), ("step", 4), ("ramp", 4)):
                for r in range(reps):
                    rng = np.random.default_rng(SEED0 + rng_i); rng_i += 1
                    acc = ACCELS[r % len(ACCELS)] if kind == "consistent_takeover" else None
                    sid = f"{sg['session_id']}_{kind}_{r}"
                    h, par = inject(f, kind, rng, acc, sid)
                    for c in UNTOUCHED:  # real streams must be exactly the source's
                        assert np.array_equal(h[c].to_numpy(), f[c].iloc[: len(h)].to_numpy(), equal_nan=True), c
                    assert (h.loc[h["t_gnss_s"] < ONSET, ["lat_deg", "lon_deg"]].to_numpy() == f[["lat_deg", "lon_deg"]].iloc[: len(h)].loc[h["t_gnss_s"] < ONSET].to_numpy()).all()
                    assert not schema_problems(h, list(CANONICAL_COLUMNS))
                    hybrid.append(h)
                    meta_h.append({"session_id": sid, "kind": "attack", "source": "px4_hybrid", "attack_type": kind, "attack_start_t_gnss_s": ONSET, "attack_end_t_gnss_s": None, "receiver_model": None, "firmware": None, "rates": {"all_hz": 10.0},
                                   "seed": SEED0 + rng_i - 1, "source_log": m["log"], "ver_hw": m["ver_hw"], "gps_provenance": m["gps_provenance"], "accel_mps2": acc, **{k: v for k, v in par.items()}})
    if a.dry_run:
        return
    save_sessions(a.out, clean + hybrid, meta_c + meta_h)
    Path("results").mkdir(exist_ok=True)
    Path("results/px4_hybrid_kinematic_stats.json").write_text(json.dumps({"logs": logs, "segments": stats}, indent=1, default=float))
    write_report(stats, logs, len(clean), len(hybrid))


def write_report(stats, logs, nc, nh):
    L = ["# Real PX4 logs: kinematic estimator residual on unedited flights and hybrid sessions", "", "Plan `configs/px4_hybrid_plan.json`. Week 3 kinematic estimator settings, no re-tuning. Residual = baseline-removed, 3 s smoothed GPS-minus-kinematic estimator distance after 15 s.", "",
         f"Logs: {len(logs)}; usable segments (at least 60 s with GPS, IMU, attitude, barometer and setpoint): {nc}; hybrid sessions: {nh}.", "",
         "| segment | hw | GPS provenance | s | resid mean | p95 | max (m) | CUSUM end | frac > k | clean? |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in stats:
        L.append(f"| {s['session_id'][:8]}_{s['session_id'].split('_')[-1]} | {s['ver_hw'].replace('PX4_', '')} | {s['gps_provenance']} | {s['duration_s']:.0f} | {s['resid_mean_m']:.1f} | {s['resid_p95_m']:.1f} | {s['resid_max_m']:.1f} | {s['cusum_end']:.0f} | {s['frac_above_k']:.2f} | {'yes' if s['clean'] else 'NO'} |")
    for prov in ("real_gps", "simulated_gps"):
        ss = [s for s in stats if s["gps_provenance"] == prov]
        if ss:
            L += ["", f"{prov}: {len(ss)} segments, {sum(s['duration_s'] for s in ss) / 60:.1f} min, median p95 {np.median([s['resid_p95_m'] for s in ss]):.1f} m, clean in {sum(s['clean'] for s in ss)} of {len(ss)}."]
    Path("reports_v7/px4_hybrid_kinematic_stats.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
