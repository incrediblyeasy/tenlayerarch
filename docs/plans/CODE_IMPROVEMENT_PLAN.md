# Code Improvement Plan (simulation only)

Goal: improve the detector's weakest results (consistent takeover, delay, false alarms) using pre-registered simulation experiments, and produce a report that can be shown to the professor. Hardware is out of scope for this plan.

This file is the working checklist. The detailed design for each item is in `check_0800/CODE_FIX_PLAN.md` and `check_037a/BORROWED_METHODS_PLAN.md`. Where they disagree, the newer `docs/plans/CODE_FIX_PLAN.md` wins.

## 0. Ground rules (do not skip)

1. **Config before data.** Every experiment has a JSON config in `configs/`, committed before any dataset is generated. The config contains the grid, the decision rule and the targets.
2. **Fresh seeds.** Validation and test sets use seeds that were never used. Record every hash in `DATASETS.md`.
3. **Choose on validation, report test once.** A test set is generated and scored once, with the locked config.
4. **Report every arm**, including the ones that fail their rule.
5. **No target changes after a run.** A new target needs a new config.
6. **Tests first.** Each code change has a unit test. The full suite must pass before any run.
7. **Label every result** as `simulated`, `bench` or `flight`. Nothing here is `bench` or `flight`.

## 1. Setup and baseline (day 1, morning)

```bash
cd <archive root>            # the folder containing ten_layer_detector/
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q    # must pass before anything else
```

Save the output to `reports_v7/baseline_tests.txt`.

Record the current numbers you will compare against, from the existing result files (do not re-run):

| Number | Source file |
|---|---|
| Overall detection 0.871 (0.851 to 0.890), FA 0.66/h, p90 16.2 s | `reports_v4/A5_test_result.md` |
| Calibrated-world retrain: FA 0.07/h, detection 0.719, p90 20.1 s | `reports_v5/R2_result.md` |
| Consistent takeover 0.59, weak consistent 0.49 | `reports_v4/A5_test_result.md` |
| Gate test (v3): 5 of 7 targets met | `reports_v3/DECISION_NOTE.md` |

## 2. Experiment B1: is the IMU the limit? (day 1 to 2)

**Question.** Does a tactical-grade IMU raise consistent-takeover detection? If it does not, the sensor is not the bottleneck and the method has to change.

### 2.1 Code

File `ten_layer_detector/sim/sensors.py`, function `imu_signal(...)`:
- Add `imu_grade` with values `consumer` (default, unchanged) and `tactical`.
- `tactical` bias, scale factor and noise density come from the reference paper's Table II. Write the mapping from their noise figure to our parameters in the config, with the arithmetic shown.

File `ten_layer_detector/sim/realism.py`: carry the grade through `REALISM`.
File `ten_layer_detector/sim/generate.py`: write the grade into each session's metadata.

Unit tests, `tests/test_simulator.py`:
- `consumer` output equals the current output bit-for-bit for a fixed seed (regression).
- `tactical` measured noise density over a long static run is within 10% of the configured value.

### 2.2 Config

Create `configs/b1_imu_grade.json` (commit before generating data). It must hold:
- two worlds identical except `imu_grade` (`consumer`, `tactical`);
- the same trajectory, satellite and attack seeds in both worlds;
- the same attack mix, power levels and matched-power share as `sim_b6_*`;
- the decision rule below.

Generate **new validation** sets only (no test sets yet). Record hashes.

### 2.3 Decision rule (write it into the config before the run)

- The tactical world counts as a finding only if consistent-takeover detection rises by at least **0.10** for at least one method **and** the rise is larger than the 95% interval width.
- If it passes: lock the config, generate a fresh test set, run once, report.
- If it fails: record "the IMU grade is not the main limit" and go to section 3.

### 2.4 Output

`reports_v7/B1_imu_grade.md` with every arm, intervals, the rule outcome and the commit hash of the config.

## 3. Experiment B3: bound the position error (day 2)

**Question.** If a careful takeover is hard to detect, how far can it move the vehicle, and can the code cap that?

This is measured as position error, not detection. It is the defensible claim we can make even if detection stays weak.

### 3.1 Code

