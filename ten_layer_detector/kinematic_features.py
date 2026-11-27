"""Week 3 kinematic estimator and clock features (configs/kinematic_week3_plan.json, docs/plans/KINEMATIC_CONSISTENCY_PLAN.md).

All causal. The kinematic estimator, T_ref, baseline window and smoothing are those of Week 1 amendment 2 and Week 2
(configs/kinematic_week1_amend2.json, kinematic_week2_plan.json); k of the CUSUM feature is the frozen Week 2
calibration value. Every kinematic estimator feature is 0 before t = 15 s (the earliest possible onset)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .features import _dt, _rows, trailing_mean
from .kinematic import kinematic_residual_ne

PLAN = json.loads(Path("configs/kinematic_week3_plan.json").read_text())
W1 = json.loads(Path("configs/kinematic_week1_amend2.json").read_text())
CUSUM_K_M = 10.287269306182857  # results/kinematic_week2.json "k", frozen
START_S = 15.0
WIND_SIGMA = PLAN["commands"]["wind_sigma_mps"]
T_REF = 30.0
KINEMATIC_FEATURES = ("residual_magnitude", "residual_rate", "residual_direction_n", "residual_direction_e", "cusum_score",
                 "baro_vs_gps_alt", "imu_vs_gps_accel", "residual_variance_10s")
CLOCK_FEATURES = ("clock_bias_rate_mps", "allan_dev_nsps")


def _baseline_removed(x, t, dt):
    b0, b1 = W1["stat"]["baseline_s"]
    m = (t >= b0) & (t < b1)
    return x - x[m].mean()


def _trail(x, n):
    return trailing_mean(np.r_[np.full(n - 1, x[0]), x], n)[n - 1:]


def kinematic_features(frame: pd.DataFrame, cfg, feats: pd.DataFrame) -> pd.DataFrame:
    """Eight kinematic estimator features and the new clock feature, row-aligned with `frame`. `feats` is the existing
    feature table of the same session (imu_att_resid_mps2 is read from it)."""
    t = frame["t_gnss_s"].to_numpy(dtype=float)
    dt = _dt(frame)
    n3, n10 = _rows(frame, W1["stat"]["smooth_s"]), _rows(frame, 10.0)
    kw = {k: W1["kinematic"][k] for k in ("sigma_acc", "sigma_bias_walk", "cmd_var_floor", "lag_comp_s")}
    rn, re = kinematic_residual_ne(frame, cfg, WIND_SIGMA, T_REF, W1["init_s"], **kw)
    mag = _baseline_removed(np.hypot(rn, re), t, dt)
    stat = _trail(mag, n3)  # the Week 2 statistic
    dn, de = _trail(_baseline_removed(rn, t, dt), n3), _trail(_baseline_removed(re, t, dt), n3)
    rate = np.zeros_like(stat)
    rate[n10:] = (stat[n10:] - stat[:-n10]) / 10.0
    var = pd.Series(stat).rolling(n10, min_periods=2).var().fillna(0.0).to_numpy()
    S, cus = 0.0, np.zeros_like(stat)
    for i in range(len(stat)):
        if t[i] >= START_S:
            S = max(0.0, S + (stat[i] - CUSUM_K_M) * dt)
        cus[i] = S
    gb = frame["alt_m"].to_numpy(dtype=float) - frame["baro_alt_m"].to_numpy(dtype=float)
    b0, b1 = W1["stat"]["baseline_s"]
    base = np.median(gb[(t >= b0) & (t < b1)])
    out = {"residual_magnitude": stat, "residual_rate": rate, "residual_direction_n": dn, "residual_direction_e": de,
           "cusum_score": cus, "baro_vs_gps_alt": _trail(gb - base, n3),
           "imu_vs_gps_accel": feats["imu_att_resid_mps2"].to_numpy(dtype=float), "residual_variance_10s": var}
    live = t >= START_S
    for k in KINEMATIC_FEATURES:
        if k != "imu_vs_gps_accel":
            out[k] = np.where(live, out[k], 0.0)
    # clock bias rate: |trailing 10 s least-squares slope of the clock bias minus its mean over [10, 15) s| (ns/s), in metres per second
    bias = frame["clk_bias_ns"].to_numpy(dtype=float)
    x = np.arange(n10, dtype=float)
    x -= x.mean()
    win = np.lib.stride_tricks.sliding_window_view(bias, n10)
    slope = (win - win.mean(axis=1, keepdims=True)) @ x / (x @ x) / dt  # ns per s
    full = np.zeros(len(bias))
    full[n10 - 1:] = slope
    ok = (t >= START_S)
    base_rate = full[(t >= 10.0) & (t < START_S)].mean()  # the session's own clock frequency offset, frozen at 15 s
    out["clock_bias_rate_mps"] = np.where(ok, np.abs(full - base_rate) * 0.299792458, 0.0)
    return pd.DataFrame(out, index=feats.index)
