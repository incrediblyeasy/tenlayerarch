# Numbers and caveats for the paper (v3, all simulated)

**Headline model: LightGBM** (adopted 2026-10-26, `configs/adopted_model.json`). Not chosen by the selection rule (which picked the one-class SVM); chosen after the pre-registered tests, and confirmed on a second fresh set. Unbiased estimate (sim_test4): detection 0.991 (0.984-0.995), 0.37 false alarms/h (0.25-0.53), median delay 1.48 s, p90 4.1 s, consistent takeover 0.94, weak spoofers 0.948 (consistent takeover 0.65). Report the one-class SVM numbers below as the rule-selected result.

**Latest (gate test, LightGBM, persistence 5, margin 0.5; `sim_test5`/`sim_weak5`, fresh):** detection 0.994 (0.988-0.997); false alarms 0.72/h (range 0.55-0.93); median / p90 delay 0.94 / 3.2 s; consistent takeover 0.96; weak spoofers 0.950 (consistent takeover **0.687**, p90 delay **13.3 s**). Five of seven measurable gate targets met; the weak consistent-takeover target (0.85) and weak p90-delay target (5 s) are missed and reported as missed. Use these in place of the sim_test4 figures below for the final model settings.

Replace the v2 figures (19 features, 0.960 detection, 0.77 FA/h, twelve eligible models) with these.

## Setup
20 features; persistence 10 rows (1 s); calibration margin 0.25 FA/h; fitted and calibrated on `sim_fa2` (2210 train, 884 calibration sessions). Ten of 13 candidate models pass the eligibility rule (at most 1 FA/h, non-zero detection without signal strength, detection at least 0.5).

## Locked model (rule-selected): one-class SVM, test `sim_test2` (6000 clean, 1050 attacked sessions)
- Detection 0.970 (95% CI 0.957-0.978); false alarms 0.58 per hour, 48 events in 83.3 clean hours (exact range 0.42-0.76); median delay 1.0 s, 90th percentile 9.1 s.
- By type: consistent takeover 0.807; ramp 0.987; step-then-ramp 0.993; the other four 1.000.
- Weak spoofers (0-1 dB, `sim_weak`, 420 sessions): 0.919 overall; consistent takeover 0.533; ramp 0.900.

## Pre-registered comparison, fresh test `sim_test3`
| | One-class SVM | XGBoost | LightGBM |
|---|---|---|---|
| Detection | 0.969 | 0.984 | 0.983 |
| FA/h (range) | 0.48 (0.34-0.65) | 0.12 (0.06-0.22) | 0.17 (0.09-0.28) |
| Median / p90 delay s | 0.99 / 6.3 | 1.46 / 5.8 | 1.42 / 4.3 |
| Consistent takeover | 0.79 | 0.89 | 0.89 |
| Weak (0-1 dB) detection | 0.938 | 0.945 | 0.957 |

## LightGBM confirmation, fresh test `sim_test4` (pre-registered, LightGBM only)
Detection 0.991 (0.984-0.995); FA 0.37/h (0.25-0.53); median / p90 delay 1.48 / 4.1 s; consistent takeover 0.94; weak (0-1 dB) detection 0.948, weak consistent takeover 0.65. (Its sim_test3 false-alarm rate was 0.17/h; quote both, about 0.2-0.4/h.)

## Exploratory (state as such): GNSS-only features
LightGBM without IMU, barometer and Galileo features, on sim_test4 (reused, not unbiased): detection 0.897; consistent and dynamic takeover 0.67; weak spoofers 0.695 (consistent takeover 0.08). Position steps and ramps stay at 0.97-0.99.

