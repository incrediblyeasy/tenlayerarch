"""X2: generic Kalman-innovation detector (the family of refs [21], [22], [65] in Xie et al., not defined there).

Statistic: mean normalised innovation squared (position plus velocity) of the IMU-driven filter of
ekf.py over the trailing window T_W. One threshold, set on clean calibration sessions."""
from __future__ import annotations

import numpy as np

from ..ekf import ekf_nis
from ..features import trailing_mean
from .common import window_rows


def f_x2_nis_window(frame, cfg=None) -> np.ndarray:
    p, v = ekf_nis(frame, cfg)
    return trailing_mean(p * p + v * v, window_rows(frame))
