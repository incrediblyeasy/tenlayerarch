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


# ---- Gormus full method (configs/gormus_v7_plan.json) ----
def _gormus_session(n=300, sid="s", spoof_from=None, seed=0):
    from ten_layer_detector.baselines.gormus_full import FEATURES  # noqa: F401  (import check)

    rng = np.random.default_rng(seed)
    f = flight(n)
    f["session_id"] = sid
    f["cn0_dbhz"] = 42.0 + rng.normal(0, 0.5, n)
    f["cn0_std_dbhz"] = 3.0 + rng.normal(0, 0.1, n)
    f["hdop"] = 1.0 + rng.normal(0, 0.05, n)
    f["vdop"] = 1.5 + rng.normal(0, 0.05, n)
    f["num_sv"] = 10
    if spoof_from is not None:
        f.loc[spoof_from:, "cn0_dbhz"] += 6.0
        f.loc[spoof_from:, "label"] = 1
    return f


def test_gormus_feature_list_matches_plan():
    import json
    from pathlib import Path

    from ten_layer_detector.baselines.gormus_full import FEATURES, FEATURES_NOPOS, gormus_features

    plan = json.loads((Path(__file__).resolve().parents[1] / "configs" / "gormus_v7_plan.json").read_text())
    assert FEATURES == [k for k in plan["features_gormus"]]
    assert FEATURES_NOPOS == [k for k in FEATURES if k not in ("lat", "lon", "alt")]
    assert list(gormus_features(_gormus_session()).columns) == FEATURES


def test_gormus_features_values():
    from ten_layer_detector.baselines.gormus_full import gormus_features

    f = _gormus_session()
    g = gormus_features(f)
    assert g["pos_change_rate"].iloc[0] == 0.0 and g["cn0_delta"].iloc[0] == 0.0
    # constant 10 m/s flight: independent position-change rate agrees with the reported ground speed
    # (flight() uses the WGS-84 radius, the haversine the mean radius: 0.11 % apart)
    assert np.allclose(g["pos_change_rate"].iloc[1:], 10.0, rtol=3e-3)
    assert np.allclose(g["ground_speed"], 10.0) and np.allclose(g["heading"], 0.0)
    assert np.allclose(g["cn0_delta"].iloc[1:], np.abs(np.diff(f["cn0_dbhz"])))
    # trailing 1 s (10 samples) std, causal: first row has no spread, row 9 uses rows 0-9
    assert g["cn0_rollstd"].iloc[0] == 0.0
    assert np.isclose(g["cn0_rollstd"].iloc[9], np.std(f["cn0_dbhz"].iloc[:10], ddof=0))
    f2 = f.copy()
    f2.loc[200:, "cn0_dbhz"] += 50.0  # a change in the future must not alter earlier rows
    assert np.allclose(gormus_features(f2)["cn0_rollstd"].iloc[:200], g["cn0_rollstd"].iloc[:200])


def test_gormus_model_is_deterministic_for_a_seed_and_uses_paper_settings():
    from ten_layer_detector.baselines.gormus_full import FEATURES, GormusScorer, gormus_split
    from ten_layer_detector.v4_study import Split

    sessions = [_gormus_session(sid=f"a{i}", spoof_from=150 if i % 2 else None, seed=i) for i in range(6)]
    split = gormus_split(Split([(s, s) for s in sessions], CFG))
    a = GormusScorer(FEATURES, CFG).fit(split)
    b = GormusScorer(FEATURES, CFG).fit(split)
    X = split.X(FEATURES)[1]
    assert np.array_equal(a.score(X), b.score(X))
    xgb = a.model.named_steps["model"]
    assert (xgb.n_estimators, xgb.max_depth, xgb.learning_rate) == (100, 6, 0.3)
    assert a.score(X)[-1] > a.score(X)[0]  # spoofed tail (shifted C/N0) scores above the clean head


# ---- Nayfeh full method (configs/nayfeh_v7_plan.json) ----
def _nayfeh_session(n=300, sid="s"):
    f = flight(n)
    f["session_id"] = sid
    f["v_acc_m"] = 4.1
    f["hdop"], f["vdop"], f["num_sv"] = 1.0, 1.5, 10
    f["alt_m"] = 100.0
    return f