## Three statements the paper must make
1. **Feature designed after seeing a test result.** The consistent-takeover weakness appeared in the v2 test (0.733). The long-window IMU feature was designed in response and tried on validation sessions; the v3 test set is a new dataset, but the improvement (to about 0.8) is not a blind prediction.
2. **The selection rule was amended after the first comparison.** A minimum detection of 0.5 was added after a decision tree and an Isolation Forest passed with almost no detection. Applied to both later comparisons, the original and amended rules select the same model.
3. **The model choice was a judgement on a tiny difference.** The one-class SVM won the delay tie-break by 0.08 s (one sample interval). On a fresh pre-registered test the boosted models were better on detection, false alarms, consistent takeover and 90th-percentile delay, and slower by about 0.4 s in median delay. Any claim about "the selected model" should say it was selected by the rule, and that boosted models performed better when tested afterwards (and LightGBM again on a second fresh set).

## Also state
- All results are from simulation; clock, sensor and spoofer parameters are assumptions; no bench or flight data yet.
- Hardware parsers are tested only on synthetic frames; there is no row assembler yet.
- Datasets are rebuilt from seeds (`DATASETS.md`, with content hashes); results are in `reports_v3/`, `results/`.

## v4 harder simulated world (fresh test `sim_v4_test`, opened once; see reports_v4/A5_test_result.md)
Primary (rule-selected, ensemble of LightGBM and one-class SVM): detection 0.871 (0.851-0.890); ordinary attackers 0.952, matched-power attackers 0.791; FA 0.66/h (upper 95% 0.86; fixed-wing alone 1.20); consistent takeover 0.59; weak (0-1 dB) detection 0.849, weak consistent takeover 0.49; median / p90 delay 1.0 / 16.2 s. v4 targets: false-alarm bound met; weak consistent takeover >= 0.85 and p90 <= 5 s missed. Exploratory variants (chosen after seeing validation): CUSUM 0.897, temporal 0.878, all-features 0.904. The v3 models on this world give detection 0.99 with 113-268 FA/h, i.e. they do not work there. State: validation promised consistent takeover 0.83 and the test gave 0.59 (validation set too small, 18 sessions).

## False-alarm variability and the v5 fix attempt (simulated; reports_v5/)
Same primary model, three fresh clean sets: 0.98/h (v4 hold-out, 41.7 h), 0.66/h (v4 test, 83.3 h, upper 95% 0.86), 0.49/h (v5 validation, 55.6 h). Per aircraft type 0.07-1.20/h across sets, with no consistent worst type (fixed wing 1.20 on the v4 test, 0.36 on v5 validation; hover 0.43 and 1.01). False alarms cluster: 55 test events in 38 sessions. Per-type thresholds and a larger calibration set (83 h) did not reduce them on fresh validation (hover 0.94/h in both) and no fix was accepted. Do not cite a per-type false-alarm ranking.

## Round 2: calibration to real clean nuisances (simulated world; reports_v5/R2_result.md)
Real clean Nayfeh recordings (12 flights, 63.9 min): satellite-count drops 2.07/min (1.46-2.70), rises 2.15/min, HDOP changes >= 0.2 in 1 s 1.08/min, position jumps >= 3 m 0. Original simulator: 6.2, 6.1, 4.4, 0.54 per minute; v4 world 14.0, 13.9, 10.0, 1.66. After calibration (sim_v5): 1.8, 1.9, 1.5, 0.07. Test in the calibrated world (83.3 clean hours): old primary 0.91 FA/h (fixed wing 1.49), detection 0.854, p90 16.3 s; retrained recipe 0.07 FA/h (upper 95% 0.16; per type 0.19, 0, 0.10, 0), detection 0.719, p90 20.1 s, consistent takeover 0.22; reset-timed attackers 0.742; 5 s flag gate 0.05 FA/h, detection 0.710, reset-timed 0.735. State: one open-sky site; large HDOP jumps and the position/velocity residual remain unmatched; lock resets not validated.