New file `ten_layer_detector/mitigation.py`:
- Inputs: GNSS position, inertial position estimate (from the existing dead-reckoning code), the detector's per-second flags.
- Rule: if |GNSS − inertial| > `L` metres for `T` consecutive seconds, output the inertial estimate and raise `hold`. Return to GNSS after the difference stays below `L` for `R` seconds.
- `L`, `T`, `R` are chosen **only from clean calibration sessions**, as a function of IMU grade.

Unit tests, `tests/test_mitigation.py`:
- On a synthetic step attack, the output stays within `L` plus drift.
- On clean synthetic data, `hold` never fires for `T` seconds or more.
- Output is deterministic for a fixed input.

### 3.2 Config

`configs/b3_mitigation.json`: grids for `L`, `T`, `R`, the calibration rule and the targets.

### 3.3 Rule

- Accept the cap if it cuts the 95th-percentile **maximum** position error for consistent takeover by at least **50%** on validation, and produces **no more than 1 hold per hour** on clean data for each aircraft type.
- Report the limit and sensor grade used. Do not report a single chosen number.

### 3.4 Output

`reports_v7/B3_bounded_error.md`: max position error with and without the cap, per attack type and per IMU grade, time spent on the inertial estimate, and hold counts on clean sessions.

## 4. Delay (day 2 to 3)

The p90 delay (16 to 20 s) is the weakest number and it is easy to show a professor.

Step 4a (measurement, no model change): split delay by attack type, using the existing test outputs. Report the table in `reports_v7/delay_by_type.md`. Do not change anything until this is done.

Step 4b (only if 4a shows one type drives p90): test a shorter persistence or a faster alarm path, in its own config with its own rule. Persistence is in `v4_study.py` and the alarm threshold in `metrics.py`.

## 5. Independent checks (B2): not for today

Needs simulator changes first:
- Add an ephemeris error model per satellite in `sim/gnss_model.py`. Without it, an ephemeris check is trivially perfect.
- Add an ionosphere delay term (opposite sign on code and carrier).

Then the two features in `features.py` (ephemeris residual, code-carrier residual), each with a unit test and its own config. Put this in the next cycle, not in this one.

## 6. Paper and report fixes (run alongside, not after)

Track A of `check_0800/PAPER_AND_CODE_FIX_PLAN.md`:
- Name the test set for each headline number.
- State the calibration cost (FA 0.07/h, detection 0.72, delay about 20 s).
- Qualify "grounded in real receiver behaviour" to "calibrated against 12 real clean flights from one site".
- Add the limitations paragraph: simulation only, one site, consumer IMU, consistent takeover at weak power, delay above target.

Every number in the paper must match a file in `reports*/` or `results/`.

## 7. Order and time estimate

| Day | Work | Output |
|---|---|---|
| 1 morning | Section 1: tests, baseline numbers | `baseline_tests.txt` |
| 1 afternoon | Section 2: B1 code, config, validation run | `B1_imu_grade.md` |
| 2 morning | Section 3.1 to 3.2: B3 code, tests, config | tests passing |
| 2 afternoon | Section 3.3 to 3.4: run B3 on validation | `B3_bounded_error.md` |
| 3 | Section 4a: delay by type. Section 6: paper fixes | `delay_by_type.md`, corrected paper |
| later | Section 5 (B2) and section 4b | next cycle |

If time runs short, cut in this order: section 4b, then section 3, then section 6 is not cut. Section 2 is the minimum.

## 8. Definition of done

- Full test suite passes.
- Each experiment has a committed config, a report with all arms, and a rule outcome.
- Every number in the report or paper names its test set and its result file.
- Nothing is labelled as a fix unless it passed its rule.
- Results are labelled `simulated`.

## 9. Files this plan touches

| File | Change |
|---|---|
| `ten_layer_detector/sim/sensors.py` | IMU grade option (B1) |
| `ten_layer_detector/sim/realism.py` | Grade through `REALISM` |
| `ten_layer_detector/sim/generate.py` | Grade in session metadata |
| `ten_layer_detector/mitigation.py` (new) | Bounded-error cap (B3) |
| `ten_layer_detector/v6_run.py` | Accepts grade and config arguments |
| `configs/b1_imu_grade.json`, `configs/b3_mitigation.json` (new) | Pre-registered configs |
| `tests/test_simulator.py`, `tests/test_mitigation.py` (new) | Unit tests |
| `reports_v7/*.md` (new) | Results with rule outcomes |
| `DATASETS.md` | Hashes of every new dataset |
