# Gormus-method comparison on validation data (simulated)

Plan: `configs/gormus_v7_plan.json` (committed before any run). Datasets: `sim_v4_val` (train / calibration / validation split by session), `sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.

The Gormus method was run on our **simulated** sessions, not on its own data. Two classes (clean / spoofed; no jamming in our data). Split by session; the paper splits by random row. The paper's 96.4 % accuracy is a different measurement and is not compared here.

## Same sessions, every arm

| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |
|---|---|---|---|---|---|---|
| R0 | 0.897 [0.831, 0.939] (n=126) | 0.833 [0.608, 0.942] (n=18) | 1.2 / 16.7 | 0.98 (41 events, 41.7 h; upper 1.33) | 0.845 | 0.50 (n=60) |
| G1 | 0.841 [0.768, 0.895] (n=126) | 0.556 [0.337, 0.754] (n=18) | 5.3 / 17.3 | 0.58 (24 events, 41.7 h; upper 0.86) | 0.762 | 0.12 (n=60) |
| GF | 0.151 [0.099, 0.224] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.5 / 14.3 | 1.66 (69 events, 41.7 h; upper 2.10) | 0.007 | 0.00 (n=60) |
| GF_seed1 | 0.151 [0.099, 0.224] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.5 / 14.3 | 1.66 (69 events, 41.7 h; upper 2.10) | 0.007 | 0.00 (n=60) |
| GF_seed2 | 0.151 [0.099, 0.224] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.5 / 14.3 | 1.66 (69 events, 41.7 h; upper 2.10) | 0.007 | 0.00 (n=60) |
| GF_nopos | 0.135 [0.086, 0.205] (n=126) | 0.167 [0.058, 0.392] (n=18) | 0.5 / 12.3 | 0.38 (16 events, 41.7 h; upper 0.62) | 0.019 | 0.00 (n=60) |

Arms: R0 = our locked v4 primary (M2 ensemble, S_v3 features), scored unchanged. G1 = XGBoost on our 20 features (existing `gormus_xgb`, 20,000-row subsample; not the Gormus method). GF = Gormus full (16 receiver features, XGBoost 100/6/0.3, all train rows). GF_seed1/2 = GF with other model seeds. GF_nopos = GF without lat, lon, alt.

## Ordinary vs matched-power attackers (validation)

| Arm | Ordinary | Matched |
|---|---|---|
| R0 | 0.966 [0.885, 0.991] (n=59) | 0.836 [0.729, 0.906] (n=67) |
| G1 | 0.949 [0.861, 0.983] (n=59) | 0.746 [0.631, 0.835] (n=67) |
| GF | 0.322 [0.217, 0.449] (n=59) | 0.000 [0.000, 0.054] (n=67) |
| GF_seed1 | 0.322 [0.217, 0.449] (n=59) | 0.000 [0.000, 0.054] (n=67) |
| GF_seed2 | 0.322 [0.217, 0.449] (n=59) | 0.000 [0.000, 0.054] (n=67) |
| GF_nopos | 0.271 [0.174, 0.396] (n=59) | 0.015 [0.003, 0.080] (n=67) |

## Detection by attack type (validation)

| Arm | consistent_takeover | dynamic_takeover | ramp | ramp_then_step | static | step | step_then_ramp |
|---|---|---|---|---|---|---|---|
| R0 | 0.83 | 0.56 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 |
| G1 | 0.56 | 0.56 | 0.83 | 1.00 | 1.00 | 0.94 | 1.00 |
| GF | 0.22 | 0.17 | 0.22 | 0.06 | 0.11 | 0.11 | 0.17 |
| GF_seed1 | 0.22 | 0.17 | 0.22 | 0.06 | 0.11 | 0.11 | 0.17 |
| GF_seed2 | 0.22 | 0.17 | 0.22 | 0.06 | 0.11 | 0.11 | 0.17 |
| GF_nopos | 0.17 | 0.06 | 0.17 | 0.11 | 0.11 | 0.17 | 0.17 |

## Decision rule (written in the plan before the run)

Run a fresh-data comparison only if GF (seed 0) has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND (detection >= R0 - 0.02 OR consistent-takeover detection >= R0).

- False-alarm upper 95% bound <= 1.0/h: **False** (GF upper 2.10)
- Detection within 0.02 of R0: **False** (GF 0.151, R0 0.897)
- Consistent takeover >= R0: **False** (GF 0.22, R0 0.83)
- **Fresh test comparison warranted: False**

The rule is not met, so no fresh test set was generated. The validation numbers above are the result: the Gormus method as described does not reach our detector on these sessions.

## What was and was not used

- Features: lat, lon, alt, satellite_count, hdop, vdop, ground_speed, vertical_speed, heading, cn0, cn0_std, pos_change_rate, hdop_rollstd, vdop_rollstd, cn0_rollstd, cn0_delta.
- Missing raw inputs: none. The paper does not define its signal-consistency metrics; hdop/vdop/cn0 1 s rolling std and cn0 delta are a reconstruction. `heading` is derived from the velocity (course over ground) because there is no raw heading column; `yaw_rad` is IMU attitude and was not used. No speed-residual or other feature outside the paper's list was added.
- GF_nopos features: satellite_count, hdop, vdop, ground_speed, vertical_speed, heading, cn0, cn0_std, pos_change_rate, hdop_rollstd, vdop_rollstd, cn0_rollstd, cn0_delta.
- Alarm rule for every arm: persistence k=5, threshold set on clean calibration sessions for 0.5 FA/h, warm-up (first 10 s) inactive.
- GF trains on every active train row with no class weighting and no tuning; the score is the XGBoost log-odds margin.
- Sample sizes are small: the validation split holds the number of consistent-takeover sessions shown in the table (n); read the intervals, not just the points.

## Notes from the run

- R0 reproduces the locked validation record: detection 0.897 (locked 0.897), consistent takeover 0.83 (0.83), weak 0.845 (0.845), hold-out FA 0.98 (0.98).
- GF seeds 0, 1 and 2 give identical results. This is expected rather than a bug: with the library defaults the settings use no row or column subsampling, so `random_state` has nothing to randomise (my reading of the defaults; not tested separately). The seed arms therefore show no spread.
- Diagnostic (run after the results, no setting changed): GF separates spoofed from clean rows almost perfectly on its own training sessions (row-level AUC 0.9999, 1.1M rows) but weakly on held-out validation sessions (row AUC 0.69; 0.58 on `sim_v4_weakval`). The largest importances are cn0, cn0_std and cn0_rollstd. The model memorises session-specific values, which a session split exposes and a random row split (as in the paper) would hide. This is consistent with, but does not prove, row-split leakage in the paper; the paper's own data was not available.
- The alarm threshold is set for 0.5 FA/h on clean calibration sessions. For GF the hold-out false alarm still came out at 1.66/h (upper 2.10), above the 1.0 limit, because its clean-session score distribution differs between calibration and hold-out sessions.
- `v6_run` has no `--help` and is wired to the `sim_b6_*` datasets, so it was not used. `ten_layer_detector/v7_run.py` runs the same helpers on `sim_v4_*` instead; R0 reproduces its locked record through it.
- The existing `gnss_spoofing_dataset.csv.gz` in the Gormus folder (4,420 train / 7,120 test sessions, same session ids as `sim_v4_val` / `sim_v4_test` but different coordinates) was scored earlier in this session with a row-level script. That run used its own test split, so it is outside this protocol and is not part of these results.