## Borrowed methods and matched false-alarm comparison (simulated, calibrated world; reports_v6/final.md)
Matched level: threshold with a 95% Poisson upper bound of at most 1 FA/h on an 83.3 h clean set (<= 65 events); re-measured on 41.7 h: 0.34-1.42/h. Detection (validation attacked sessions): ten-layer recipe 0.865 (0.795-0.914), + drift-corrected residual 0.913, + strapdown 0.905, + Xie layer-1 0.889, XGBoost on our features 0.897, receiver-only XGBoost 0.825 and LightGBM 0.833, generic Kalman innovation 0.849 (consistent takeover 0.00), generic direct comparison 0.429, Xie two-layer cascade 0.087 (0.206 at 5 FA/h). Consistent takeover 0.44 for all full-input learned variants, 0.33 receiver-only. State: no ranking among the full-input learned methods (intervals overlap); the Xie result is under a consumer-grade simulated IMU and an un-normalised airframe mix; X1 and X2 are generic.

## CODE_FIX_PLAN (simulated)
- Tactical IMU, B2, consistent takeover on locked test: 0.831 (0.766-0.881) vs consumer 0.481 (0.405-0.558): results/b1_imu_grade_test.json.
- Same, B0: 0.487 vs 0.481 (no change).
- Code-carrier level shift: consistent takeover 0.512 to 0.588 at matched FA, not accepted (hover FA): results/b2_checks.json.

## CODE_IMPROVEMENT_TODO (simulated, validation)
- Part A corrections, old and new values: reports_v7/part_a_corrections.md (results/before_part_a, results/v7_*_val.json).
- B5, without const_diff_m: consistent takeover 0.379 against 0.571, detection 0.832 against 0.877 (results/part_b.json).

## Kinematic estimator Week 3 (2026-11-23, simulated; results/kinematic_week3_test.json, reports_v7/kinematic_week3_test.md; paper Section V-G, Table "kinematic estimator")
World: sim_v4 builder with the v5 quiet block, consumer IMU, command stream (wind 0.3 m/s, lag 1.0 s assumed). Sealed test: 1,120 attacked sessions (7 types x 160), 83.3 clean hours; weak test separate (few clean hours, upper FA bound about 2.6/h).
- Set A (18 GPS features after Spearman cleanup; 2 of 20 dropped): LightGBM detection 0.849, consistent takeover 0.406, slow CT 0.348, FA 0.11/h (upper 0.21).
- Set B (A + 8 kinematic estimator features, rule-accepted): LightGBM 0.965 / 0.787 / 0.609, FA 0.91/h (upper 1.14), precision 0.934, F1 0.949, PR-AUC 0.938; locked v4 ensemble 0.950 / 0.769 / 0.580, FA 0.61/h (upper 0.80).
- Set C (B + clock; not accepted on validation): LightGBM 0.963 / 0.769 / 0.594, FA 0.67/h; ensemble 0.944 / 0.756 / 0.551, FA 0.46/h (upper 0.63).
- Measured: overall detection 0.97; consistent takeover 0.787; slow consistent takeover 0.609; FA 0.91/h (B, LightGBM).
- Not claimed: corridor bound (32 of 160 ramps exceed it, up to 21.1 m), gate skipping the classifier, clock features help, any hardware result.
- Precision and F1 depend on the clean/attacked ratio (9 clean false-alarm events vs 1,120 attacked sessions for A/LightGBM). Do not compare the 0.994 of the original simulator with 0.965 here: different worlds (the first is sim_v3 without matched-power attackers or the realistic IMU).

