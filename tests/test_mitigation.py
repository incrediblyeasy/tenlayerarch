import numpy as np
import pandas as pd

from ten_layer_detector.mitigation import CapParams, run_cap

G = 9.80665
DT = 0.1


def flight(n=600, vel=(8.0, 3.0), offset=None, onset=None, end=None):
    """Ideal level body, constant velocity; the offset is added to the reported position between onset and end."""
    t = np.arange(n) * DT
    pn, pe = vel[0] * t, vel[1] * t
    if offset is not None:
        m = (t >= onset) & ((t < end) if end is not None else True)
        pn = pn + np.where(m, offset[0], 0.0)
        pe = pe + np.where(m, offset[1], 0.0)
    lat0 = 40.0
    return pd.DataFrame({
        "t_gnss_s": t, "lat_deg": lat0 + np.rad2deg(pn / 6_378_137.0), "lon_deg": 10.0 + np.rad2deg(pe / (6_378_137.0 * np.cos(np.deg2rad(lat0)))),
        "alt_m": 100.0, "vel_n_mps": vel[0], "vel_e_mps": vel[1], "vel_d_mps": 0.0, "roll_rad": 0.0, "pitch_rad": 0.0, "yaw_rad": 0.0,
        "acc_bx_mps2": 0.0, "acc_by_mps2": 0.0, "acc_bz_mps2": -G, "gyr_bx_rps": 0.0, "gyr_by_rps": 0.0, "gyr_bz_rps": 0.0, "label": 0, "session_id": "s",
    })


P = CapParams(L_m=10.0, T_s=2, R_s=5)


def true_track(n=600, vel=(8.0, 3.0)):
    t = np.arange(n) * DT
    return vel[0] * t, vel[1] * t


def test_clean_flight_never_holds():
    r = run_cap(flight(), P)
    assert not r["hold"].any() and r["hold_events"] == 0


def test_step_attack_is_capped_near_the_limit():
    f = flight(offset=(120.0, 0.0), onset=30.0)
    r = run_cap(f, P)
    tn, te = true_track()
    t = np.arange(600) * DT
    err = np.hypot(r["north"] - tn, r["east"] - te)  # output against the true track (the first row is the origin of both)
    assert r["hold"][t >= 33.0].all()  # T = 2 s of consecutive exceedances, then hold
    assert err[t >= 33.0].max() < P.L_m + 2.0  # after the switch: within L plus the drift of an ideal IMU
    assert err[t >= 30.0].max() <= 121.0  # before the switch the output follows the 120 m offset


def test_hold_ends_after_r_seconds_when_gnss_agrees_again():
    f = flight(offset=(120.0, 0.0), onset=30.0, end=40.0)
    r = run_cap(f, P)
    t = np.arange(600) * DT
    assert r["hold"][(t >= 33.0) & (t < 40.0)].all()
    assert not r["hold"][t >= 40.0 + P.R_s + 1.5].any()  # back on GNSS once d < L for R seconds
    assert r["hold_events"] == 1


def test_deterministic():
    f = flight(offset=(50.0, 20.0), onset=25.0)
    a, b = run_cap(f, P), run_cap(f, P)
    assert np.array_equal(a["north"], b["north"]) and np.array_equal(a["hold"], b["hold"])


def test_warmup_is_never_held():
    f = flight(offset=(200.0, 0.0), onset=3.0)  # a huge offset inside the warm-up
    r = run_cap(f, P)
    assert not r["hold"][: int(10.0 / DT)].any()
