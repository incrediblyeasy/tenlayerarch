# Spanghero-method comparison on validation data (simulated)

Plan: `configs/spanghero_v7_plan.json` (committed before any run, commit e1b6cc3). Datasets: `sim_v4_val` (train / calibration / validation split by session), `sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.

Only the **local-oscillator check** could be run, on our **simulated** receiver clock. The simulated clock is a two-state bias/drift random walk with assumed (TCXO-like) noise (`sim/clock_model.py`), not a measured precision oscillator, so the local check is an approximation. The paper's field results on real hardware are not compared.

## External time cross-check: NOT APPLICABLE

The paper cross-checks GNSS time against authenticated external sources (NTS, NTP, Roughtime). Our data has no external time source, so this check was not run. It is reported as not applicable, not as zero.

## Local-oscillator check, every arm

| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |
|---|---|---|---|---|---|---|
| SP_innov | 0.151 [0.099, 0.224] (n=126) | 0.000 [0.000, 0.176] (n=18) | 0.4 / 1.0 | 0.67 (28 events, 41.7 h; upper 0.97) | 0.329 | 0.03 (n=60) |
| SP_drift | 0.198 [0.138, 0.277] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.6 / 1.2 | 1.27 (53 events, 41.7 h; upper 1.66) | 0.400 | 0.30 (n=60) |
| SP_allan | 0.206 [0.145, 0.285] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.6 / 1.1 | 0.60 (25 events, 41.7 h; upper 0.89) | 0.407 | 0.30 (n=60) |
| SP_local | 0.214 [0.152, 0.294] (n=126) | 0.222 [0.090, 0.452] (n=18) | 0.5 / 0.8 | 1.27 (53 events, 41.7 h; upper 1.66) | 0.433 | 0.30 (n=60) |
| R0 | 0.897 [0.831, 0.939] (n=126) | 0.833 [0.608, 0.942] (n=18) | 1.2 / 16.7 | 0.98 (41 events, 41.7 h; upper 1.33) | 0.845 | 0.50 (n=60) |
| SP_external | not applicable | not applicable | not applicable | not applicable | not applicable | not applicable |

Arms: SP_innov = clock bias innovation (`clk_innov_ns`); SP_drift = drift step (`clk_drift_step_nsps`); SP_allan = Allan deviation of the drift (`allan_dev_nsps`); SP_local = max of the three, each scaled by its 99th percentile on clean train rows (the only arm that feeds the decision rule). R0 = our locked v4 primary, copied from `results/v7_gormus_val.json`.

## Ordinary vs matched-power attackers (validation)

| Arm | Ordinary | Matched |
|---|---|---|
| SP_innov | 0.305 [0.203, 0.431] (n=59) | 0.015 [0.003, 0.080] (n=67) |
| SP_drift | 0.424 [0.306, 0.551] (n=59) | 0.000 [0.000, 0.054] (n=67) |
| SP_allan | 0.424 [0.306, 0.551] (n=59) | 0.015 [0.003, 0.080] (n=67) |
| SP_local | 0.458 [0.337, 0.583] (n=59) | 0.000 [0.000, 0.054] (n=67) |
| R0 | 0.966 [0.885, 0.991] (n=59) | 0.836 [0.729, 0.906] (n=67) |

## Detection by attack type (validation)

| Arm | consistent_takeover | dynamic_takeover | ramp | ramp_then_step | static | step | step_then_ramp |
|---|---|---|---|---|---|---|---|
| SP_innov | 0.00 | 0.06 | 0.00 | 0.33 | 0.22 | 0.17 | 0.28 |
| SP_drift | 0.22 | 0.00 | 0.22 | 0.39 | 0.11 | 0.17 | 0.28 |
| SP_allan | 0.22 | 0.00 | 0.22 | 0.39 | 0.11 | 0.17 | 0.33 |
| SP_local | 0.22 | 0.00 | 0.22 | 0.39 | 0.17 | 0.17 | 0.33 |
| R0 | 0.83 | 0.56 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 |

## Decision rule (written in the plan before the run)

Run a fresh-data comparison only if SP_local has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND (detection >= R0 - 0.02 OR consistent-takeover detection >= R0).

- False-alarm upper 95% bound <= 1.0/h: **False** (SP_local upper 1.66)
- Detection within 0.02 of R0: **False** (SP_local 0.214, R0 0.897)
- Consistent takeover >= R0: **False** (SP_local 0.22, R0 0.83)
- **Fresh test comparison warranted: False**

The rule is not met, so no fresh test set was generated. The validation numbers above are the result.

## What was and was not used

- Method needs an external time source or a precision oscillator. We have neither; the simulator gives only an approximate clock model.
- Alarm rule for every arm: persistence k=5, threshold set on clean calibration sessions for 0.5 FA/h, first 10 s inactive.
- The paper targets time manipulation (150 us takeovers, smooth 30 ns/s). Attacks in our simulator are position/velocity spoofs whose effect on the reported clock is a simulator assumption; a low detection by type is a statement about our simulated clock, not about the paper's field results.
