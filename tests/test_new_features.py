import numpy as np

from ten_layer_detector.features import EARTH_R, compute_features
from ten_layer_detector.sim import generate_session


def _north_offset(frame, metres, start_s, end_s):
    out = frame.copy()
    t = out["t_gnss_s"].to_numpy()
    on = (t >= start_s) & (t < end_s)
    out.loc[on, "lat_deg"] += np.degrees(metres / EARTH_R)
    return out


def test_dead_reckoning_ignores_short_jump_but_keeps_persistent_step():
    base = generate_session(attack_type="clean", seed=5)
    short = compute_features(_north_offset(base, 20.0, 30.0, 33.0), ["dead_reckoning_m"])["dead_reckoning_m"].to_numpy()
    step = compute_features(_north_offset(base, 20.0, 30.0, 61.0), ["dead_reckoning_m"])["dead_reckoning_m"].to_numpy()
    ref = compute_features(base, ["dead_reckoning_m"])["dead_reckoning_m"].to_numpy()
    after = slice(380, 600)
    assert step[after].min() > ref[after].max() + 10.0
    assert short.max() < ref.max() + 5.0


def test_cn0_rise_and_fall_have_opposite_signs():
    base = generate_session(attack_type="clean", seed=8)  # no nuisance events
    t = base["t_gnss_s"].to_numpy()
    up, down = base.copy(), base.copy()
    up.loc[t >= 30, "cn0_dbhz"] += 6.0
    down.loc[t >= 30, "cn0_dbhz"] -= 6.0
    fu = compute_features(up, ["cn0_rise_db", "cn0_fall_db"])
    fd = compute_features(down, ["cn0_rise_db", "cn0_fall_db"])
    assert fu["cn0_rise_db"].iloc[-1] > 5.0 and fu["cn0_fall_db"].iloc[-1] < 1.0
    assert fd["cn0_fall_db"].iloc[-1] > 5.0 and fd["cn0_rise_db"].iloc[-1] < 1.0


def test_long_imu_residual_is_causal_and_finite():
    s = generate_session(attack_type="consistent_takeover", seed=2)
    a = compute_features(s, ["imu_resid_long_mps2"])["imu_resid_long_mps2"].to_numpy()
    cut = s.copy()
    cut.iloc[300:, cut.columns.get_loc("acc_bx_mps2")] += 5.0
    b = compute_features(cut, ["imu_resid_long_mps2"])["imu_resid_long_mps2"].to_numpy()
    assert np.isfinite(a).all() and (a[:300] == b[:300]).all()


def test_quiet_nuisances_option_is_opt_in_and_reduces_satellite_flicker():
    import numpy as np

    from ten_layer_detector.sim import generate_session

    base = generate_session(attack_type="clean", seed=11, session_id="a")
    same = generate_session(attack_type="clean", seed=11, session_id="a", realism={})
    assert base.equals(same)
    quiet = generate_session(attack_type="clean", seed=11, session_id="a", realism={"quiet": {"tracking_s": 3.0, "hysteresis_db": 3.0}})
    changes = lambda f: int(np.sum(np.diff(f["num_sv"].to_numpy()) != 0))
    assert changes(quiet) <= changes(base)
    assert set(quiet.columns) == set(base.columns)


def test_reset_flag_features():
    import numpy as np
    import pandas as pd

    from ten_layer_detector.config import DEFAULT_DETECTOR_CONFIG as CFG
    from ten_layer_detector.features import compute_features, reset_flags

    lock = np.r_[np.arange(0, 3000, 100.0), np.arange(0, 10000, 100.0)]  # reset at row 30
    df = pd.DataFrame({"t_gnss_s": np.arange(len(lock)) * 0.1, "lock_ms": lock})
    assert reset_flags(df).sum() == 1 and reset_flags(df)[30]
    f = compute_features(df, ["since_reset_s", "reset_recent_5s"], CFG)
    assert f["since_reset_s"].iloc[0] == 30.0 and f["since_reset_s"].iloc[30] == 0.0
    assert abs(f["since_reset_s"].iloc[40] - 1.0) < 1e-9
    assert f["reset_recent_5s"].iloc[40] == 1.0 and f["reset_recent_5s"].iloc[10] == 0.0 and f["reset_recent_5s"].iloc[45] == 1.0
    assert f["reset_recent_5s"].iloc[30 + 51] == 0.0