## Week 3 follow-ups (results/kinematic_week3_followup.json, reports_v7/kinematic_week3_followup.md; paper Section V-G)
- Attribution (validation, exploratory): A 0.44 CT / 0.18 weak CT; A + {magnitude, rate, CUSUM, variance} 0.78 / 0.70 at 0.55 FA/h hold-out; B 0.78 / 0.72 at 0.96; A + {baro_vs_gps_alt, imu_vs_gps_accel} 0.50 / 0.23. Main validation CT has n = 18, so differences under 0.1 are noise.
- FA fix on sim_t3_test2 (set B, LightGBM; 41.7 clean h): F0 locked 1.66/h (upper 2.10), det 0.970, CT 0.831; F1 0.67 (0.97), 0.961, 0.787; F2 1.15 (1.53), 0.965, 0.806; F3 0.50 (0.77), 0.960, 0.781. None accepted. F0 on the sealed test was 0.91/h: false-alarm rates differ by nearly 2x between fresh sets.
- Robustness (80 CT sessions per scenario; kinematic estimator assumes lag 1.0 s, wind 0.3): B CT / FA per hour: lag 0.5 s 0.89 / 1.9; lag 1.5 s 0.86 / 3.5 (rule: fails narrowly); wind 0.6 0.78 / 19.2; wind 1.0 0.80 / 106. A: FA 0.12-0.55. B with threshold recalibrated on half the scenario's clean sessions: FA 0.4-0.7, CT 0.74 (lag 0.5), 0.73 (lag 1.5), 0.50 (wind 0.6), 0.33 (wind 1.0).

## Phase 1.2 (exploratory, validation sets; `reports_v7/phase12.md`, `results/phase12.json`)
LightGBM, persistence 5. Detection / consistent takeover (95% CI) / hold-out FA/h: X (the four layer-1 statistics of [12], repo reading) 0.45 / 0.00 (0.00-0.18) / 0.36; RX (12 receiver observables) 0.60 / 0.44 / 0.91; X+RX 0.70 / 0.44 / 0.89; A 0.85 / 0.44 / 0.43; B 0.97 / 0.78 (0.55-0.91) / 0.96. Table 2 of [12] was not checked against the paper.

## Phase 2A: Nayfeh clean streams + injected attacks (`reports_v7/nayfeh_hybrid.md`, `results/nayfeh_hybrid.json`)
Receiver files hold only position/velocity/DOP/sats (no IMU, baro, C/N0, commands). Six receiver-available features, LightGBM trained and calibrated on simulation, frozen. Real clean 0.95 h: 0 false-alarm events (upper 95% 3.89/h). Detection 0.00 on 1176 hybrid sessions (CT 840, step 168, ramp 168; upper bound 0.01); the same model on simulated validation detects 0.04. Uninformative for detection: position+velocity+DOP alone do not separate these attacks from benign jumps.

## Stack (Step 1), sealed sim_t3_test3 (`results/stack_test.json`, `results/stack_val.json`, `configs/locked_stack.json`)
Locked LightGBM/B: det 0.973, CT 0.83, FA 1.25 (up 1.64), delay 1.8/14.8; stack default: 0.971, 0.83, 1.49; stack tuned (k 4): 0.952, 0.83, 0.53 (up 0.80), delay 2.4/15.0. Validation: 0.968/0.960/0.913, CT 0.78/0.78/0.72. Comment 4 (slow CT withheld): <0.10 oc 0.58 vs bin 0.61; 0.10-0.15 oc 0.78 vs bin 0.63; >=0.15 oc 0.94 vs bin 0.88; FA 0.89 vs 0.58 (not equal FA). Comment 1c: X (Xie layer-1) det 0.43, CT 0.00, FA 0.26; B 0.97, 0.83, 1.25.

