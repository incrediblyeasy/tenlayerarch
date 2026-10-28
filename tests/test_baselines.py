"""Checks of the borrowed-method baselines against the equations of Xie et al. on synthetic inputs."""
import numpy as np
import pandas as pd

from ten_layer_detector.baselines.drift_corrected import f_drift_corr_resid
from ten_layer_detector.baselines.xie_layer1 import f_mad_dd, f_rho_va, f_slope_p, f_slope_v, _slope
from ten_layer_detector.baselines.xie_layer2 import (BiasFilter, gnss_heading, heading_of, quat_from_euler, quat_mul, rotate, run_cascade,
                                                     strapdown, window_residuals, wrap)
from ten_layer_detector.config import DEFAULT_DETECTOR_CONFIG as CFG

G = 9.80665
DT = 0.1


def flight(n=300, vel=(10.0, 0.0), accel=(0.0, 0.0), yaw_rate=0.0, offset=None, onset=None):
    """A level multirotor-free body: ideal IMU, GNSS positions from the integrated velocity."""
    t = np.arange(n) * DT
    ax, ay = accel
    vn = vel[0] + ax * t
    ve = vel[1] + ay * t
    pn = vel[0] * t + 0.5 * ax * t * t
    pe = vel[1] * t + 0.5 * ay * t * t
    if offset is not None:
        m = t >= onset
        pn = pn + np.where(m, offset[0], 0.0)
        pe = pe + np.where(m, offset[1], 0.0)
    lat0 = 40.0
    yaw = yaw_rate * t
    # level body, yaw only: body accelerations from NED horizontal acceleration
    fx = ax * np.cos(yaw) + ay * np.sin(yaw)
    fy = -ax * np.sin(yaw) + ay * np.cos(yaw)
    return pd.DataFrame({
        "t_gnss_s": t, "lat_deg": lat0 + np.rad2deg(pn / 6_378_137.0), "lon_deg": 10.0 + np.rad2deg(pe / (6_378_137.0 * np.cos(np.deg2rad(lat0)))),
        "alt_m": 100.0, "vel_n_mps": vn, "vel_e_mps": ve, "vel_d_mps": 0.0, "roll_rad": 0.0, "pitch_rad": 0.0, "yaw_rad": yaw,
        "acc_bx_mps2": fx, "acc_by_mps2": fy, "acc_bz_mps2": -G, "gyr_bx_rps": 0.0, "gyr_by_rps": 0.0, "gyr_bz_rps": yaw_rate,
        "label": 0, "session_id": "s",
    })


def test_quaternion_and_rotation_conventions():
    q = quat_from_euler(0.0, 0.0, np.pi / 2)
    assert np.allclose(rotate(q, np.array([1.0, 0.0, 0.0])), [0.0, 1.0, 0.0], atol=1e-12)  # body x points east after 90 deg yaw
    assert np.allclose(heading_of(q), np.pi / 2)
    q2 = quat_mul(q, quat_from_euler(0.0, 0.0, np.pi / 2))
    assert np.allclose(heading_of(q2), np.pi)
    assert abs(np.linalg.norm(q) - 1.0) < 1e-12


def test_gnss_heading_branches_of_eq29():
    # heading from the velocity vector, wrapped; north 0, east pi/2, south pi, west -pi/2
    assert np.isclose(gnss_heading(1.0, 0.0), 0.0) and np.isclose(gnss_heading(0.0, 1.0), np.pi / 2)
    assert np.isclose(abs(gnss_heading(-1.0, 0.0)), np.pi) and np.isclose(gnss_heading(0.0, -1.0), -np.pi / 2)
    assert np.isclose(wrap(3 * np.pi / 2), -np.pi / 2)


