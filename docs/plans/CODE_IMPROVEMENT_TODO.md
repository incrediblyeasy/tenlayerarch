# Code improvement plan: ten-layer GNSS spoofing detector

Status date: 2026-11-02. Based on the archive `cc94311b-ten_layer_archi_small.zip`.

## Rules for every change

1. **Validation only.** Choose every change on `sim_v4_val`, `sim_v4_weakval` and `sim_v4_fahold`, or on new validation sets with new seeds.
2. **Do not touch sealed test sets.** Never run on `sim_v4_test`, `sim_v4_weaktest`, or `sim_test4` / `sim_test5`. They have been used.
3. **Pre-register first.** Write and commit a config (`configs/<name>_plan.json`) with the change, the decision rule and the metrics before running anything.
4. **Report every arm,** including the ones that fail.
5. **Test once.** If a change passes validation, generate a fresh test set with new seeds, lock the config, and run once.

## Part A: correctness fixes (do first)

These change how results are counted. They may lower the reported numbers. That is the honest result.

### A1. Count only alarms that start at or after onset

- **File:** `ten_layer_detector/metrics.py`, `session_outcome` (lines 43 to 55)
- **Problem:** an alarm already active at onset counts as a detection with a delay near zero.
- **Fix:**
  ```python
  rise = np.r_[alarm[0], alarm[1:] & ~alarm[:-1]]
  post_rise = rise & (t >= onset_s)
  first = t[np.argmax(post_rise)] if post_rise.any() else None
  ```
- **Effect:** detection and delay change for all methods, including ours.
- **Tests:** add a case where an alarm is already on at onset. It must not count as a detection.
- **Paper:** state the correction in the evaluation section and update every affected number.

### A2. Replace the binary search for the threshold

- **File:** `ten_layer_detector/metrics.py`, `fa_target_threshold` (lines 23 to 31)
- **Problem:** the search assumes false alarms fall as the threshold rises. The code comment says this holds "almost always".
- **Fix:** linear scan over the candidate thresholds, or a test that checks monotonicity on the calibration sessions.

### A3. Fix the Xie injection seed

- **File:** `ten_layer_detector/v7_xie_run.py`, line 91
- **Problem:** `hash()` changes between Python processes, so the injected attack direction changes between runs.
- **Fix:**
  ```python
  import zlib
  sid = zlib.crc32(str(session["session_id"].iloc[0]).encode()) % (2**31)
  rng = np.random.default_rng([seed, sid])
  ```
- **Then:** rerun `v7_xie_run` and update its report.

### A4. Remove the Gormus "seed" arms

- **File:** `ten_layer_detector/v7_run.py`, lines 149 to 150
- **Problem:** the XGBoost settings have no randomness, so GF_seed1 and GF_seed2 are copies of GF.
- **Fix:** delete the two arms and state that the model is deterministic. Do not add subsampling just to create variation.

### A5. Explain Xie Layer 1 results for 9 m and 27 m

- **Files:** `baselines/xie_layer1.py`, `v7_xie_run.py`, and `hold()` in `baselines/xie_layer2.py`
- **Problem:** both give detection 0.143 with the same interval.
- **Fix:** print alarm times for ten paper-test sessions at each size. If alarms do not follow the injected offset, find the source before reporting the numbers.

## Part B: improvements to detection

Each item below is a hypothesis. Test it on validation first.

### B1. Faster alarm for large jumps (target: p90 delay 5 s; now about 16 s)

- **Why:** the notes say shorter persistence and longer windows did not shorten delay for weak attacks.
- **Change:** add a step-size feature with a short window (about 1 s), so that large jumps alarm in about a second. Ramps stay slow, so report them separately.
- **Also test:** the CUSUM variant. It raised detection to 0.897 earlier but gave p90 delay about 19 s, so it is not a fix on its own.
- **Files:** `ten_layer_detector/features.py`, `ten_layer_detector/v4_study.py`

### B2. Weak consistent takeover (target 0.85; now 0.49)

- **Why:** GNSS-only features detect only 0.08 of these attacks, so the IMU matters most.
- **Change 1:** test the drift-corrected IMU residual (`baselines/drift_corrected.py`) on weak-power validation. Earlier tests found no gain with the consumer IMU.
- **Change 2:** test with the tactical-grade IMU setting (`configs/b1_imu_grade.json`). An earlier run raised consistent takeover from 0.48 to 0.83 with that setting.
- **Conflict to resolve:** the earlier result and the current one disagree. Run one clear validation test that records the IMU grade, then decide.
- **Check:** whether `imu_resid_long_mps2` uses the right window for weak attacks.

### B3. Steadier false-alarm rate across aircraft types

- **Why:** hover stayed at about 0.94 per hour after larger calibration and per-type thresholds.
- **Change 1:** per-type normalisation of the features, so one threshold works across airframes. Test on fresh clean validation data.
- **Change 2:** keep the 5-second reset hold. It lowers false alarms only a little (0.07 to 0.05 per hour) and costs a little detection. Keep it as a documented trade-off.

### B4. Choose between the signal-strength and no-strength models explicitly

- **Why:** against matched-power attackers, detection is 0.898 with signal-strength features and 0.969 without them.
- **Change:** write a pre-registered rule that states which trade-off is preferred. Then test both on validation.

### B5. Retrain for bench-available columns

- **Why:** a real receiver may not provide the Galileo-based feature (`const_diff_m`).
- **Change:** retrain on simulated data without that feature, and report the drop in results. Otherwise hardware results will be worse than the simulator results without an explanation.

## Part C: tests to add

- `session_outcome`: an alarm already on at onset is not a detection (A1).
- `fa_target_threshold`: monotonicity check, or linear scan equals binary search on a small example (A2).
- Xie injection: same heading in two separate Python processes (A3).
- Gormus: same output for the same input (A4).
- Feature list matches the plan for each model (B1, B5).

## Part D: documents to update after changes

- `paper/main.tex`: every number that changes after A1 or any Part B change. Add a short note on the scoring correction.
- `PAPER_NUMBERS.md`: same numbers.
- `reports_v7/*.md`: regenerate the comparison reports after A3 and A4.
- Do not change the sealed test-set results in the paper. Report them as they were, and state the correction.

## Order of work

1. A1, A2, A3, A4, A5 with tests.
2. Re-score validation sets and regenerate reports.
3. B1 and B2 on validation, each with a pre-registered plan.
4. B3 and B4 on validation.
5. B5 when bench columns are known.
6. Only after validation passes: generate a fresh test set with new seeds, lock the config, run once.
