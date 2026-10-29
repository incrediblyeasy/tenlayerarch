"""Opt-in realism options for the simulator (SIMULATOR_IMPROVEMENTS.md, C3-C7).

Every option is off by default. All randomness here comes from its own stream, seeded
(seed, 11), so enabling an option never changes the base world (trajectory, sky, clock,
noise) of a session. All parameter values are assumptions, to be replaced by calibration
once bench data exist (C8).
"""
from __future__ import annotations

import numpy as np

from .gnss_model import gauss_markov

GRAVITY = 9.80665

# C7 platform classes: ranges for speed, position oscillation, altitude, and whether yaw follows the velocity.
PLATFORMS = {
    "multirotor_hover": dict(speed=(0.0, 1.5), amp=(0.5, 4.0), period=(20.0, 60.0), alt=(10.0, 50.0), alt_amp=(0.0, 2.0), yaw_follows_velocity=False),
    "multirotor_maneuver": dict(speed=(0.0, 6.0), amp=(2.0, 25.0), period=(25.0, 90.0), alt=(20.0, 80.0), alt_amp=(0.0, 6.0), yaw_follows_velocity=False),
    "fixed_wing": dict(speed=(15.0, 30.0), amp=(50.0, 200.0), period=(60.0, 120.0), alt=(100.0, 300.0), alt_amp=(0.0, 15.0), yaw_follows_velocity=True),
    "large_slow": dict(speed=(0.0, 4.0), amp=(5.0, 40.0), period=(60.0, 150.0), alt=(30.0, 120.0), alt_amp=(0.0, 4.0), yaw_follows_velocity=False),
}


def _rot(roll, pitch, yaw):
    """Body-to-NED rotation matrices, shape (n, 3, 3), ZYX Euler angles."""
    cr, sr, cp, sp, cy, sy = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw)
    R = np.empty((roll.size, 3, 3))
    R[:, 0] = np.stack((cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr), axis=1)
    R[:, 1] = np.stack((sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr), axis=1)
    R[:, 2] = np.stack((-sp, cp * sr, cp * cr), axis=1)
    return R


GRAVITY_G = GRAVITY


def imu_grade_params(grade: str, dt: float) -> dict:
    """Noise parameters of an IMU grade.

    consumer: the values used in every result so far (assumptions, see realistic_imu).
    tactical: accelerometer and gyro noise and initial biases from Table II of Xie et al. (IEEE TNSE 2026),
    converted to per-sample values at sample interval dt (arithmetic in configs/b1_imu_grade.json).
    Terms Table II does not give (scale factor, bias random walk, attitude-estimate error) are scaled by
    stated assumptions, also written in that config.
    """
    if grade == "consumer":
        return dict(acc_white=0.2, acc_bias_sd=0.1, acc_rw=0.003, scale_sd=0.005, gyr_white=0.01, gyr_bias_sd=0.005, att_bias=0.01, att_white=0.005)
    if grade == "tactical":
        acc_bias = 3.21e-4 * GRAVITY_G  # m/s^2
        return dict(
            acc_white=1.04e-5 * GRAVITY_G * np.sqrt(1.0 / (2.0 * dt)),  # one-sided density g/sqrt(Hz) -> per-sample sd
            acc_bias_sd=acc_bias,
            acc_rw=0.003 * acc_bias / 0.1,  # assumption: scaled with the bias ratio
            scale_sd=0.0005,  # assumption: ten times better than consumer
            gyr_white=np.deg2rad(3.43e-2) / np.sqrt(dt),  # angle random walk deg/sqrt(s) -> per-sample sd
            gyr_bias_sd=np.deg2rad(1.81e-2),
            att_bias=0.001,  # assumption: 0.06 degrees (tactical-grade attitude solution)
            att_white=0.0005,
        )
    raise ValueError(f"unknown imu grade {grade!r}")


