# Xie-method comparison on validation data (simulated)

Plan: `configs/xie_v7_plan.json` (committed before any run). Datasets: `sim_v4_val` (train / calibration / validation split by session), `sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.

Xie's two-layer method (`baselines/xie_layer1.py`, `xie_layer2.py`) was run on our **simulated** sessions, not on its own data. Alarm: its native decision every 1 s, no persistence. Thresholds from the grid in the plan, set on clean calibration sessions (plus the train-split attacked windows for the P_MD term of Eq. 20). All IMU columns the method needs (accelerometer, gyroscope, attitude) exist, so no arm is marked not applicable.

## Every arm, same sessions

| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |
|---|---|---|---|---|---|---|
| R0 (ours, from the Gormus run) | 0.897 [0.831, 0.939] (n=126) | 0.833 [0.608, 0.942] (n=18) | 1.2 / 16.7 | 0.98 (41 events, 41.7 h; upper 1.33) | 0.845 | n/a here |
| XC | 0.817 [0.741, 0.875] | 0.500 [0.290, 0.710] (n=18) | 3.0 / 15.1 | 137.76 (5740 events, 41.7 h; upper 141.37) | 0.798 | 0.35 (n=60) |
| XL1 | 0.333 [0.257, 0.419] | 0.056 [0.010, 0.258] (n=18) | 5.7 / 27.3 | 21.26 (886 events, 41.7 h; upper 22.71) | 0.305 | 0.13 (n=60) |
| XL2 | 0.817 [0.741, 0.875] | 0.500 [0.290, 0.710] (n=18) | 3.0 / 15.1 | 137.28 (5720 events, 41.7 h; upper 140.88) | 0.793 | 0.35 (n=60) |

Arms: XC = full cascade, thresholds by the paper's Eq. 20 (primary). XL1 = Layer 1 alone. XL2 = Layer 2 alone. *_budget = the same with thresholds chosen for the lowest missed detection under 0.5 clean events/h on calibration (our common alarm budget). R0 = our locked v4 primary, copied from `results/v7_gormus_val.json`.

## Thresholds chosen

| Arm | (gamma_pos, gamma_vel, gamma_res) | P_FA (cal windows) | P_MD (train windows) | Cal events/h |
|---|---|---|---|---|
| XC | (53.1, 537, 18) | 0.1018 | 0.601 | 145.17 |
| XL1 | (40.5, 127, off) | 0.0684 | 0.879 | 23.67 |
| XL2 | (off, off, 18) | 0.1000 | 0.601 | 144.36 |

## Detection by attack type (validation)

| Arm | consistent_takeover | dynamic_takeover | ramp | ramp_then_step | static | step | step_then_ramp |
|---|---|---|---|---|---|---|---|
| XC | 0.50 | 1.00 | 0.61 | 0.94 | 1.00 | 0.94 | 0.72 |
| XL1 | 0.06 | 0.83 | 0.11 | 0.28 | 0.67 | 0.22 | 0.17 |
| XL2 | 0.50 | 1.00 | 0.61 | 0.94 | 1.00 | 0.94 | 0.72 |

## Ordinary vs matched-power attackers (validation)

| Arm | Ordinary | Matched |
|---|---|---|
| XC | 0.746 | 0.881 |
| XL1 | 0.322 | 0.343 |
| XL2 | 0.746 | 0.881 |

## Xie's own test on our sessions (1200 clean validation sessions, attack injected in memory)

Hybrid ramp-and-step on the reported position, velocity untouched, onset 30 s: 9 m = ramp 0.45 m/s for 10 s then a 4.5 m step; 27 m = ramp 1.35 m/s then a 13.5 m step. The ramp/step split is our construction (plan: `paper_test`). Thresholds are those above, unchanged.

| Case | Arm | Detection | Median / p90 delay (s) |
|---|---|---|---|
| 9m | XC | 0.455 [0.427, 0.483] (n=1200) | 9.0 / 21.0 |
| 9m | XL1 | 0.122 [0.105, 0.142] (n=1200) | 12.0 / 24.0 |
| 9m | XL2 | 0.450 [0.422, 0.478] (n=1200) | 9.0 / 21.0 |
| 27m | XC | 0.900 [0.882, 0.916] (n=1200) | 11.0 / 12.0 |
| 27m | XL1 | 0.122 [0.105, 0.142] (n=1200) | 11.0 / 24.0 |
| 27m | XL2 | 0.898 [0.880, 0.914] (n=1200) | 11.0 / 12.0 |

Compare with the table above: the simulator's attacks differ from the paper's in type (consistent and dynamic takeovers move velocity with position; steps are 5-100 m), not in sensor.

## Decision rule (written in the plan before the run)

Run a fresh-data comparison only if XC has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND (detection >= R0 - 0.02 OR consistent-takeover detection >= R0).

- False-alarm upper 95% bound <= 1.0/h: **False** (XC upper 141.37)
- Detection within 0.02 of R0: **False** (XC 0.817, R0 0.897)
- Consistent takeover >= R0: **False** (XC 0.50, R0 0.83)
- **Fresh test comparison warranted: False**

The rule is not met, so no fresh test set was generated. The validation numbers above are the result: the Xie method as described does not reach our detector on these sessions.

## What was and was not done

- Earth-rotation and transport-rate terms of Eq. (27) are omitted (the simulated IMU has none); v_thre = 1.0 m/s (not given in the paper).
- The paper's Table II lists sensor noise, durations and update periods only, so the earlier claim that Xie's sensor is "far more precise" is not supported and is not made. The fair difference is the attack type: Xie tested ramp-and-step offsets of 9-27 m, not consistent takeovers.
- Eq. 20 needs attacked windows for P_MD; the train-split attacked windows were used for that term only (no model fitted, no validation data).
- Sample sizes are small for consistent takeovers (see n); read the intervals, not just the points.

## Notes from the run

- XL1_budget: no grid combination keeps clean calibration events <= 0.5/h; arm not run (reported as unreachable, not as zero).
- XL2_budget: no grid combination keeps clean calibration events <= 0.5/h; arm not run (reported as unreachable, not as zero).
- XC_budget: no grid combination keeps clean calibration events <= 0.5/h; arm not run (reported as unreachable, not as zero).

## A5 check: why Layer 1 gives the same detection at 9 m and 27 m

Checked on all 1200 clean validation sessions with the XL1 thresholds (position slope 40.5, velocity ratio 126.7, third statistic off). The XL1 thresholds are far above a 9 m or 27 m offset, so Layer 1 does not respond to the injected offset:

- The alarm array with the attack injected is identical to the alarm array of the same session without it in 1173 of 1200 sessions (9 m) and 1160 of 1200 (27 m); the 9 m and 27 m arrays are identical to each other in 1163 sessions.
- 172 of 1200 un-injected clean sessions already raise an alarm after 30 s (0.143), which equals the XL1 "detection" under the old counting rule. Under the corrected rule (a rising edge at or after onset) it is 0.122.
- The XL1 paper-test detection is therefore a false-alarm rate on clean sessions after the onset time, not a detection of the injected attack. Read the XL1 rows of the table above that way. XC and XL2 do respond to the offset (XC 0.455 at 9 m, 0.900 at 27 m).

Part A changes (counting rule, seed) moved XC validation detection from 0.849 to 0.817 and XL1 from 0.365 to 0.333: the Xie arms alarm so often that many "detections" were alarms already on at onset. See `reports_v7/part_a_corrections.md`.
