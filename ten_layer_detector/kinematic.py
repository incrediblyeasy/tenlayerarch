"""Command-driven kinematic consistency estimator (docs/plans/KINEMATIC_CONSISTENCY_PLAN.md, Week 1). Causal; no GPS except the start and an optional slow anchor.

Per horizontal axis a Kalman filter on [position, velocity, accelerometer bias]. The IMU
acceleration (rotated to north and east with the reported attitude) drives the prediction; the
commanded velocity is the measurement. The residual is the distance between the GPS horizontal
position and the kinematic estimator position. Noise values are assumptions (see the plan)."""
from __future__ import annotations

import numpy as np

from .features import _att_accel_ned, _dt, local_ne


def _axis(accel, cmd_v, pos0, dt, sigma_acc, sigma_bias_walk, r_cmd, lag=0.0):
    n = len(accel)
    x = np.array([pos0, cmd_v[0] - lag * accel[0], 0.0])
    P = np.diag([3.0**2, 0.5**2, 0.1**2])
    F = np.array([[1.0, dt, -0.5 * dt * dt], [0.0, 1.0, -dt], [0.0, 0.0, 1.0]])
    B = np.array([0.5 * dt * dt, dt, 0.0])
    Q = np.diag([0.0, 0.0, sigma_bias_walk**2 * dt]) + np.outer(B, B) * sigma_acc**2
    H = np.array([[0.0, 1.0, 0.0]])
    pos = np.zeros(n)
    pos[0] = x[0]
    for k in range(1, n):
        x = F @ x + B * accel[k]
        P = F @ P @ F.T + Q
        S = H @ P @ H.T + r_cmd
        K = (P @ H.T) / S
        x = x + (K * (cmd_v[k] - lag * accel[k] - x[1])).ravel()
        P = (np.eye(3) - K @ H) @ P
        pos[k] = x[0]
    return pos


def kinematic_residual(frame, cfg, wind_sigma_mps: float, t_ref_s: float | None, init_s: float = 5.0,
                  sigma_acc: float = 0.3, sigma_bias_walk: float = 0.01, cmd_var_floor: float = 0.1, lag_comp_s: float = 0.0) -> np.ndarray:
    """Horizontal distance (m) between the GPS fix and the kinematic estimator, per row."""
    rn, re = kinematic_residual_ne(frame, cfg, wind_sigma_mps, t_ref_s, init_s, sigma_acc, sigma_bias_walk, cmd_var_floor, lag_comp_s)
    return np.hypot(rn, re)


def kinematic_residual_ne(frame, cfg, wind_sigma_mps: float, t_ref_s: float | None, init_s: float = 5.0,
                     sigma_acc: float = 0.3, sigma_bias_walk: float = 0.01, cmd_var_floor: float = 0.1, lag_comp_s: float = 0.0):
    """North and east components (m) of GPS minus kinematic estimator, per row (Week 3 features)."""
    dt = _dt(frame)
    an, ae = _att_accel_ned(frame, cfg)
    north, east = local_ne(frame)
    r_cmd = wind_sigma_mps**2 + cmd_var_floor
    m = max(1, int(round(init_s / dt)))
    out = []
    for acc, cmd, gps in ((an, frame["cmd_vn_mps"].to_numpy(dtype=float), north), (ae, frame["cmd_ve_mps"].to_numpy(dtype=float), east)):
        # start position: mean over the first init_s of (GPS minus the commanded displacement since row 0)
        pos0 = float(np.mean(gps[:m] - np.cumsum(cmd[:m]) * dt + cmd[0] * dt))
        p = _axis(acc, cmd, pos0, dt, sigma_acc, sigma_bias_walk, r_cmd, lag_comp_s)
        if t_ref_s is not None:
            g, c = dt / t_ref_s, 0.0
            q = np.empty_like(p)
            for k in range(len(p)):
                q[k] = p[k] + c
                c += g * (gps[k] - q[k])
            p = q
        out.append(p)
    pn, pe = out
    return north - pn, east - pe
