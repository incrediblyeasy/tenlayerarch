# Command-driven kinematic consistency estimator: plan and pre-registration (simulation only)

Source: `Research Proposal Smart GPS Spoofing Detection for Drones.md` (November 2026). This file turns its Week 1 into a test with stated rules. Everything here is simulated. Config: `configs/kinematic_week1_plan.json`, committed before any session is generated or scored.

## What the proposal needs and the repository does not have

The simulator has no ground-station command. The kinematic estimator needs one, so the first step is a command model. This is an assumption, and the result depends on it. It is stated here so that nobody reads the result as a property of real drones.

Command model (opt-in `realism["commands"]`, own random stream `(seed, 23)`, so the base world does not change):
- commanded velocity (north, east) = true velocity + lag * true acceleration - w(t), with lag 1.0 s, and w(t) a Gauss-Markov disturbance (the part of the motion the command does not explain: wind, tracking error) with standard deviation `wind_sigma_mps` and time constant 20 s;
- three columns, `cmd_vn_mps`, `cmd_ve_mps`, `cmd_vd_mps`, written only when the option is on. Default sessions are unchanged.

`wind_sigma_mps` is the number that decides the outcome, so it is swept: 0 (the kinematic estimator knows the command exactly; an upper bound, not a realistic case), 0.3 and 1.0 m/s. No value is chosen after the results.

Simulation simplification to carry into the paper: the simulated true flight does not react to the spoofed position. A real autopilot flying on spoofed GPS would move the aircraft away from its command, and that is something the IMU and the kinematic estimator could see even more clearly; this is not modelled.

## Kinematic estimator (Week 1)

Horizontal only (north, east). Causal Kalman filter per axis, state [position, velocity, accelerometer bias] (same structure as `ten_layer_detector/ekf.py`): prediction from the IMU acceleration rotated with the reported attitude; measurement is the commanded velocity with variance (assumed wind sigma)^2 + 0.1^2. No GPS enters the filter except for (a) initialisation from the first 5 s of GPS position and (b) an optional slow anchor `position += dt / T_ref * (gps - position)`. `T_ref` in {30 s, 100 s, none}. The vertical channel (barometer) is not part of Week 1.

Residual r(t) = distance between the GPS horizontal position and the kinematic estimator position.

## Week 1 test

Data: fresh seeds from 97100 up, drawn before any run, not shared with any earlier set or any sealed set. Four platform classes, consumer IMU grade, v5 quiet block. Per platform and per wind sigma: 40 clean, 20 consistent takeover, 20 ramp sessions. Tactical IMU grade is run as a secondary arm with the same sessions' seeds.

Window: for an attacked session, [onset, onset + 20 s]. For a clean session, a pseudo-onset drawn from the same uniform(15, 35) s distribution with a fixed seed, same window length.

Measures, per platform, wind sigma, `T_ref`, IMU grade and attack type: clean maximum residual in the window (median, 95th, 99th percentile); attacked residual at +10 s and +20 s (median); AUC of the window-maximum residual, attacked against clean; AUC by consistent-takeover acceleration (below and above 0.15 m/s^2).

Rule for "the residual grows on consistent takeover" (the Week 1 claim): AUC >= 0.90 for consistent takeover in at least 3 of 4 platforms, at wind sigma 0.3, consumer grade, for at least one `T_ref`. The result at wind sigma 1.0 and at tactical grade is reported either way. All arms are reported, including those that fail. If the rule is not met, Weeks 2-5 are not started and the result is reported as is; nothing is retuned and re-run on the same data.

## After Week 1 (not started; needs its own pre-registration)

