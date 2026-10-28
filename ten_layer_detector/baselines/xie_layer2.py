"""Layer 2 of Xie et al. (IEEE TNSE 2026): position-attitude consistency against IMU strapdown,
Eqs. (26)-(29), the Kalman bias correction of Eq. (14), and the cascade of Algorithm 1.

Departures from the paper, all forced by the simulator and listed in configs/borrowed_v6_plan.json:
Earth-rotation and transport-rate terms of Eq. (27) are omitted (the simulated IMU has none); the
quaternion step uses the exact exponential map for a constant body rate (the limit of RK4);
integration starts every T_G seconds from the GNSS position and velocity and the reported attitude.
"""
from __future__ import annotations

import numpy as np

from ..features import _dt
from .common import G, STRIDE_S, T_W_S, V_THRE_MPS, imu_accel_ne, metric_xy, window_rows
from .xie_layer1 import f_mad_dd, f_rho_va, f_slope_p, f_slope_v


def quat_from_euler(roll, pitch, yaw):
    """Unit quaternion [w, x, y, z] of the body-to-NED rotation R = Rz(yaw) Ry(pitch) Rx(roll)."""
    cr, sr, cp, sp, cy, sy = np.cos(roll / 2), np.sin(roll / 2), np.cos(pitch / 2), np.sin(pitch / 2), np.cos(yaw / 2), np.sin(yaw / 2)
    return np.stack((cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy), axis=-1)


def quat_mul(a, b):
    aw, ax, ay, az = np.moveaxis(a, -1, 0)
    bw, bx, by, bz = np.moveaxis(b, -1, 0)
    return np.stack((aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw), axis=-1)


def rotate(q, v):
    """Rotate body-frame vectors v (…, 3) to NED with unit quaternions q (…, 4)."""
    w, x, y, z = np.moveaxis(q, -1, 0)
    R = np.stack(
        (
            np.stack((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)), axis=-1),
            np.stack((2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)), axis=-1),
            np.stack((2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)), axis=-1),
        ),
        axis=-2,
    )
    return np.einsum("...ij,...j->...i", R, v)


def heading_of(q):
    """Yaw of the body-to-NED quaternion."""
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def gnss_heading(vn, ve):
    """Eq. (29): heading from the velocity vector, wrapped to (-pi, pi]; residuals are wrapped differences."""
    return np.arctan2(ve, vn)


def wrap(a):
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


def strapdown(q0, p0, v0, f_body, w_body, dt, bias_ne=None):
    """Integrate Eqs. (26)-(28) for a batch of windows.

    q0 (b,4), p0 (b,2) north/east, v0 (b,3) NED, f_body and w_body (b, steps, 3), bias_ne (b,2) accelerometer
    bias in the horizontal NED axes to remove. Returns final q, p, v."""
    q, p, v = q0.copy(), p0.copy(), v0.copy()
    gvec = np.array([0.0, 0.0, G])
    for k in range(f_body.shape[1]):
        a = rotate(q, f_body[:, k]) + gvec
        if bias_ne is not None:
            a[:, :2] -= bias_ne
        v = v + a * dt
        p = p + v[:, :2] * dt
        w = w_body[:, k]
        ang = np.linalg.norm(w, axis=1) * dt
        half = ang / 2
        axis = np.divide(w, np.linalg.norm(w, axis=1, keepdims=True), out=np.zeros_like(w), where=np.linalg.norm(w, axis=1, keepdims=True) > 1e-12)
        dq = np.concatenate((np.cos(half)[:, None], axis * np.sin(half)[:, None]), axis=1)
        q = quat_mul(q, dq)
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
    return q, p, v


def decision_rows(n: int, w: int, stride: int) -> np.ndarray:
    return np.arange(w, n, stride)


def window_residuals(frame, bias_ne=None, rows=None, w=None, stride=None):
    """Residuals of the IMU strapdown against GNSS at every decision row (open loop unless bias_ne (len(rows),2) is given).

    Returns rows, r_lat (m), r_lon (m), r_psi (rad, 0 below v_thre), speed at the window end."""
    dt = _dt(frame)
    w = w or window_rows(frame)
    stride = stride or max(1, int(round(STRIDE_S / dt)))
    n = len(frame)
    rows = decision_rows(n, w, stride) if rows is None else rows
    start = rows - w
    n_, e_ = metric_xy(frame)
    vn, ve, vd = (frame[c].to_numpy(dtype=float) for c in ("vel_n_mps", "vel_e_mps", "vel_d_mps"))
    q_all = quat_from_euler(frame["roll_rad"].to_numpy(dtype=float), frame["pitch_rad"].to_numpy(dtype=float), frame["yaw_rad"].to_numpy(dtype=float))
    f_all = frame[["acc_bx_mps2", "acc_by_mps2", "acc_bz_mps2"]].to_numpy(dtype=float)
    w_all = frame[["gyr_bx_rps", "gyr_by_rps", "gyr_bz_rps"]].to_numpy(dtype=float)
    idx = start[:, None] + np.arange(w)[None, :]
    q, p, v = strapdown(q_all[start], np.stack((n_[start], e_[start]), axis=1), np.stack((vn[start], ve[start], vd[start]), axis=1), f_all[idx], w_all[idx], dt, bias_ne)
    r_lat = np.abs(p[:, 0] - n_[rows])
    r_lon = np.abs(p[:, 1] - e_[rows])
    speed = np.hypot(vn[rows], ve[rows])
    r_psi = np.where(speed >= V_THRE_MPS, np.abs(wrap(heading_of(q) - gnss_heading(vn[rows], ve[rows]))), 0.0)
    return rows, r_lat, r_lon, r_psi, speed


