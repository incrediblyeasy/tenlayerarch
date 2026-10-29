# Borrowed methods: validation, matched false-alarm comparison, and what follows (simulated)

Plans: `configs/borrowed_v6_plan.json` (c3482e6) and `configs/borrowed_v6_amend1.json` (de255ef), both committed before any run. Code: `baselines/`, `v6_run.py`, `v6_match.py`. World: the calibrated v5 world. Data: `sim_b6_val` (`f307eb5c050ac604`), `sim_b6_weakval` (`f1074853b82cdf14`), `sim_b6_fahold` (`ab6278f33b0cdd32`), matching set `sim_b6_match` and verification set `sim_b6_verify` (hashes in DATASETS.md). Raw results `results/v6_val.json`, `results/v6_match.json`.

**Test sets were not generated.** The pre-registered rule says only variants that pass on validation go to a fresh test set; none passed, so `sim_b6_test` and its companions do not exist.

## 1. Improvement rule at the standard calibration (validation)

A variant counts only if consistent-takeover detection rises by at least 0.05 over B0, overall detection does not fall by more than 0.02, every aircraft type has a false-alarm upper bound of at most 1 per hour, and p90 delay rises by at most 1 s.

| Variant | Detection | Consistent takeover | p90 delay (s) | Rule |
|---|---|---|---|---|
| B0 | 0.857 | 0.44 | 16.0 | reference |
| B1 | 0.873 | 0.44 | 15.7 | fails: ct_gain_ge_0.05, every_type_upper95_le_1 |
| B2 | 0.913 | 0.44 | 14.6 | fails: ct_gain_ge_0.05, every_type_upper95_le_1 |
| B3 | 0.897 | 0.44 | 15.8 | fails: ct_gain_ge_0.05, every_type_upper95_le_1 |

None passes. Consistent takeover is exactly 0.44 for B0, B1, B2 and B3. Overall detection rises by 0.016 (B1), 0.056 (B2) and 0.040 (B3) at an uncontrolled false-alarm level, which is why the matched comparison below was added.

At each method's own standard calibration the paper's threshold rule (X3a, minimising window-level false alarms plus misses, Eq. 20) gives about 140 false alarms per hour, and X3b (its cascade at the common budget) could not reach 0.5 per hour anywhere on the pre-registered quantile grid (40 events per hour at the top quantile): the position-slope statistic equals the vehicle speed and is not normalised across airframes.

## 2. Matched false-alarm comparison (amendment 1)

Each threshold is the lowest whose clean false-alarm count on `sim_b6_match` (83.3 h) is at most 65 events (95% Poisson upper bound of at most 1 per hour); false alarms are re-measured on `sim_b6_verify` (41.7 h). Detection and delay are on the attacked validation sessions. 95% intervals are Wilson intervals over sessions.

