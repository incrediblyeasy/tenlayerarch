# Code Fix Plan

Purpose: fix the detector code so that it addresses the open problems, and test each change with a pre-registered rule. This plan covers code only. Paper work is out of scope.

Current state (from `STATUS.md` and `reports_v6/final.md`):
- Consistent-takeover detection is stuck at 0.44 to 0.59 depending on the test set.
- Weak-power consistent takeover is 0.49 to 0.65.
- Alarm delay (p90) is 16 to 20 s against a 5 s target.
- The borrowed features (Xie statistics, drift-corrected residual, strapdown check) did not raise consistent-takeover detection.
- The simulated IMU is consumer grade. Whether this is the limit has not been tested.

## 0. Ground rules

1. **Config first.** Every experiment has a config in `configs/` written and committed before its data is generated. The config holds the grid, the rule and the targets.
2. **Fresh seeds.** Validation and test sets use seeds not used before. Hashes go in `DATASETS.md`.
3. **Validation picks, test reports once.** Choices are made on validation. A fresh test set is generated and scored once, with the locked config.
4. **Report failures.** Every arm is reported with its numbers, including ones that fail their rule.
5. **No threshold chasing.** Targets are not changed after a run. A new target needs a new config.
6. **Tests before results.** Each code change has a unit test. The existing `tests/` suite must pass before any run.
7. **Label sources.** Results are labelled simulated, bench or flight.

## 1. Step 1: Tactical IMU grade (B1)

Question: is IMU noise the limit on consistent-takeover detection?

### 1.1 Simulator change

File: `ten_layer_detector/sim/sensors.py`, function `imu_signal(rng, true_acc, yaw, yaw_rate)`.

- Add an `imu_grade` parameter with two values: `consumer` (current behaviour, unchanged) and `tactical`.
- Tactical values: bias, scale factor and white-noise density set from the reference paper's Table II. The paper gives only noise levels, so the mapping from its noise level to our bias and noise parameters must be written down in the config, with the arithmetic shown.
- Default stays `consumer`, so every existing result still reproduces.
- The grade is passed through `REALISM` (`sim/realism.py`) and recorded in each session's metadata.

File: `ten_layer_detector/sim/generate.py` passes the grade through.

Test: `tests/test_simulator.py` gets a case that checks: with `consumer`, output equals the current output for a fixed seed (bit-for-bit); with `tactical`, the measured noise density of a long static run matches the configured value within 10%.

### 1.2 Experiment

Config: `configs/b1_imu_grade.json`, committed before data generation. Contains:
- two worlds, identical except for `imu_grade` (`consumer` and `tactical`);
- the same seeds for trajectories, satellites and attacks in both worlds, so the only difference is the IMU;
- the same attack mix, power levels and matched-power share as `sim_b6_*`.

Runner: `ten_layer_detector/v6_run.py`, with the grade as an argument.

Measures, per grade, on validation: consistent-takeover detection, overall detection, false alarms per hour (upper 95%), and p90 delay, for B0 (current recipe) and the borrowed variants B1 to B3.

### 1.3 Rule

- The tactical world counts as a finding only if consistent-takeover detection rises by at least 0.10 for at least one method, and the rise is larger than the 95% interval width.
- If it does, run the tactical world on a fresh test set, locked config, once.
- If not, the IMU is not the main limit. Record that and move to Step 2.

## 2. Step 2: Bounded position error (B3)

Question: how far can a hidden takeover move the vehicle, and can the code cap it?

Measured as position error, not detection.

### 2.1 Code

New file: `ten_layer_detector/mitigation.py`.

- Input: GNSS position, inertial position estimate (from the existing dead-reckoning code), per-second flags from the detector.
- Rule: if |GNSS position − inertial estimate| exceeds a limit `L` (metres) for `T` consecutive seconds, the output switches to the inertial estimate and raises a `hold` flag. The output returns to GNSS when the difference stays below `L` for `R` seconds.
- Parameters `L`, `T`, `R` are set from clean calibration sessions only, as a function of the IMU grade.

Test: `tests/test_mitigation.py` checks: on a synthetic step attack the output stays within `L` plus drift; on clean synthetic data the hold flag never fires for at least `T` seconds; the switching is deterministic for a fixed input.

### 2.2 Experiment

Config: `configs/b3_mitigation.json`, committed first. Defines `L`, `T`, `R` grids, the calibration rule, and the targets.

