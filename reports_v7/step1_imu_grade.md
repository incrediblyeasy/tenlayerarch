# Step 1: does a tactical-grade IMU raise consistent-takeover detection? (simulated)

Config: `configs/b1_imu_grade.json` (commit 1b5816f), committed before any B1 data. Code: `v7_b1.py` (evaluation), `v7_b1_test.py` (locked test). Results: `results/b1_imu_grade.json`, `results/b1_imu_grade_test.json`. Both worlds share every seed; only the IMU differs. Hashes in `DATASETS.md`. All results simulated.

## Evaluation set (`b1_g_eval`, seed 92000, 240 consistent-takeover sessions), standard calibration

| Method | Consistent takeover, consumer | Consistent takeover, tactical | Rise | Consumer interval width | Rule |
|---|---|---|---|---|---|
| B0 (current recipe) | 0.571 | 0.583 | +0.013 | 0.124 | no |
| B1 (+ Xie layer-1 statistics) | 0.554 | 0.550 | -0.004 | 0.125 | no |
| B2 (+ drift-corrected residual) | 0.546 | 0.875 | +0.329 | 0.125 | **yes** |
| B3 (+ strapdown check) | 0.575 | 0.496 | -0.079 | 0.124 | no |

Matched false-alarm level gives the same picture (B2: 0.592 to 0.925; others within -0.033 to -0.008). For B2, 79 consistent-takeover sessions were detected only in the tactical world and none only in the consumer world. Overall detection for B2 rises from 0.924 to 0.970, p90 delay 15.8 s to 14.0 s.

Rule (written before the run): a rise of at least 0.10 for at least one method that also exceeds the consumer interval width. **Met, by B2 only.**

## Locked test (`b1_g_test`, seed 93000, 160 consistent-takeover sessions, 1500 clean per airframe), opened once

| Grade | Method | Consistent takeover (95% interval) | Overall detection | FA/h (upper 95%) | p90 delay (s) |
|---|---|---|---|---|---|
| consumer | B0 | 0.481 (0.405, 0.558) | 0.868 | 0.30 (0.44) | 15.4 |
| consumer | B2 | 0.481 (0.405, 0.558) | 0.914 | 0.12 (0.22) | 14.9 |
| tactical | B0 | 0.487 (0.411, 0.564) | 0.868 | 0.44 (0.61) | 15.5 |
| tactical | B2 | 0.831 (0.766, 0.881) | 0.964 | 0.18 (0.30) | 13.8 |

Per-airframe false alarms (events, upper 95% per hour): tactical B2 hover 4 (0.49), maneuver 4 (0.49), fixed wing 1 (0.27), large slow 6 (0.63). Tactical B0 large slow reaches 16 events (1.25).

The evaluation-set result holds on the fresh test: B2 with a tactical IMU detects 0.831 of consistent takeovers, against 0.481 for B2 on a consumer IMU. The intervals do not overlap.

## What this says, and does not say

- The IMU grade is a limit on consistent-takeover detection, but only for a model that has the drift-corrected residual. Without it (B0, B1, B3) a better IMU does not help.
- With a consumer IMU, B2 does not help consistent takeover (0.481 on test), though it does raise overall detection and detects all dynamic takeovers on the evaluation set (1.00 against 0.65 for B0).
- The tactical parameters come from Xie et al. Table II noise levels plus stated assumptions for bias and scale factor (`configs/b1_imu_grade.json`). The result is conditional on those assumptions and on simulated data.
- This is a statement about what the detector could reach with better hardware. It is not a result about hardware, and nothing here was measured on a real tactical IMU.
- The earlier Step 2 and borrowed-method reports tested B2 on consumer IMU data only, which is why they found no gain.