Week 2 CUSUM gate and checks 1-2; Week 3 residual features and retraining (a new feature set means a new validation, and the sealed sets stay sealed; the proposal's "28 features" is 20 + 8 and the 8 are defined at that time); Week 4 fusion layer. The proposal's corridor bound ("provable") and "95% of readings skip the classifier" are claims to test, not to assume: the first needs a bound on the kinematic estimator drift under a stated disturbance model, the second depends on the clean false-alarm rate of the CUSUM gate.

## Week 2: CUSUM gate on the kinematic estimator residual (pre-registration, config `configs/kinematic_week2_plan.json`)

Kinematic estimator, command model and statistic are the ones of Week 1 amendment 2 (consumer grade, wind sigma 0.3, `T_ref` 30 s, residual reduced by its mean over [5, 15) s and averaged over 3 s). Fresh seeds: 99100 block (calibration clean), 99500 block (evaluation clean and attacked). Four platforms.

Gate: `S = max(0, S + (r - k) * dt)` from t = 15 s; an alarm when `S >= h`, after which `S` restarts at 0. `k` is the 95th percentile of the statistic on the calibration clean sessions (t >= 15 s). `h` is the smallest grid value such that every grid value at or above it gives at most 0.5 clean false alarms per hour on the calibration set (the project's calibration margin; non-monotone searches are checked this way, as in the Part A fix). One global `k` and `h`, not per platform. Classifier hold: after a gate alarm the expensive classifier would run for 10 s.

Data: calibration 600 clean sessions per platform; evaluation 600 clean and 40 consistent takeover, 40 ramp per platform.

Checks (each pass/fail, all reported):
1. Corridor. A corridor bound is derived, not fitted: a ramp of rate rho m/s that has passed `k + e99` (e99 = 99th percentile of the statistic on calibration clean) accumulates S at a rate that grows linearly, so it is detected before the offset exceeds `B(rho) = k + e99 + sqrt(2 * rho * h)`. The offset is the truth: attacked position minus the position of the same-seed clean session. Undetected offset = offset magnitude at the first gate alarm at or after onset, or at the session end if there is none. Pass: no ramp session exceeds `B(rho)` with its own rate.
2. Clean false alarms on the evaluation clean set (30 h: 600 sessions x 4 platforms x 45 s after the gate starts; the 166.7 h in the first draft of this line was an arithmetic error, corrected after the run, no rule depended on it): pass if the point estimate is below 1.0 per hour. Poisson upper 95% bound and per-platform values are reported, not part of the rule.
4. Gate load: fraction of clean rows (from 15 s) inside a 10 s hold after a gate alarm. Pass: below 5%. (This follows mostly from check 2; stated so.)
Not a rule: gate-only detection and delay for consistent takeover and ramp, by acceleration bin. The consistent-takeover claim (check 3) belongs to Week 3, with the classifier.

If a check fails it is reported; k, h and the bound are not changed and re-run on the same data.

## Week 3: kinematic estimator residual features and retraining (pre-registration, config `configs/kinematic_week3_plan.json`)

Written before any session of the 111000-115000 seed blocks exists. The Week 2 result stands: the gate cannot replace the classifier, so the CUSUM score enters as one feature and the classifier runs on every row. Steps follow RESEARCH_PROPOSAL.md sections 5-6 with these changes, all stated in the config: (a) the proposal's GPS-feature table (lat, alt_ellipsoid, eph, epv, vx, vy) does not match the real 20 features, so the Spearman cleanup runs on the real ones; (b) `baro_vs_gps_alt` and `imu_vs_gps_accel` are close to the existing `baro_resid_m` and `imu_att_resid_mps2`, so they are expected near-duplicates and reported as such; `allan_dev_nsps` is already a feature, so only `clock_bias_rate_mps` is new on the clock side; (c) leave-one-session-out is replaced by the project's split plus sealed test.

Sets A (Spearman-cleaned S_v3), B (A + 8 kinematic estimator features), C (B + 2 clock) are compared on validation with the existing feature-acceptance rule (consistent takeover +0.03 on both validation sets, weak detection not lower, hold-out FA <= 1.0/h). The sealed test sets are generated only after the accepted set is written down, and A, B and C are each scored once. Targets from the proposal (0.90 overall, 0.80 consistent takeover, 0.65 slow, < 0.5 FA/h) are reported against, not used to choose.

## Week 3 follow-ups (pre-registration, config `configs/kinematic_week3_followup_plan.json`)

Written before any session of the 116000, 118000 and 121000-124000 seed blocks exists. Three parts, all simulated, none touching the sealed `sim_t3_test` sets.

1. **Attribution (exploratory).** Add-one and drop-one arms for the 8 kinematic estimator features, plus three groups, on the Week 3 validation data. Group G3 holds the two features that do not use the kinematic estimator (`baro_vs_gps_alt`, `imu_vs_gps_accel`); if it explains the gain the paper's "kinematic estimator" claim has to change.
2. **False alarms.** The 0.91/h on the sealed test is above the 0.5 target and the calibration set was about 11 h. Arms F0-F3 (larger calibration; per-airframe thresholds; persistence 10) are decided on a fresh test set by a stated rule (false alarms <= 0.6/h, detection and consistent takeover not lower by more than 0.02 and 0.03).
3. **Robustness.** Sets A and B are scored unchanged on worlds whose true command lag (0.5 s, 1.5 s) or wind (0.6, 1.0 m/s) differs from what the kinematic estimator assumes, with a recalibrated-threshold arm as a deployer might do. A descriptive rule, stated before the run, says when the Week 3 gain is called robust.
