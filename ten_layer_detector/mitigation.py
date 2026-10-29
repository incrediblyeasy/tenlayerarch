"""Bounded position error (CODE_FIX_PLAN.md step 2).

An inertial estimate (a per-axis Kalman filter driven by the attitude-rotated IMU acceleration, corrected by
GNSS position and velocity once per second) runs beside the GNSS fix. The innovation d is the horizontal distance
between the GNSS position and the inertial prediction, before the correction.

  * GNSS mode: output = GNSS position. A second whose d exceeds L is not used to correct the filter; if d exceeds
    L for T consecutive seconds the output switches to the inertial estimate and a hold flag is raised.
  * Hold mode: the filter coasts on the IMU with its last bias estimate. When d stays below L for R consecutive
    seconds the output returns to GNSS and the filter is reset to the GNSS position and velocity.

The first `warmup_s` seconds are never held. Parameters L (m), T (s) and R (s) are set from clean calibration
sessions only (see configs/b3_mitigation.json). Everything is causal and deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .baselines.common import imu_accel_ne, metric_xy
from .baselines.xie_layer2 import BiasFilter, SIGMA_POS, SIGMA_VEL
from .features import _dt


@dataclass(frozen=True)
class CapParams:
    L_m: float
    T_s: int
    R_s: int
    warmup_s: float = 10.0
    update_s: float = 1.0


def _new_filters(dt, p0, v0):
    kf = [BiasFilter(dt), BiasFilter(dt)]
    for a in range(2):
        kf[a].x = np.array([p0[a], v0[a], 0.0])
        kf[a].P = np.diag([SIGMA_POS**2, SIGMA_VEL**2, 0.1**2])
    return kf


def run_cap(frame, params: CapParams) -> dict:
    """Run the cap over one session. Returns the output track (north, east in metres from the first row), the hold
    flag per row, the innovation at each update, and the number of hold events."""
    dt = _dt(frame)
    n = len(frame)
    stride = max(1, int(round(params.update_s / dt)))
    warm = int(round(params.warmup_s / dt))
    gn, ge = metric_xy(frame)
    vn, ve = frame["vel_n_mps"].to_numpy(dtype=float), frame["vel_e_mps"].to_numpy(dtype=float)
    an, ae = imu_accel_ne(frame)
    kf = _new_filters(dt, (gn[0], ge[0]), (vn[0], ve[0]))
    out_n, out_e = gn.copy(), ge.copy()
    hold = np.zeros(n, dtype=bool)
    d_log = np.full(n, np.nan)
    mode_hold, exceed, calm, events = False, 0, 0, 0
    for k in range(1, n):
        kf[0].predict(an[k])
        kf[1].predict(ae[k])
        if k % stride == 0:
            d = float(np.hypot(gn[k] - kf[0].x[0], ge[k] - kf[1].x[0]))
            d_log[k] = d
            if not mode_hold:
                if d > params.L_m and k >= warm:
                    exceed += 1  # this second is not used to correct the filter
                    if exceed >= params.T_s:
                        mode_hold, calm, events = True, 0, events + 1
                else:
                    exceed = 0
                    kf[0].update(gn[k], vn[k])
                    kf[1].update(ge[k], ve[k])
            else:
                calm = calm + 1 if d < params.L_m else 0
                if calm >= params.R_s:
                    mode_hold, exceed = False, 0
                    for a, (p, v) in enumerate(((gn[k], vn[k]), (ge[k], ve[k]))):
                        kf[a].x[0], kf[a].x[1] = p, v
        hold[k] = mode_hold
        if mode_hold:
            out_n[k], out_e[k] = kf[0].x[0], kf[1].x[0]
    return {"north": out_n, "east": out_e, "hold": hold, "innovation": d_log, "hold_events": events}
