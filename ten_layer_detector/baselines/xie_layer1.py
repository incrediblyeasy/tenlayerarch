"""Layer-1 window statistics of Xie et al. (IEEE TNSE 2026), Eqs. (22)-(25).

All are trailing-window quantities over T_W seconds, causal, horizontal only (the paper excludes the
vertical axis). Rows before the first full window are 0.
"""
from __future__ import annotations

import numpy as np

from ..features import _dt
from .common import imu_accel_ne, metric_xy, window_rows, windows

LAG_S = 1.0  # T_G, the GNSS update period of the paper (1 s)


def displacement_residual(frame) -> np.ndarray:
    """(n, 2) residual of Eq. (22): position change over one GNSS period minus v_(i-1) * T_G."""
    dt = _dt(frame)
    lag = max(1, int(round(LAG_S / dt)))
    n_, e_ = metric_xy(frame)
    vn, ve = frame["vel_n_mps"].to_numpy(dtype=float), frame["vel_e_mps"].to_numpy(dtype=float)
    out = np.zeros((len(frame), 2))
    out[lag:, 0] = (n_[lag:] - n_[:-lag]) - vn[:-lag] * lag * dt
    out[lag:, 1] = (e_[lag:] - e_[:-lag]) - ve[:-lag] * lag * dt
    return out


def f_mad_dd(frame, cfg=None) -> np.ndarray:
    """Eq. (22): mean over the window of |delta_d_i - mean(delta_d)| (vector norm)."""
    w = window_rows(frame)
    d = displacement_residual(frame)
    win = windows(d, w)  # (n, w, 2)
    mu = np.nanmean(win, axis=1, keepdims=True)
    out = np.nanmean(np.linalg.norm(win - mu, axis=2), axis=1)
    out[: w - 1] = 0.0
    return np.nan_to_num(out)


def f_rho_va(frame, cfg=None) -> np.ndarray:
    """Eq. (23): variance of the GNSS velocity over the variance of the IMU acceleration, window T_W (N and E summed)."""
    w = window_rows(frame)
    vn, ve = frame["vel_n_mps"].to_numpy(dtype=float), frame["vel_e_mps"].to_numpy(dtype=float)
    an, ae = imu_accel_ne(frame)
    var = lambda x: np.nanvar(windows(x, w), axis=1)
    out = (var(vn) + var(ve)) / (var(an) + var(ae) + 1e-6)
    out[: w - 1] = 0.0
    return np.nan_to_num(out)


def _slope(x: np.ndarray, t: np.ndarray, w: int) -> np.ndarray:
    """Eqs. (24)-(25): least-squares slope of x against t over the trailing window (full windows only)."""
    n = len(x)
    out = np.zeros(n)
    if n < w:
        return out
    tc = np.arange(w, dtype=float)
    tc -= tc.mean()
    dt = float(np.median(np.diff(t)))
    win = np.lib.stride_tricks.sliding_window_view(x, w)  # (n-w+1, w)
    out[w - 1 :] = (win - win.mean(axis=1, keepdims=True)) @ tc / (tc @ tc * dt)
    return out


def f_slope_p(frame, cfg=None) -> np.ndarray:
    """Eq. (24): norm of the slope vector of the GNSS north/east position over the window."""
    w = window_rows(frame)
    t = frame["t_gnss_s"].to_numpy(dtype=float)
    n_, e_ = metric_xy(frame)
    return np.hypot(_slope(n_, t, w), _slope(e_, t, w))


def f_slope_v(frame, cfg=None) -> np.ndarray:
    """Eq. (25): norm of the slope vector of the GNSS north/east velocity over the window."""
    w = window_rows(frame)
    t = frame["t_gnss_s"].to_numpy(dtype=float)
    return np.hypot(_slope(frame["vel_n_mps"].to_numpy(dtype=float), t, w), _slope(frame["vel_e_mps"].to_numpy(dtype=float), t, w))