| Method | Inputs | Detection (95% CI) | Consistent takeover | Median / p90 delay (s) | Weak detection | FA/h matching set | FA/h verification (upper 95%) |
|---|---|---|---|---|---|---|---|
| R0 old primary | GNSS+IMU+baro | 0.889 (0.822-0.933) | 0.50 | 0.9 / 17.0 | 0.886 | 0.78 | 0.98 (1.33) |
| B0 ten-layer recipe | GNSS+IMU+baro | 0.865 (0.795-0.914) | 0.44 | 1.1 / 15.8 | 0.879 | 0.78 | 0.34 (0.56) |
| B1 + Xie layer-1 statistics | GNSS+IMU+baro | 0.889 (0.822-0.933) | 0.44 | 1.1 / 15.0 | 0.886 | 0.78 | 0.72 (1.03) |
| B2 + drift-corrected residual | GNSS+IMU+baro | 0.913 (0.850-0.951) | 0.44 | 1.5 / 14.4 | 0.924 | 0.78 | 0.62 (0.91) |
| B3 + strapdown check | GNSS+IMU+baro | 0.905 (0.841-0.945) | 0.44 | 1.3 / 15.8 | 0.886 | 0.78 | 0.65 (0.94) |
| G1 XGBoost, 20 features | GNSS+IMU+baro | 0.897 (0.831-0.939) | 0.44 | 2.1 / 15.9 | 0.881 | 0.78 | 0.82 (1.14) |
| N1 LightGBM, receiver features | receiver only | 0.833 (0.759-0.888) | 0.33 | 3.6 / 15.1 | 0.802 | 0.78 | 1.42 (1.83) |
| G1g XGBoost, receiver features | receiver only | 0.825 (0.750-0.882) | 0.33 | 4.4 / 14.2 | 0.800 | 0.78 | 1.06 (1.42) |
| X1 direct comparison (generic) | GNSS+IMU+baro | 0.429 (0.346-0.516) | 0.00 | 0.8 / 12.9 | 0.438 | 0.78 | 1.01 (1.36) |
| X2 Kalman innovation (generic) | GNSS+IMU+baro | 0.849 (0.776-0.901) | 0.00 | 1.3 / 12.2 | 0.852 | 0.78 | 0.79 (1.11) |
| X3 Xie two-layer cascade | GNSS+IMU+baro | 0.087 (0.049-0.150) | 0.00 | 3.1 / 27.6 | 0.050 | 0.71 | 0.86 (1.20) |

## 3. Reading the matched table

1. **Among methods that use all inputs and learn from our features** (R0, B0-B3, G1) detection lies between 0.865 and 0.913 and the 95% intervals overlap almost completely (B0 0.795-0.914, B2 0.850-0.951), so no ranking among them is established. B2 is nominally best (also on weak spoofers, 0.924 against 0.879, and p90 delay 14.4 against 15.8 s) but the differences are inside sampling noise and its consistent-takeover detection does not move (0.44).
2. **Inertial and barometric inputs help.** The two receiver-only methods detect 0.83 and 0.83 (N1, G1g) against 0.865-0.913, their weak-spoofer detection is 0.80 against 0.88-0.92, consistent takeover is 0.33 against 0.44, and their median delay is 3.6-4.4 s against 1.1-2.1 s. This agrees with the earlier GNSS-only exploratory result.
3. **Single-statistic baselines.** The generic Kalman-innovation detector (X2) detects 0.849 but never consistent takeover (0.00), and the generic direct comparison (X1) detects 0.429. Both are generic versions of method families that the Xie paper cites but does not define; they are not that paper's own baselines.
4. **The Xie cascade on our sessions** detects 0.087 at the matched level (0.056 at 0.5 per hour, 0.206 at 5 per hour). Two reasons, both about conditions and not about the idea: its statistics (position slope equals the speed) are not normalised across our four airframe classes, so the false-alarm budget forces thresholds that suppress most detections; and our simulated IMU is a consumer-grade MEMS (bias 0.1 m/s^2) while the paper's Table II IMU is roughly two orders of magnitude quieter, so the strapdown residual here is about 10 m over 10 s. **This is not a test of the method under its published conditions, and no claim is made that our detector outperforms it.** An IMU-grade sensitivity arm was not run.
5. **Matching at 0.78 per hour on the matching set does not give the same rate on fresh clean data**: the verification rates run from 0.34 (B0) to 1.42 (N1), and worst-airframe upper bounds exceed 1 per hour for every method (1.4 for B0 up to 4.8 for X3). False alarms cluster in sessions with nuisance events, so Poisson bounds are optimistic.
6. **Consistent takeover is the common gap**: 0.33-0.50 for every method that detects it at all, 0.00 for X1, X2 and X3.

## 4. Outcome against the plan

The pre-registered rule is not met by B1, B2 or B3, so by the plan the paper states that these borrowed ideas did not improve our model's detection of consistent takeover on our simulator; B2 shows a small, statistically unresolved gain in overall detection and weak-spoofer detection that could be followed up with a larger validation set. The paper-method comparison holds only for the stated conditions (our simulated IMU, our airframe mix, generic X1 and X2). Reported with the numbers above, including where other methods do as well or better (G1, X2 on position-type attacks).
