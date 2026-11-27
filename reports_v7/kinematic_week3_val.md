# Kinematic estimator Week 3: validation (simulated)

Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` Week 3, config `configs/kinematic_week3_plan.json`. LightGBM, persistence 5, calibrated at 0.5 FA/h on the calibration split of sim_t3_val.

Step 1: 20 features -> 18 (Spearman |rho| > 0.85, lower LightGBM gain dropped).

- imu_resid_mps2 vs imu_resid_long_mps2: |rho| 0.96, dropped imu_resid_long_mps2
- cn0_rise_db vs cn0_fall_db: |rho| 0.86, dropped cn0_fall_db

Kept: posvel_mps, imu_resid_mps2, baro_resid_m, implied_accel_mps2, cn0_shift_db, cn0_std_drop_db, hdop_change, sv_change, clk_innov_ns, clk_drift_step_nsps, allan_dev_nsps, lock_reset, code_carrier_m, cn0_rise_db, sv_drop, hdop_rise, dead_reckoning_m, const_diff_m

Pairs above 0.85 among kept + new features: none

| set | features | detection | consistent takeover | weak detection | weak CT | FA/h hold-out (upper 95%) | p90 delay s |
|---|---|---|---|---|---|---|---|
| S_v3_reference | 20 | 0.873 | 0.556 | 0.819 | 0.250 | 0.31 (0.53) | 16.9 |
| A | 18 | 0.849 | 0.444 | 0.781 | 0.183 | 0.43 (0.68) | 19.9 |
| B | 26 | 0.968 | 0.778 | 0.955 | 0.717 | 0.96 (1.31) | 13.1 |
| C | 27 | 0.968 | 0.778 | 0.955 | 0.733 | 0.94 (1.28) | 13.6 |

Acceptance rule (consistent takeover +0.03 on both sets, weak detection not lower, hold-out FA <= 1.0):

- B_vs_A: {'gain_ct_val': 0.33333333333333337, 'gain_ct_weak': 0.5333333333333333, 'weak_detection_not_lower': True, 'far_hold_ok': True, 'accepted': True}
- C_vs_B: {'gain_ct_val': 0.0, 'gain_ct_weak': 0.016666666666666607, 'weak_detection_not_lower': True, 'far_hold_ok': True, 'accepted': False}

Accepted full system: **B**. Sample sizes are small (about 60 and 28 consistent-takeover sessions); a 0.03 margin is inside sampling noise.