# ---- CODE_FIX_PLAN step 3: ionosphere sign and the code-carrier level-shift feature ----
def test_ionosphere_delays_the_code_and_advances_the_carrier_by_the_same_amount():
    import numpy as np

    from ten_layer_detector.sim import generate_session
    from ten_layer_detector.sim.realism import iono_delay

    L1 = 299_792_458.0 / 1575.42e6
    a = generate_session(attack_type="clean", seed=21, session_id="a")
    b = generate_session(attack_type="clean", seed=21, session_id="a", realism={"ionosphere": True})
    d_code = (b["pr_m"] - a["pr_m"]).to_numpy()
    d_carrier = ((b["cp_cycles"] - a["cp_cycles"]) * L1).to_numpy()
    assert np.allclose(d_code, -d_carrier, atol=1e-6) and d_code.min() > 3.0  # opposite signs, same size: code - carrier carries twice the delay
    t = np.arange(0, 60, 0.1)
    zenith = iono_delay(np.random.default_rng([3, 11]), np.full_like(t, 90.0), t)
    low = iono_delay(np.random.default_rng([3, 11]), np.full_like(t, 30.0), t)
    assert 2.7 < zenith.mean() < 13.2  # vertical delay 3-12 m with a 10 % slow variation
    assert abs(low.mean() / zenith.mean() - 1.0 / np.sqrt(1.0 - (0.9782 * np.cos(np.deg2rad(30.0))) ** 2)) < 0.02  # thin-shell obliquity


def _cmc_frame(n=600, step_at=None, step_m=0.0, reset_at=None):
    import numpy as np
    import pandas as pd

    L1 = 299_792_458.0 / 1575.42e6
    rng = np.random.default_rng(4)
    t = np.arange(n) * 0.1
    cmc = 5.0 + rng.normal(0.0, 0.5, n)
    if step_at is not None:
        cmc[step_at:] += step_m
    lock = t * 1000.0
    if reset_at is not None:
        lock[reset_at:] = (t[reset_at:] - t[reset_at]) * 1000.0
        cmc[reset_at:] += 1500.0  # a new integer ambiguity
    return pd.DataFrame({"t_gnss_s": t, "pr_m": cmc, "cp_cycles": np.zeros(n), "lock_ms": lock})


def test_cmc_shift_sees_a_level_shift_and_is_quiet_on_noise():
    import numpy as np

    from ten_layer_detector.config import DEFAULT_DETECTOR_CONFIG as CFG
    from ten_layer_detector.features import compute_features

    quiet = compute_features(_cmc_frame(), ["cmc_shift_m"], CFG)["cmc_shift_m"].to_numpy()
    assert quiet[140:].max() < 0.8  # noise 0.5 m averaged over 1 s, against a 10 s median
    f = compute_features(_cmc_frame(step_at=300, step_m=15.0), ["cmc_shift_m"], CFG)["cmc_shift_m"].to_numpy()
    assert f[302] > 3.0 and f[310:320].min() > 12.0  # the 1 s mean climbs about 1.5 m per sample, then shows the full 15 m
    assert f[290] < 0.8 and f[430] < 0.8  # quiet before, and absorbed once the reference window has moved on (alarm already raised)


def test_cmc_shift_is_zero_after_a_lock_reset():
    from ten_layer_detector.config import DEFAULT_DETECTOR_CONFIG as CFG
    from ten_layer_detector.features import compute_features

    f = compute_features(_cmc_frame(reset_at=300), ["cmc_shift_m"], CFG)["cmc_shift_m"].to_numpy()
    assert f[300:430].max() == 0.0  # no judgement for 13 s while the reference window mixes two ambiguities
