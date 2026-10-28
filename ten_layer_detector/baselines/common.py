"""Shared helpers for the borrowed-method baselines (BORROWED_METHODS_PLAN.md)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..features import EARTH_R, _att_accel_ned, _dt

G = 9.80665
T_W_S = 10.0
STRIDE_S = 1.0
V_THRE_MPS = 1.0


def metric_xy(frame: pd.DataFrame):
    """North and east position in metres relative to the first row."""
    lat = np.deg2rad(frame["lat_deg"].to_numpy(dtype=float))
    lon = np.deg2rad(frame["lon_deg"].to_numpy(dtype=float))
    return (lat - lat[0]) * EARTH_R, (lon - lon[0]) * EARTH_R * np.cos(lat[0])


def imu_accel_ne(frame: pd.DataFrame):
    """Horizontal acceleration (north, east) from the IMU rotated with the reported attitude."""
    return _att_accel_ned(frame, None)


def window_rows(frame: pd.DataFrame, seconds: float = T_W_S) -> int:
    return max(2, int(round(seconds / _dt(frame))))


def windows(x: np.ndarray, w: int) -> np.ndarray:
    """Trailing windows of length w as an (n, w, ...) array, the first w-1 rows padded with NaN."""
    pad = np.full((w - 1,) + x.shape[1:], np.nan)
    xp = np.concatenate([pad, x], axis=0)
    return np.lib.stride_tricks.sliding_window_view(xp, w, axis=0).swapaxes(-1, 1) if x.ndim > 1 else np.lib.stride_tricks.sliding_window_view(xp, w, axis=0)
