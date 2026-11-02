# Simulated GNSS-spoofing dataset for UAVs

All data are **simulated** (no real spoofing recordings). Clean-flight nuisances (satellite drops, HDOP jumps) are calibrated to 12 real clean flights from one site.

## Contents
One file, one metadata file:
- `gnss_spoofing_dataset.csv.gz`: 11,540 sessions, 6,924,000 rows, with a `split` column (`train` = 4,420 sessions for fitting and calibration; `test` = 7,120 sessions, held out, seeds never used for fitting).
- `gnss_spoofing_sessions_meta.json`: one record per session, with the same `split` field.
Source datasets in our code archive: `sim_r2_val` (hash `dbb850779ae3e0b8`) and `sim_r2_test` (hash `2917ef6fd711fccf`). Split by `session_id` (use the `split` column); never split rows randomly.

## Session mix
- Train: 4000 clean + 60 per attack type (7 types). Test: 6000 clean + 160 per attack type.
- Attack types: `static`, `step`, `ramp`, `step_then_ramp`, `ramp_then_step`, `consistent_takeover`, `dynamic_takeover`.
- Four airframes (meta `platform`): multirotor_hover, multirotor_maneuver, fixed_wing, large_slow. Half the attackers are matched-power.
- Each session is 60 s at 10 Hz. Attack onset is 15-35 s; `label` = 1 from the onset, 0 before it and in clean sessions.

## Columns (`sessions.csv.gz`)
`session_id, split, source, t_gnss_s, t_host_ns, label, attack_type, attack_onset_s` (labels, never use as inputs);
GNSS position/velocity: `lat_deg, lon_deg, alt_m, vel_n_mps, vel_e_mps, vel_d_mps`;
signal: `cn0_dbhz, cn0_std_dbhz, h_acc_m, v_acc_m, pdop, hdop, vdop, num_sv, fix_type`;
clock: `clk_bias_ns, clk_drift_nsps`; raw: `pr_m, cp_cycles, dop_hz, lock_ms`;
second constellation: `gal_lat_deg, gal_lon_deg, gal_alt_m`;
IMU: `acc_bx/by/bz_mps2, gyr_bx/by/bz_rps, roll_rad, pitch_rad, yaw_rad`; barometer: `baro_alt_m`.
Do not use `lat/lon/alt` absolute values or time as features (they let a model learn the flight, not the attack).

## Meta fields
`session_id, kind (clean|attack), attack_type, attack_start_t_gnss_s, platform, power_db, matched_attacker, lock_reset, seed`, plus attack parameters (direction, amplitudes, etc.).

## Our results for comparison
See `reports_v5/R2_result.md` in the code archive (`ten_layer_archi.zip`) for the ten-layer detector's numbers in this world. Report detection, false alarms per hour of clean flight, and delay, not accuracy.