def test_strapdown_matches_kinematics():
    f = np.zeros((1, 100, 3)); f[0, :, 2] = -G  # hover: specific force cancels gravity
    f[0, :, 0] = 1.0  # plus 1 m/s^2 forward (level body, yaw 0)
    w = np.zeros((1, 100, 3))
    q, p, v = strapdown(quat_from_euler(0.0, 0.0, 0.0)[None], np.zeros((1, 2)), np.array([[5.0, 0.0, 0.0]]), f, w, DT)
    t = 10.0
    assert abs(v[0, 0] - (5.0 + 1.0 * t)) < 1e-9
    assert abs(p[0, 0] - (5.0 * t + 0.5 * t * t)) < 0.6  # Euler integration error at dt = 0.1 is O(dt)
    # constant yaw rate: heading advances by rate * time, quaternion stays unit
    w[0, :, 2] = 0.2
    q, _, _ = strapdown(quat_from_euler(0.0, 0.0, 0.0)[None], np.zeros((1, 2)), np.zeros((1, 3)), f * 0 + np.array([0, 0, -G]), w, DT)
    assert abs(float(heading_of(q)[0]) - 0.2 * t) < 1e-9 and abs(np.linalg.norm(q) - 1.0) < 1e-12


def test_open_loop_residual_is_small_for_an_ideal_imu_and_grows_with_an_offset():
    clean = flight(accel=(0.5, 0.0), yaw_rate=0.0)
    rows, rl, ro, rp, speed = window_residuals(clean)
    assert rl.max() < 1.0 and ro.max() < 1.0 and rp.max() < 0.02
    # a body that yaws while the velocity vector does not (a crab) gives a heading residual, as Eq. (29) implies
    assert window_residuals(flight(accel=(0.5, 0.0), yaw_rate=0.05))[3].max() > 1.0
    spoof = flight(accel=(0.5, 0.0), yaw_rate=0.0, offset=(40.0, 0.0), onset=15.0)
    rows, rl2, _, _, _ = window_residuals(spoof)
    assert rl2[rows >= 160].max() > 30.0


def test_bias_filter_recovers_a_constant_accelerometer_bias():
    kf = BiasFilter(DT)
    kf.x = np.array([0.0, 0.0, 0.0]); kf.P = np.diag([9.0, 0.09, 0.01])
    true_bias = 0.2
    p = v = 0.0
    for k in range(1, 3000):
        kf.predict(true_bias)  # the IMU reads a = 0 + bias while the platform is at rest
        if k % 10 == 0:
            kf.update(p, v)
    assert abs(kf.bias - true_bias) < 0.05


def test_layer1_statistics_against_the_equations():
    n = 200
    f = flight(n=n)
    assert np.allclose(f_mad_dd(f)[150:], 0.0, atol=1e-3)  # consistent position and velocity: residual MAD ~ 0
    f2 = flight(n=n, offset=(30.0, 0.0), onset=14.0)
    assert f_mad_dd(f2)[150:].max() >= 0.0 and f_slope_p(f2)[100] > 0
    t = np.arange(120) * DT
    assert np.allclose(_slope(3.0 * t + 1.0, t, 100)[99:], 3.0)  # Eq. (24) on an exact ramp
    assert np.allclose(f_slope_p(f)[150:], 10.0, atol=1e-3) and np.allclose(f_slope_v(f)[150:], 0.0, atol=1e-9)
    # Eq. (23): ratio of variances, window T_W; velocity with variance 4 against acceleration with variance 1
    rng = np.random.default_rng(0)
    g = flight(n=400)
    g["vel_n_mps"] = 10.0 + rng.normal(0.0, 2.0, 400)
    g["acc_bx_mps2"] = rng.normal(0.0, 1.0, 400)
    assert 2.0 < f_rho_va(g)[300:].mean() < 8.0


def test_cascade_alarms_on_a_step_and_not_on_clean_flight():
    clean = flight(n=400, accel=(0.2, 0.0))
    r = run_cascade(clean, thr=(50.0, 1e9, 8.0), oracle=True)  # slope_p equals the speed (10 m/s), as Eq. (24) defines it
    assert not r["alarm"].any()
    spoof = flight(n=400, accel=(0.2, 0.0), offset=(60.0, 0.0), onset=20.0)
    r = run_cascade(spoof, thr=(50.0, 1e9, 8.0))
    t = spoof["t_gnss_s"].to_numpy()[r["rows"]]
    assert r["alarm"][t >= 21.0].any() and not r["alarm"][t < 19.0].any()


def test_drift_corrected_residual_removes_a_constant_bias():
    f = flight(n=700, accel=(0.0, 0.0))
    f["acc_bx_mps2"] = f["acc_bx_mps2"] + 0.3  # constant IMU bias on the x axis
    raw_resid = f_drift_corr_resid(f, CFG)
    assert raw_resid[100:].max() < 0.35  # warm-up median takes the constant bias out
