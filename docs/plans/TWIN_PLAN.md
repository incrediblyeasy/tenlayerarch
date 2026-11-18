# Command-driven digital twin: plan and pre-registration (simulation only)

Source: `Research Proposal Smart GPS Spoofing Detection for Drones.md` (November 2026). This file turns its Week 1 into a test with stated rules. Everything here is simulated. Config: `configs/twin_week1_plan.json`, committed before any session is generated or scored.

## What the proposal needs and the repository does not have

The simulator has no ground-station command. The twin needs one, so the first step is a command model. This is an assumption, and the result depends on it. It is stated here so that nobody reads the result as a property of real drones.

Command model (opt-in `realism["commands"]`, own random stream `(seed, 23)`, so the base world does not change):
- commanded velocity (north, east) = true velocity + lag * true acceleration - w(t), with lag 1.0 s, and w(t) a Gauss-Markov disturbance (the part of the motion the command does not explain: wind, tracking error) with standard deviation `wind_sigma_mps` and time constant 20 s;
- three columns, `cmd_vn_mps`, `cmd_ve_mps`, `cmd_vd_mps`, written only when the option is on. Default sessions are unchanged.

`wind_sigma_mps` is the number that decides the outcome, so it is swept: 0 (the twin knows the command exactly; an upper bound, not a realistic case), 0.3 and 1.0 m/s. No value is chosen after the results.

Simulation simplification to carry into the paper: the simulated true flight does not react to the spoofed position. A real autopilot flying on spoofed GPS would move the aircraft away from its command, and that is something the IMU and the twin could see even more clearly; this is not modelled.

## Twin (Week 1)

Horizontal only (north, east). Causal Kalman filter per axis, state [position, velocity, accelerometer bias] (same structure as `ten_layer_detector/ekf.py`): prediction from the IMU acceleration rotated with the reported attitude; measurement is the commanded velocity with variance (assumed wind sigma)^2 + 0.1^2. No GPS enters the filter except for (a) initialisation from the first 5 s of GPS position and (b) an optional slow anchor `position += dt / T_ref * (gps - position)`. `T_ref` in {30 s, 100 s, none}. The vertical channel (barometer) is not part of Week 1.

Residual r(t) = distance between the GPS horizontal position and the twin position.

## Week 1 test

Data: fresh seeds from 97100 up, drawn before any run, not shared with any earlier set or any sealed set. Four platform classes, consumer IMU grade, v5 quiet block. Per platform and per wind sigma: 40 clean, 20 consistent takeover, 20 ramp sessions. Tactical IMU grade is run as a secondary arm with the same sessions' seeds.

Window: for an attacked session, [onset, onset + 20 s]. For a clean session, a pseudo-onset drawn from the same uniform(15, 35) s distribution with a fixed seed, same window length.

Measures, per platform, wind sigma, `T_ref`, IMU grade and attack type: clean maximum residual in the window (median, 95th, 99th percentile); attacked residual at +10 s and +20 s (median); AUC of the window-maximum residual, attacked against clean; AUC by consistent-takeover acceleration (below and above 0.15 m/s^2).

Rule for "the residual grows on consistent takeover" (the Week 1 claim): AUC >= 0.90 for consistent takeover in at least 3 of 4 platforms, at wind sigma 0.3, consumer grade, for at least one `T_ref`. The result at wind sigma 1.0 and at tactical grade is reported either way. All arms are reported, including those that fail. If the rule is not met, Weeks 2-5 are not started and the result is reported as is; nothing is retuned and re-run on the same data.

## After Week 1 (not started; needs its own pre-registration)

Week 2 CUSUM gate and checks 1-2; Week 3 residual features and retraining (a new feature set means a new validation, and the sealed sets stay sealed; the proposal's "28 features" is 20 + 8 and the 8 are defined at that time); Week 4 fusion layer. The proposal's corridor bound ("provable") and "95% of readings skip the classifier" are claims to test, not to assume: the first needs a bound on the twin drift under a stated disturbance model, the second depends on the clean false-alarm rate of the CUSUM gate.