## PX4 ULog hybrid evaluation (`results/px4_hybrid_eval.json`, `reports_v7/px4_hybrid_eval.md`, plan `configs/px4_hybrid_eval_plan.json`)
Frozen tuned stack (locked_stack.json, k 4, threshold 0.880 from the simulated calibration split), no refit or recalibration on PX4 data; 10 of 26 features zero-filled (no C/N0, clock or lock fields in PX4 logs). Attacks injected on the GPS stream only; IMU, barometer, attitude and commands are the recorded ones.
**Provenance caveats:** only one segment has real GPS: `2eb639d6`, 77 s (1.3 min), a single outdoor flight. It is an end-to-end flight-stack proof of concept, not a statistical real-hardware benchmark. The other 24 segments (118.8 min) come from autopilot simulation (SITL and HITL/SIH with hdop 0 and constant satellites), so their IMU, barometer and commands are simulated. Multi-hour real-hardware evaluation is scoped to Cube Orange DataFlash recordings.
- Real GPS (28 attacked sessions, 0.02 clean h): detection 0.89 (0.73-0.96); consistent takeover 0.85 (0.64-0.95), below 0.15 m/s^2 0.62 (0.31-0.86, n 8); ramp 1.00, step 1.00 (n 4 each); F1 0.94; delay median 12.9 s, p90 15.9 s; FA 0 events, upper bound 198/h (uninformative).
- Simulated GPS, all 24 segments (672 attacked, 1.91 clean h): detection 0.80 (0.77-0.83); CT 0.79; ramp 0.79; step 0.86; F1 0.86; PR-AUC 0.935; FA 44 events, 23.0/h (upper 30.9), almost all from the four divergent logs; delay median 13.1 s, p90 68.0 s.
- Simulated GPS, 20 convergent segments (560 attacked, 1.55 clean h; excludes 834bb031, bb622592, d146fd4e, ec6f3963 pre-identified from the unedited kinematic estimator residual): detection 0.84 (0.81-0.87); CT 0.81; CT < 0.15 m/s^2 0.54 (0.47-0.62); CT >= 0.15 0.98; ramp 0.90; step 0.99; F1 0.91; PR-AUC 0.980; FA 1 event, 0.65/h (upper 3.59); delay median 12.7 s, p90 37.7 s.

## Row-level PR-AUC, sealed sim_t3_test3, clean rows + consistent takeover (`paper/figs/fig_pr_curves.png`)
X (layer-1 statistics of [12]) 0.04; A 0.51; B locked LightGBM 0.71; tuned stack 0.73. Row-level; feature-set variants, not re-implemented baselines.

## Same search for all methods, sealed sim_t3_test4 (`reports_v7/baselines_tuned.md`, `results/baselines_tuned.json`, plan `configs/baselines_tuned_plan.json`)
Detection / CT / slow CT / FA/h (upper) / delay med-p90: B default k5 0.966 / 0.81 / 0.59 / 1.10 (1.47) / 1.8-14.5; B tuned k1 0.952 / 0.79 / 0.56 / 0.82 (1.14) / 2.3-14.2; Xie layer-1 + tuned LightGBM k2 0.489 / 0.01 / 0.02 / 0.86 (1.20); Gormus features + tuned XGBoost k5 0.316 / 0.23 / 0.23 / 2.16 (2.66); Gormus default 0.224 / 0.21 / 0.19 / 1.54; KF innovation (untuned, threshold only) k1 0.838 / 0.01 / 0.00 / 0.46 (0.71). Feature-set variants in our pipeline, not full re-implementations; Xie layer 2 not included.

## Event-based false-alarm ratio FAR_event = 100*FP/(TP+FP) = 100 - precision (`results/far_event.json`, from saved counts, no retraining)
FP = clean false-alarm events, TP = detected attacked sessions; ratio-dependent (false discovery ratio), always reported with FA/h.
sim_t3_test3: B locked 4.6% (1.25/h), stack default 5.4% (1.49/h), stack tuned 2.0% (0.53/h); Xie layer-1 stats 2.2% (0.26/h, CT 0.00).
sim_t3_test4: B default 4.1% (1.10/h), B tuned 3.1% (0.82/h), Xie12 6.2%, Gormus13 20.3% (2.16/h), KF14 2.0% (0.46/h; CT 0.01).
PX4: real GPS 0.0% (25 TP, 0 FP, 0.02 clean h: uninformative), simulated GPS all 7.6% (23.0/h), convergent 0.2% (0.65/h).
Validation (phase12): X 9.5%, RX 20.2%, X+RX 12.9%, A 0.9%, B 10.9%.
Note: the 6.6% quoted in the plan is 100 - 93.4 from the older sim_t3_test; each set has its own value.
Terminology: the paper now says "kinematic consistency estimator / features" instead of "kinematic consistency estimator"; the code keeps the names kinematic estimator.py, kinematic_features.py.
