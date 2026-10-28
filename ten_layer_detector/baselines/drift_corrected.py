"""B2: drift-corrected IMU residual (BORROWED_METHODS_PLAN.md, after the closed loop of Xie et al.).

The horizontal residual between GNSS acceleration and the attitude-rotated IMU acceleration is
averaged over 5 s and compared with an adaptive bias estimate: an exponential moving average
(time constant 60 s) of the same residual that uses only data at least 10 s old, started from the
warm-up median. A takeover that has not lasted 10 s cannot leak into the estimate; a long slow one
can, which is the trade-off this feature tests.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

from ..features import _dt, backward_diff, trailing_mean, warmup_mask
from .common import imu_accel_ne

TAU_S = 60.0
DELAY_S = 10.0
AVG_S = 5.0


def f_drift_corr_resid(frame, cfg) -> np.ndarray:
    dt = _dt(frame)
    n1 = max(1, int(round(1.0 / dt)))
    n5 = max(1, int(round(AVG_S / dt)))
    delay = int(round(DELAY_S / dt))
    warm = warmup_mask(frame, cfg)
    an, ae = imu_accel_ne(frame)
    gn = trailing_mean(backward_diff(frame["vel_n_mps"].to_numpy(dtype=float)) / dt, n1)
    ge = trailing_mean(backward_diff(frame["vel_e_mps"].to_numpy(dtype=float)) / dt, n1)
    r = np.stack((gn - trailing_mean(an, n1), ge - trailing_mean(ae, n1)), axis=1)
    k0 = int(np.flatnonzero(warm)[-1]) + 1 if warm.any() else 0
    init = np.median(r[:k0], axis=0) if k0 else np.zeros(2)
    alpha = 1.0 - np.exp(-dt / TAU_S)
    ema = np.tile(init, (len(r), 1))
    if len(r) > k0:
        for a in range(2):
            ema[k0:, a] = lfilter([alpha], [1.0, alpha - 1.0], r[k0:, a] - init[a], zi=[0.0])[0] + init[a]
    bias = np.empty_like(r)
    bias[:] = init
    ok = np.arange(len(r)) - delay >= k0
    bias[ok] = ema[np.arange(len(r))[ok] - delay]
    m5 = np.stack((trailing_mean(r[:, 0], n5), trailing_mean(r[:, 1], n5)), axis=1)
    return np.hypot(*(m5 - bias).T)