Measures, per attack type and per IMU grade:
- maximum position error with and without the cap (metres, median and 95th percentile across sessions);
- time the vehicle spends on the inertial estimate;
- hold flags raised on clean sessions (count and per hour).

### 2.3 Rule

- The cap is accepted if it reduces the 95th-percentile maximum position error for consistent takeover by at least 50% on validation, with no more than 1 hold per hour on clean data per aircraft type.
- The limit reported is the one set by the grid and calibration rule, with its sensor grade, not a single number chosen after the fact.

## 3. Step 3: Independent checks (B2)

Question: can a check the attacker does not control see a takeover that matches the GNSS data?

### 3.1 Simulator changes (before any feature)

- **Ionosphere term.** `ten_layer_detector/sim/gnss_model.py`: add a per-satellite ionosphere delay on the code measurement, opposite in sign on the carrier phase. Config committed as `configs/sim_v8_iono.json`. Test: code minus carrier shows the expected sign and magnitude for a known elevation.
- **Ephemeris error.** Add a broadcast-orbit error per satellite, sized from the nominal broadcast error. Without it, an ephemeris check is trivially perfect and proves nothing.

### 3.2 Features

File: `ten_layer_detector/features.py`.

- **Ephemeris residual:** difference between each pseudorange and the range predicted from the broadcast orbit and the claimed position, summarised over the window.
- **Code-carrier residual:** code minus carrier, after removing the ionosphere model used by the receiver, summarised over the window.

Tests: `tests/test_new_features.py` checks each feature on synthetic inputs with known values, and checks that clean synthetic sessions give residuals within the noise bound.

### 3.3 Experiment

Config: `configs/b2_checks.json`, committed first. Compares the current recipe with each feature added, on validation, with the same matched false-alarm rule as the borrowed-method comparison.

### 3.4 Rule

A feature enters the model only if it raises consistent-takeover detection by at least 0.05 at matched false alarms, on validation, and keeps every aircraft type at or below 1 false alarm per hour (upper bound).

## 4. Step 4: Delay

The p90 delay (16 to 20 s) is the weakest number and the one most visible in a fair comparison. Code change to examine first: how the persistence rule and the window interact with a slowly growing offset.

- Measure delay per attack type to find which attack types drive p90 delay. The current reports do not split delay by type.
- Only after that, test a shorter persistence or a faster alarm path, with its own config and rule.

This step is written as a plan only, pending the per-type delay measurement.

## 5. Order of work

1. Confirm the test suite passes on the current archive: `python -m pytest tests -q` in a fresh virtual environment.
2. Step 1.1 (IMU grade) and its unit test. Commit.
3. Step 1.2 config. Commit. Generate validation data. Run. Report.
4. Apply Step 1.3 rule. If the tactical world passes, lock and run a fresh test.
5. Step 2 (mitigation): code, test, config, run on validation, rule, then one fresh test.
6. Step 3 (ionosphere and ephemeris in the simulator, then the two features), each with its config and rule.
7. Step 4 (per-type delay measurement first).

## 6. Files this plan touches

| File | Change |
|---|---|
| `ten_layer_detector/sim/sensors.py` | IMU grade option (Step 1) |
| `ten_layer_detector/sim/realism.py` | Pass grade through `REALISM` |
| `ten_layer_detector/sim/generate.py` | Record grade in session metadata |
| `ten_layer_detector/sim/gnss_model.py` | Ionosphere term and ephemeris error (Step 3) |
| `ten_layer_detector/mitigation.py` (new) | Bounded-error cap (Step 2) |
| `ten_layer_detector/features.py` | Ephemeris and code-carrier residuals (Step 3) |
| `ten_layer_detector/v6_run.py` | Accept grade and config arguments |
| `configs/b1_imu_grade.json`, `b3_mitigation.json`, `b2_checks.json`, `sim_v8_iono.json` (new) | Pre-registered configs |
| `tests/test_simulator.py`, `tests/test_mitigation.py` (new), `tests/test_new_features.py` | Unit tests for each change |
| `DATASETS.md` | Hashes of every new dataset |

## 7. Definition of done

- Every change has a passing unit test, and the full test suite passes.
- Every experiment has a committed config and a report under `reports_v7/` that gives all arms, with the rule outcome.
- Any result that is used for a claim has its test set named and locked before its generation.
- The code, configs and reports are enough to reproduce each number from seeds alone.