def realistic_imu(orng: np.random.Generator, true_acc: np.ndarray, yaw: np.ndarray, dt: float, grade: str = "consumer"):
    """Thrust-aligned attitude and the measurements of an entry-level IMU.

    The body z axis follows the specific force (thrust or lift), so horizontal acceleration is
    seen through tilt, not through body x/y specific force. Returns (acc_body, gyro_body,
    roll_est, pitch_est). Assumed values: accelerometer white noise 0.2 m/s^2 (vibration),
    turn-on bias sd 0.1 m/s^2, bias random walk 0.003 m/s^2/sqrt(s), scale-factor error sd 0.5 %;
    gyro white noise 0.01 rad/s, turn-on bias sd 0.005 rad/s; attitude estimate error sd 0.005 rad
    white plus 0.01 rad bias.
    """
    n = true_acc.shape[0]
    g = imu_grade_params(grade, dt)
    f = true_acc - np.array([0.0, 0.0, GRAVITY])  # specific force, NED
    zb = -f / np.linalg.norm(f, axis=1, keepdims=True)  # body z (down) axis in NED
    zy = np.stack((np.cos(-yaw) * zb[:, 0] - np.sin(-yaw) * zb[:, 1], np.sin(-yaw) * zb[:, 0] + np.cos(-yaw) * zb[:, 1], zb[:, 2]), axis=1)
    pitch = np.arctan2(zy[:, 0], zy[:, 2])
    roll = np.arctan2(-zy[:, 1], np.hypot(zy[:, 0], zy[:, 2]))
    R = _rot(roll, pitch, yaw)
    f_body = np.einsum("nji,nj->ni", R, f)
    sf = 1.0 + orng.normal(0.0, g["scale_sd"], 3)
    bias = orng.normal(0.0, g["acc_bias_sd"], 3) + np.cumsum(orng.normal(0.0, g["acc_rw"] * np.sqrt(dt), (n, 3)), axis=0)
    acc = f_body * sf + bias + orng.normal(0.0, g["acc_white"], (n, 3))
    phi_d, th_d, psi_d = np.gradient(roll, dt), np.gradient(pitch, dt), np.gradient(np.unwrap(yaw), dt)
    gyr = np.stack(
        (
            phi_d - psi_d * np.sin(pitch),
            th_d * np.cos(roll) + psi_d * np.sin(roll) * np.cos(pitch),
            psi_d * np.cos(roll) * np.cos(pitch) - th_d * np.sin(roll),
        ),
        axis=1,
    )
    gyr = gyr + orng.normal(0.0, g["gyr_bias_sd"], 3) + orng.normal(0.0, g["gyr_white"], (n, 3))
    roll_est = roll + orng.normal(0.0, g["att_bias"]) + orng.normal(0.0, g["att_white"], n)
    pitch_est = pitch + orng.normal(0.0, g["att_bias"]) + orng.normal(0.0, g["att_white"], n)
    return acc, gyr, roll_est, pitch_est


def iono_delay(orng: np.random.Generator, el_deg: np.ndarray, t: np.ndarray) -> np.ndarray:
    """L1 slant ionospheric delay (metres): vertical delay 3-12 m with a slow +-10 % variation,
    times the thin-shell obliquity factor. The code is delayed by this amount and the carrier phase
    advanced by the same amount."""
    vertical = orng.uniform(3.0, 12.0) * (1.0 + 0.1 * np.sin(2 * np.pi * t / orng.uniform(200.0, 600.0) + orng.uniform(0.0, 2 * np.pi)))
    el = np.deg2rad(el_deg)
    return vertical / np.sqrt(1.0 - (0.9782 * np.cos(el)) ** 2)


def multipath(orng: np.random.Generator, n: int, dt: float, el_deg: np.ndarray):
    """Correlated multipath: (position error NED m, per-satellite C/N0 fluctuation dB, pseudorange
    error of satellite 0 in m). Low-elevation satellites are worse. Assumed distributions."""
    tau = orng.uniform(8.0, 25.0)
    pos = np.stack((gauss_markov(orng, n, dt, 1.5, tau), gauss_markov(orng, n, dt, 1.5, tau), gauss_markov(orng, n, dt, 2.5, tau)), axis=1)
    n_sat = el_deg.shape[1]
    cn0 = np.stack([gauss_markov(orng, n, dt, 1.0 + 2.0 * (1.0 - el_deg[0, j] / 90.0), orng.uniform(5.0, 20.0)) for j in range(n_sat)], axis=1)
    pr0 = gauss_markov(orng, n, dt, 0.5 + 1.5 * (1.0 - el_deg[0, 0] / 90.0), orng.uniform(5.0, 20.0))
    return pos, cn0, pr0


def quiet_used(cn0: np.ndarray, lost_dbhz: float, rate_hz: float, tracking_s: float, hysteresis_db: float) -> np.ndarray:
    """Used-satellite mask of a receiver that holds satellites steadily (round 2, Step 2).

    The usable/lost decision looks at the C/N0 averaged over tracking_s seconds and switches
    with hysteresis: a satellite is lost below lost - h/2 and regained above lost + h/2, so
    per-sample noise around the threshold no longer makes satellites flicker. With both
    parameters 0 this is the original per-sample rule.
    """
    w = max(1, int(round(tracking_s * rate_hz)))
    if w > 1:
        c = np.cumsum(np.vstack([np.zeros((1, cn0.shape[1])), cn0]), axis=0)
        k = np.arange(1, cn0.shape[0] + 1)
        lo = np.maximum(0, k - w)
        sm = (c[k] - c[lo]) / (k - lo)[:, None]
    else:
        sm = cn0
    used = np.empty(cn0.shape, dtype=bool)
    state = sm[0] >= lost_dbhz
    h = hysteresis_db / 2.0
    for i in range(cn0.shape[0]):
        state = np.where(state, sm[i] >= lost_dbhz - h, sm[i] >= lost_dbhz + h)
        used[i] = state
    return used
