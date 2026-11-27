"""Tests of the PX4 ULog loader and the hybrid injection invariants, on a synthetic fake ULog (no real data needed)."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from ten_layer_detector.io import px4_ulog_loader as L
from ten_layer_detector.schema import CANONICAL_COLUMNS, schema_problems


def _fake_ulog(hdop, sats, gps_hz=2.0, dur=90.0, hw="PX4_FMU_V3", seed=0):
    """Minimal stand-in for pyulog.ULog with the topics the loader reads. Boot clock starts at 1000 s."""
    rng = np.random.default_rng(seed)
    t0 = 1000.0
    us = lambda t: np.round(t * 1e6).astype(np.int64)
    tg = t0 + 0.037 + np.arange(0, dur, 1.0 / gps_hz)  # fixes do not sit on grid edges
    n = len(tg)
    gps = {"timestamp": us(tg), "lat": np.full(n, 195000000) + np.arange(n) * 3, "lon": np.full(n, 730000000) + np.arange(n) * 2, "alt": np.full(n, 20000) + np.arange(n),
           "vel_n_m_s": np.sin(tg / 7), "vel_e_m_s": np.cos(tg / 7), "vel_d_m_s": np.zeros(n), "hdop": np.asarray(hdop(n), float), "vdop": np.ones(n), "satellites_used": np.asarray(sats(n), float),
           "fix_type": np.full(n, 3.0), "eph": np.full(n, 0.5), "epv": np.full(n, 0.8), "time_utc_usec": us(1.7e9 + (tg - t0))}
    ti = t0 + np.arange(0, dur, 0.005)  # 200 Hz IMU
    imu = {"timestamp": us(ti), **{f"accelerometer_m_s2[{k}]": v + 0.01 * rng.standard_normal(len(ti)) for k, v in enumerate((0.1, -0.2, -9.81))},
           **{f"gyro_rad[{k}]": 0.001 * rng.standard_normal(len(ti)) for k in range(3)}}
    ta = t0 + np.arange(0, dur, 0.05)
    yaw = 0.01 * (ta - t0)
    att = {"timestamp": us(ta), "q[0]": np.cos(yaw / 2), "q[1]": np.zeros(len(ta)), "q[2]": np.zeros(len(ta)), "q[3]": np.sin(yaw / 2)}
    tb = t0 + np.arange(0, dur, 0.2)
    air = {"timestamp": us(tb), "baro_alt_meter": 100.0 + 0.5 * np.sin(tb)}
    ts = t0 + np.arange(0, dur, 0.1)
    sp = {"timestamp": us(ts), "vx": 1.0 + 0 * ts, "vy": -0.5 + 0 * ts}
    topics = {"vehicle_gps_position": gps, "sensor_combined": imu, "vehicle_attitude": att, "vehicle_air_data": air, "vehicle_local_position_setpoint": sp}
    fake = SimpleNamespace(msg_info_dict={"ver_hw": hw}, data_list=[SimpleNamespace(name=k, multi_id=0, data=v) for k, v in topics.items()],
                           start_timestamp=us(t0), last_timestamp=us(t0 + dur))
    return fake, t0


@pytest.fixture()
def patched(monkeypatch):
    def go(**kw):
        fake, t0 = _fake_ulog(**kw)
        import pyulog
        monkeypatch.setattr(pyulog, "ULog", lambda path: fake)
        return L.load_ulog("synthetic.ulg"), t0
    return go


def test_provenance_rules():
    const = lambda n: np.full(n, 15)
    assert L.gps_provenance("PX4_FMU_V3", np.zeros(50), const(50)) == "simulated_gps"      # hdop 0 and constant satellites
    assert L.gps_provenance("PX4_SITL", np.full(50, 0.7), np.arange(50)) == "simulated_gps"  # SITL is always simulated
    hd = np.linspace(0.5, 0.6, 50)
    sv = np.r_[np.full(25, 18), np.full(25, 22)]
    assert L.gps_provenance("PX4_FMU_V3", hd, sv) == "real_gps"
    assert L.gps_provenance("PX4_FMU_V5", hd, const(50)) == "real_gps"  # varying hdop alone is enough for non-SITL logs


def test_loader_tags_logs(patched):
    (fr, meta), _ = patched(hdop=lambda n: np.zeros(n), sats=lambda n: np.full(n, 15))
    assert meta["gps_provenance"] == "simulated_gps" and fr[0]["gps_provenance"].iloc[0] == "simulated_gps"
    (fr, meta), _ = patched(hdop=lambda n: 0.5 + 0.1 * (np.arange(n) % 2), sats=lambda n: 18 + (np.arange(n) % 5))
    assert meta["gps_provenance"] == "real_gps"


def test_grid_hold_and_aggregation(patched):
    (frames, meta), t0 = patched(hdop=lambda n: np.full(n, 0.55), sats=lambda n: 18 + (np.arange(n) % 5), gps_hz=2.0)
    assert len(frames) == 1
    f = frames[0]
    assert not schema_problems(f, list(CANONICAL_COLUMNS))
    dt = np.diff(f["t_gnss_s"].to_numpy())
    assert np.allclose(dt, 0.1, atol=1e-9)                                   # uniform 10 Hz grid
    # a 2 Hz receiver: one new fix every 5 rows; flags mark exactly those rows
    new = f["gps_new"].to_numpy().astype(bool)
    idx = np.flatnonzero(new)
    assert set(np.diff(idx)) == {5}
    # between fixes the GPS value is held, at fixes it changes
    lat = f["lat_deg"].to_numpy()
    assert np.all(np.diff(lat)[~new[1:]] == 0) and np.all(np.diff(lat)[new[1:]] > 0)
    # IMU is a cell mean of 20 samples per cell: noise std 0.01 shrinks to about 0.01/sqrt(20)
    assert abs(f["acc_bz_mps2"].mean() + 9.81) < 0.01
    assert f["acc_bz_mps2"].std() < 0.01
    # barometer cell mean follows the 0.5 m sinusoid, attitude yaw follows the quaternion
    assert 99.4 < f["baro_alt_m"].min() and f["baro_alt_m"].max() < 100.6
    assert np.isclose(f["yaw_rad"].iloc[-1], 0.01 * f["t_gnss_s"].iloc[-1] + 0.01 * 0.1, atol=0.01)
    assert np.allclose(f["cmd_vn_mps"], 1.0) and np.allclose(f["cmd_ve_mps"], -0.5)
    assert meta["time_check"]["jitter_s"] < 1e-6


def test_hold_latest_is_causal():
    t = np.array([0.0, 1.0, 2.0])
    v = np.array([10.0, 20.0, 30.0])
    out, age = L.hold_latest(t, v, np.array([-0.5, 0.0, 0.99, 1.0, 2.5]))
    assert np.isnan(out[0]) and np.isinf(age[0])
    assert list(out[1:]) == [10.0, 10.0, 20.0, 30.0]
    assert np.allclose(age[1:], [0.0, 0.99, 0.0, 0.5])


def test_valid_segments_minimum_length():
    valid = np.r_[np.ones(30, bool), np.zeros(5, bool), np.ones(700, bool)]
    segs = L.valid_segments(valid, 0.1, 60.0)
    assert segs == [(35, 735)]


def test_injection_changes_only_gps_after_onset(patched):
    from ten_layer_detector import build_px4_hybrid as B

    (frames, _), _ = patched(hdop=lambda n: np.full(n, 0.55), sats=lambda n: 18 + (np.arange(n) % 5), dur=120.0)
    src = frames[0]
    rng = np.random.default_rng(1)
    for kind, acc in (("consistent_takeover", 0.2), ("step", None), ("ramp", None)):
        h, _ = B.inject(src, kind, rng, acc, f"x_{kind}")
        s = src.iloc[: len(h)].reset_index(drop=True)
        pre = h["t_gnss_s"].to_numpy() < B.ONSET
        for c in B.UNTOUCHED + ["vel_d_mps", "fix_type", "t_gnss_s", "gps_new"]:
            assert np.array_equal(h[c].to_numpy(), s[c].to_numpy(), equal_nan=True), c
        for c in ("lat_deg", "lon_deg", "vel_n_mps", "vel_e_mps"):
            assert np.array_equal(h[c].to_numpy()[pre], s[c].to_numpy()[pre]), c  # bit-identical before onset
        assert np.any(h["lat_deg"].to_numpy()[~pre] != s["lat_deg"].to_numpy()[~pre])
        assert not schema_problems(h, list(CANONICAL_COLUMNS))
        assert (h["label"].to_numpy() == (~pre).astype(int)).all()
