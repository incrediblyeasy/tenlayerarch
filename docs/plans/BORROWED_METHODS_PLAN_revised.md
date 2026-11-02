# Borrowed-Methods Plan: Improving Our Model With Ideas From the Reference Papers

Goal: determine which detector genuinely catches spoofing and does so fastest, at the same false-alarm level, on the same simulated sessions. Any method (ours or a reference paper's) is judged only by detection and delay at matched false-alarm rates, never by its design.

Scope: this plan adds candidate variants and baselines. It does not change the locked v4 model or the round-2 model (`configs/locked_model_r2.json`). Those results stay as reported.

## 1. What we borrow, and what we do not

| Source | Idea | Use in this plan | Reason |
|---|---|---|---|
| Xie et al. (2026), Layer 1 | Window statistics: mean absolute deviation of the displacement residual, ratio of GNSS velocity variance to IMU acceleration variance, slope of position drift | Candidate features (B1) | Cheap, use signals we already have |
| Xie et al. (2026), closed loop | GNSS corrects IMU drift over time | Drift-corrected residual feature (B2) | Our careful takeover hides inside IMU drift; a cleaner drift estimate may expose the offset |
| Xie et al. (2026), Layer 2 | Position and attitude consistency against IMU-only dead reckoning | Full dead-reckoning check (B3), and the paper's own method as a baseline | Our dead-reckoning residual is a simpler version; the paper's version may be stronger |
| Xie et al. (2026) | Direct-comparison and Kalman-innovation baselines | Baselines (X1, X2) | Needed to test the paper's 57% speed claim, which the reproduction could not test |
| Gormus et al. (2026) | XGBoost on GNSS features | Supervised baseline (G1) on our features | Their model family on our data, to isolate the effect of features |
| Nayfeh et al. (2023) | Classifier on GNSS receiver features | Baseline (N1) using only GNSS-based features | Their approach without our inertial features |
| Spanghero & Papadimitratos (2024) | Time cross-check against external time sources | Not used | Needs trusted external time, not available on a drone |

Not borrowed, and why:
- Latitude, longitude, altitude and time as features. They let a model learn where and when a flight happened.
- Random row splits. They inflate results when samples from one flight appear in both training and test sets.
- Accuracy as the headline metric. We report detection, false alarms per hour and delay.

## 2. Prerequisites

**P1. Attitude in the simulator.** The trajectory code currently keeps attitude level apart from yaw. Xie's Layer 2 uses quaternion attitude with Earth rotation. A test of B3 on a level-only simulator would not be a faithful test. Before B3:
- add roll and pitch to the simulator's motion, with the existing platform settings;
- record the change in its own config (`configs/sim_v6.json`), committed before any data is generated.

**P2. Paper baselines implemented.** X1 (direct comparison) and X2 (Kalman innovation) must be implemented from the descriptions in Xie et al. The implementation is checked against the paper's equations, not tuned to beat our model. Their parameters are taken from the paper's Table II.

**P3. Test data.** All comparisons use fresh simulated sessions with new seeds, generated after the configs are committed:
- main world: the round-2 calibrated world (`sim_v5.json`), with attack types, power levels and matched-power attackers as in `sim_r2_*`;
- secondary world: the v4 world, for comparison with earlier results;
- a weak-power set and a reset-timed set, as in round 2.

Hashes recorded in `DATASETS.md`.

## 3. Variants

All variants use the same calibration procedure, the same alarm rule (persistence and threshold set on clean calibration sessions) and the same metrics as the current model.

**B0. Current model (reference).** The round-2 retrained model (R1) and the old locked primary (R0), both scored unchanged on the new sets.

**B1. Xie Layer-1 statistics as features.** Add the three window statistics to the feature set: mean absolute deviation of the displacement residual, velocity-to-acceleration variance ratio, and drift slope. Retrain with the same model family.

**B2. Drift-corrected residual.** Estimate the IMU drift from GNSS over clean windows, then compute the dead-reckoning residual after removing the estimated drift. Add as a feature. The GNSS-based drift estimate is computed only from data before the window, so the feature is causal.

**B3. Full position-attitude check.** Implement the dead-reckoning check with attitude (P1). Add its residual as a feature, and also test it as a standalone check.

**X1 and X2. Paper baselines.** Direct comparison and Kalman innovation, as standalone detectors with their own thresholds set on clean calibration sessions.

**X3. Xie's full method.** Layer 1 and Layer 2 as the paper describes, with the paper's cascade. This is the paper's method, reported as the paper's method.

**G1. XGBoost on our features.** Gormus's model family, trained on our 20-feature set with clean and attacked labels, with the same train, calibration and test split as our models.

**N1. GNSS-only features.** Nayfeh-style: only receiver-side features, no inertial or barometric features. This reuses the GNSS-only setting from the earlier exploratory test, now on fresh data.

Combinations: B1 + B2, and B1 + B3, tested only if the single variants show an effect on validation.

## 4. Metrics and reporting

The question for every method is the same: which detector genuinely catches spoofing, and how quickly, at the same false-alarm level. Methods are compared by outcome, not by their design.

For every variant, on every test set, report:
- detection rate on attacked sessions, with a 95% confidence interval from bootstrap over sessions;
- detection by attack type, including consistent and dynamic takeover, and matched-power attackers separately;
- delay from attack onset to first alarm, median and 90th percentile, per attack type;
- false alarms per hour of clean flight, as event count and rate, with an upper 95% bound, per aircraft type;
- detection and delay at matched false-alarm rates. Each method's threshold is set so that its clean-flight false-alarm rate is the same target (1 per hour upper bound). The full detection-versus-delay curve for each method is also reported, so that no method wins only because it alarms more often;
- weak-power detection and weak consistent takeover;
- decision time per window on this machine (not the Jetson, which is measured separately).

Accuracy is not a headline metric. A method that alarms more often is never ranked faster without showing its false-alarm rate alongside.

Comparability rules:
- Every method runs on the same sessions with the same attacks.
- GNSS-only methods (Gormus, Nayfeh, N1) are compared on the GNSS-only data. IMU-based methods (Xie, B1 to B3, our model) are compared on the full data. Both groups are shown in the same table, with the input set labelled.
- A method that cannot run on an input (for example, Xie without an IMU) is reported as not applicable, not as a zero.

## 5. Decision rule (written before any run)

Selection uses validation sessions only.

**Improvement counts only if all of these hold on validation:**
1. Detection of consistent takeover rises by at least 0.05 over B0.
2. Overall detection does not fall by more than 0.02.
3. Every aircraft type stays at or below 1.0 false alarms per hour (upper bound on the main world).
4. p90 delay does not rise by more than 1 s.

**Comparison with a paper's method counts only if (outcome-based):**
- the paper's method and our variant are run on the same sessions, with the same metric definitions;
- the paper's method is implemented from its equations and checked by one review pass before the run;
- detection and delay are reported at matched false-alarm rates, with the full trade-off curves, including where the paper's method does better.

Only variants that meet the rule on validation are tested on the fresh test set, once, with the locked configuration. Any variant that fails is reported with its numbers.

## 6. Acceptance and claims

- If no variant meets the rule, the paper states that the borrowed ideas did not improve our model on our simulator.
- If a variant meets the rule, the paper states the gain on the test set with its interval, and states which world and attack types it applies to.
- No claim that our model is "better than" a paper's method unless the comparison in section 5 is met. Otherwise we say the methods were compared on the same simulated data, and give the numbers.

## 7. Code locations

| File | Work |
|---|---|
| `ten_layer_detector/sim/trajectory.py` | P1: add roll and pitch (new config only) |
| `ten_layer_detector/sim/sensors.py` | P1: attitude-consistent IMU output |
| `ten_layer_detector/features.py` | B1, B2, B3 features |
| `ten_layer_detector/baselines/xie_layer1.py` (new) | B1 statistics |
| `ten_layer_detector/baselines/xie_layer2.py` (new) | B3 and X3 cascade |
| `ten_layer_detector/baselines/direct_comparison.py` (new) | X1 |
| `ten_layer_detector/baselines/kf_innovation.py` (new) | X2 |
| `ten_layer_detector/baselines/gormus_xgb.py` (new) | G1 |
| `ten_layer_detector/baselines/nayfeh_gnss_only.py` (new) | N1 |
| `ten_layer_detector/v6_run.py` (new) | Runner for this plan, validation and test |
| `configs/borrowed_v6_*.json` (new) | Each variant's config, committed before its run |
| `tests/test_baselines.py` (new) | Checks each baseline against its paper's equations on synthetic inputs |

Each module has a unit test. Existing tests must still pass.

## 8. Order of work

1. P1: attitude in the simulator, new config, commit.
2. P2: implement X1, X2 and X3 from the papers, with unit tests against the equations. Commit.
3. Generate validation sets (new seeds), record hashes.
4. Run B0 through N1 on validation only. Record every result.
5. Apply the decision rule (section 5). Write `reports_v6/validation_decision.md` with the commit hash of the configs.
6. For variants that pass, lock configs, generate fresh test sets, run once, report against section 4.
7. Write `reports_v6/final.md`, including variants that failed.

## 9. Risks

- **Our baselines may be weaker than the paper's.** A mis-implemented baseline makes our model look better. Mitigation: P2 checks each baseline against the paper's equations and its own example numbers.
- **Attitude changes the simulator.** Adding roll and pitch changes every result. Mitigation: results from the old simulator are kept separate and labelled.
- **Overfitting to validation.** Many variants and combinations raise the chance of a lucky result. Mitigation: a small fixed set of variants, one fresh test, and all results reported.
- **Their data is not our data.** Their numbers come from different setups. Mitigation: no comparison is made against their reported numbers, only against their methods run on our sessions.