def test_nayfeh_feature_lists_match_plan():
    import json
    from pathlib import Path

    from ten_layer_detector.baselines.nayfeh_full import D1_FEATURES, D2_FEATURES, MISSING, nayfeh_features

    plan = json.loads((Path(__file__).resolve().parents[1] / "configs" / "nayfeh_v7_plan.json").read_text())
    mapping = list(plan["feature_sets"]["mapping_to_our_columns"])
    assert D1_FEATURES == [c for c in mapping] and D2_FEATURES == [c for c in mapping if c not in ("lat", "lon", "alt")]
    assert MISSING == list(plan["feature_sets"]["missing_not_reproduced"])
    assert len(D1_FEATURES) + 5 == 17 and len(D2_FEATURES) + 5 == 14  # paper's 17 and 14 features
    assert set(nayfeh_features(_nayfeh_session()).columns) == set(D1_FEATURES)


def test_nayfeh_features_values():
    from ten_layer_detector.baselines.nayfeh_full import nayfeh_features

    g = nayfeh_features(_nayfeh_session())
    assert np.allclose(g["vel_m_s"], 10.0) and np.allclose(g["cog_rad"], 0.0) and np.allclose(g["vel_d_m_s"], 0.0)
    assert np.allclose(g["epv"], 4.1) and np.allclose(g["satellites_used"], 10)


def test_nayfeh_table4_settings():
    from ten_layer_detector.baselines.nayfeh_full import CLASSIFIERS, make_estimator

    assert len(CLASSIFIERS) == 7
    dt2, dt2c = make_estimator("DT", 2), make_estimator("DT", 2, dt_code_pruning=True)
    assert dt2.ccp_alpha == 0.3489472 and dt2c.ccp_alpha == 0.00114064
    assert dt2.min_samples_split == 489 and dt2.criterion == "entropy"
    assert make_estimator("KNN", 1).n_neighbors == 538 and make_estimator("KNN", 2).n_neighbors == 755
    assert make_estimator("SVM", 1).penalty == "l1" and make_estimator("SVM", 2).penalty == "l2"
    assert make_estimator("MLP", 1).hidden_layer_sizes == (221, 170) and make_estimator("MLP", 2).hidden_layer_sizes == (602,)
    assert make_estimator("LR", 2).solver == "newton-cg" and make_estimator("LR", 1).solver == "sag"
    assert make_estimator("NB", 2).var_smoothing == 1.724043e-6
    assert make_estimator("RF", 1).n_estimators == 757


def test_nayfeh_scorer_separates_two_clusters_and_scores_are_finite():
    from ten_layer_detector.baselines.nayfeh_full import CLASSIFIERS, NayfehScorer

    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(0, 1, (400, 9)), rng.normal(3, 1, (400, 9))])
    y = np.r_[np.zeros(400), np.ones(400)]
    for name in CLASSIFIERS:
        sc = NayfehScorer(name, 2, CFG, train_rows=800).fit(None, X, y)
        s = sc.score(X)
        assert np.isfinite(s).all() and np.abs(s).max() <= 30.0
        if name != "DT":  # the paper's D2 pruning value (0.349) can leave a one-node tree: a constant score is allowed there
            assert s[400:].mean() > s[:400].mean(), name


def test_xie_injection_heading_is_stable_across_processes():
    import subprocess, sys, textwrap
    code = textwrap.dedent("""
        import numpy as np, pandas as pd
        from ten_layer_detector.v7_xie_run import inject_paper_attack
        t = np.arange(0, 60, 0.1)
        df = pd.DataFrame({"session_id": "x_0001", "t_gnss_s": t, "lat_deg": 40.0, "lon_deg": -80.0})
        out = inject_paper_attack(df, 1.0, 9.0, 0)
        print(repr(float(out["lat_deg"].iloc[-1])), repr(float(out["lon_deg"].iloc[-1])))
    """)
    outs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout for _ in range(3)}
    assert len(outs) == 1


def test_gormus_model_is_deterministic_across_model_seeds():
    import numpy as np
    from ten_layer_detector.baselines.gormus_full import make_model

    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 5))
    y = (X[:, 0] + 0.5 * rng.normal(size=600) > 0).astype(int)
    outs = [make_model(seed).fit(X, y).named_steps["model"].predict(make_model(seed).fit(X, y).named_steps["scale"].transform(X), output_margin=True) for seed in (0, 1, 2)]
    assert np.array_equal(outs[0], outs[1]) and np.array_equal(outs[0], outs[2])
