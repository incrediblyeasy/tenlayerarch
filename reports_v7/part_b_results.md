# Part B results: B3, B4, B5 (simulated, consumer IMU, validation data only)

Plan and rules: `configs/part_b_plan.json` (commit 6be25b3, before the run). Runner: `ten_layer_detector/v8_part_b.py`. Results: `results/part_b.json`. Fit and calibration on `b1_consumer_val`; attacked evaluation on `b1_consumer_eval` (240 consistent-takeover sessions); clean false alarms on `b1_consumer_fahold` (41.7 h). A0 reproduces the step 1 consumer baseline (0.571, 0.877). No test set was opened.

| Arm | Features | Consistent takeover (95% interval) | Detection | Matched-power | Ordinary | p90 delay (s) |
|---|---|---|---|---|---|---|
| A0 | 20 | 0.571 (0.508, 0.632) | 0.877 | 0.814 | 0.940 | 16.2 |
| B3_norm | 20 | 0.533 (0.470, 0.595) | 0.889 | 0.838 | 0.940 | 16.1 |
| B4_nostrength | 16 | 0.454 (0.392, 0.517) | 0.847 | 0.813 | 0.881 | 17.0 |
| B5_noconst | 19 | 0.379 (0.320, 0.442) | 0.832 | 0.738 | 0.926 | 15.4 |
| B4B5 | 15 | 0.196 (0.151, 0.251) | 0.787 | 0.736 | 0.839 | 17.1 |

False alarms on the clean hold-out (events, upper 95% bound per hour):

| Arm | Hover | Maneuver | Fixed wing | Large slow |
|---|---|---|---|---|
| A0 | 4, 0.98 | 8, 1.51 | 2, 0.69 | 1, 0.53 |
| B3_norm | 5, 1.12 | 12, 2.01 | 3, 0.84 | 5, 1.12 |
| B4_nostrength | 6, 1.25 | 6, 1.25 | 5, 1.12 | 1, 0.53 |
| B5_noconst | 5, 1.12 | 10, 1.77 | 0, 0.35 | 2, 0.69 |
| B4B5 | 4, 0.98 | 6, 1.25 | 1, 0.53 | 2, 0.69 |

## Rule outcomes

- **B3 (per-airframe normalisation): not accepted.** Maneuver (2.01), hover (1.12) and large slow (1.12) exceed the 1.0 per hour bound, and consistent takeover falls by 0.037. Overall detection rises by 0.012 and matched-power detection by 0.024, but the rule is about false alarms first. The hover problem stays.
- **B4 (no signal-strength features): not preferred.** Matched-power detection does not rise (0.813 against 0.814), ordinary detection falls by 0.060 and consistent takeover by 0.117. The signal-strength features stay in the model. The measured trade-off is that removing them costs detection against ordinary attackers and gains nothing against matched-power ones in this world.
- **B5 (no second-constellation feature): reported, no pass or fail.** Without `const_diff_m`, consistent takeover falls from 0.571 to 0.379, detection from 0.877 to 0.832 and matched-power detection from 0.814 to 0.738. If a bench receiver does not give the second-constellation solution, the hardware numbers should be expected near these, not near the A0 numbers. B4+B5 together reaches 0.196 consistent takeover.

No arm was accepted, so no fresh test set (seed 96000) was generated. The earlier note that detection against matched-power attackers was 0.898 with signal-strength features and 0.969 without them came from a different world and detector; it is not reproduced here.

Label: simulated.