def hold(rows: np.ndarray, values: np.ndarray, n: int) -> np.ndarray:
    """Forward-fill values given at decision rows to every row (0 before the first decision)."""
    out = np.zeros(n)
    for i, r in enumerate(rows):
        out[r:] = values[i]
    return out


def f_dr_pos(frame, cfg=None) -> np.ndarray:
    """B3 / X1: open-loop strapdown position residual (metres, north and east combined), held between decisions."""
    rows, rl, ro, _, _ = window_residuals(frame)
    return hold(rows, np.hypot(rl, ro), len(frame))


def f_dr_head(frame, cfg=None) -> np.ndarray:
    """B3: open-loop strapdown heading residual (rad), held between decisions."""
    rows, _, _, rp, _ = window_residuals(frame)
    return hold(rows, rp, len(frame))


# ------------------------------------------------------------- closed-loop Kalman correction, Eq. (14)
SIGMA_ACC, SIGMA_BIAS_WALK, SIGMA_POS, SIGMA_VEL = 0.3, 0.01, 3.0, 0.3


class BiasFilter:
    """Per-axis Kalman filter [position, velocity, accelerometer bias] driven by the IMU, corrected by GNSS
    position and velocity only when told that no spoofing was detected (Algorithm 1, step 14)."""

    def __init__(self, dt):
        self.dt = dt
        self.F = np.array([[1.0, dt, -0.5 * dt * dt], [0.0, 1.0, -dt], [0.0, 0.0, 1.0]])
        self.B = np.array([0.5 * dt * dt, dt, 0.0])
        self.Q = np.diag([0.0, 0.0, SIGMA_BIAS_WALK**2 * dt]) + np.outer(self.B, self.B) * SIGMA_ACC**2
        self.H = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        self.R = np.diag([SIGMA_POS**2, SIGMA_VEL**2])
        self.x = None

    def predict(self, accel):
        self.x = self.F @ self.x + self.B * accel
        self.P = self.F @ self.P @ self.F.T + self.Q

    def update(self, p, v):
        y = np.array([p, v]) - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(3) - K @ self.H) @ self.P

    @property
    def bias(self):
        return float(self.x[2])


def run_cascade(frame, thr=None, oracle=False):
    """Algorithm 1 over one session. Decisions every T_G seconds from row T_W/dt.

    Returns a dict with decision rows and per-decision statistics: s_pos = MAD + slope_p, s_vel = rho_va + slope_v,
    res = max(r_lat, r_lon, r_psi) (Eq. 17), and, if thr = (gamma_pos, gamma_vel, gamma_res) is given, the
    boolean decision sequence 'alarm'. The Kalman correction is applied when the decision is H0; with oracle=True
    the truth label decides instead (used only to compute the training statistics for the threshold search)."""
    dt = _dt(frame)
    n = len(frame)
    w = window_rows(frame)
    stride = max(1, int(round(STRIDE_S / dt)))
    rows = decision_rows(n, w, stride)
    s_pos_all = f_mad_dd(frame) + f_slope_p(frame)
    s_vel_all = f_rho_va(frame) + f_slope_v(frame)
    an, ae = imu_accel_ne(frame)
    n_, e_ = metric_xy(frame)
    vn, ve = frame["vel_n_mps"].to_numpy(dtype=float), frame["vel_e_mps"].to_numpy(dtype=float)
    label = frame["label"].to_numpy() if "label" in frame.columns else np.zeros(n)
    kf = [BiasFilter(dt), BiasFilter(dt)]
    kf[0].x, kf[1].x = np.array([n_[0], vn[0], 0.0]), np.array([e_[0], ve[0], 0.0])
    kf[0].P = kf[1].P = np.diag([SIGMA_POS**2, SIGMA_VEL**2, 0.1**2])
    kf[1].P = kf[0].P.copy()
    acc = (an, ae)
    out = {"rows": rows, "s_pos": s_pos_all[rows], "s_vel": s_vel_all[rows], "res": np.zeros(len(rows)), "alarm": np.zeros(len(rows), dtype=bool)}
    k_done = 0
    for j, r in enumerate(rows):
        for k in range(k_done, r + 1):  # run the filters up to this decision row
            for a in range(2):
                if k > 0:
                    kf[a].predict(acc[a][k])
        k_done = r + 1
        bias = np.array([[kf[0].bias, kf[1].bias]])
        _, rl, ro, rp, _ = window_residuals(frame, bias_ne=bias, rows=np.array([r]), w=w)
        res = float(max(rl[0], ro[0], rp[0]))
        out["res"][j] = res
        alarm = None
        if thr is not None:
            g_pos, g_vel, g_res = thr
            alarm = bool(out["s_pos"][j] > g_pos or out["s_vel"][j] > g_vel or res > g_res)
            out["alarm"][j] = alarm
        h0 = (label[r] == 0) if oracle or alarm is None else (not alarm)
        if h0:
            kf[0].update(n_[r], vn[r])
            kf[1].update(e_[r], ve[r])
    return out
