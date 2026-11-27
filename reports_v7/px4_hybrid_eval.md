# PX4 ULog hybrid sessions: frozen-model evaluation (simulation-derived model, synthetic attacks)

Plan `configs/px4_hybrid_eval_plan.json`. Model: tuned stack (`configs/locked_stack.json`), trained and calibrated on simulated sessions only; no refit or recalibration on PX4 data.

**Provenance caveats.** Only one segment (`2eb639d6`, 77 s) has real GPS, so the real-flight slice is a proof of concept, not a statistical benchmark. The other segments come from autopilot simulation (SITL and HITL/SIH), so their IMU, barometer and commands are simulated too. Attacks are injected. Ten of 26 features have no input in PX4 logs and are set to 0. Multi-hour real-hardware evaluation is scoped to Cube Orange DataFlash recordings.

Threshold 0.880, persistence k = 4; cells filled for NaN in the remaining features: 0.

## real_gps (29 sessions, 1 clean segments, 0.02 clean h)

False alarms: 0 events, 0.00/h, 95% Poisson upper bound 198.21/h. Row PR-AUC 0.943.

| attacks | n | detection (95% Wilson) | precision | F1 | delay median (s) | delay p90 (s) |
|---|---|---|---|---|---|---|
| all | 28 | 0.89 (0.73-0.96) | 1.00 | 0.94 | 12.9 | 15.9 |
| consistent_takeover | 20 | 0.85 (0.64-0.95) | 1.00 | 0.92 | 13.2 | 17.6 |
| ramp | 4 | 1.00 (0.51-1.00) | 1.00 | 1.00 | 12.1 | 13.1 |
| step | 4 | 1.00 (0.51-1.00) | 1.00 | 1.00 | 1.6 | 2.2 |
| consistent takeover < 0.15 m/s^2 | 8 | 0.62 (0.31-0.86) | 1.00 | 0.77 | 13.3 | 16.3 |
| consistent takeover >= 0.15 m/s^2 | 12 | 1.00 (0.76-1.00) | 1.00 | 1.00 | 12.9 | 16.8 |

## simulated_gps_all (696 sessions, 24 clean segments, 1.91 clean h)

False alarms: 44 events, 23.00/h, 95% Poisson upper bound 30.87/h. Row PR-AUC 0.935.

| attacks | n | detection (95% Wilson) | precision | F1 | delay median (s) | delay p90 (s) |
|---|---|---|---|---|---|---|
| all | 672 | 0.80 (0.77-0.83) | 0.92 | 0.86 | 13.1 | 68.0 |
| consistent_takeover | 480 | 0.79 (0.75-0.82) | 0.90 | 0.84 | 14.8 | 86.3 |
| ramp | 96 | 0.79 (0.70-0.86) | 0.63 | 0.70 | 9.3 | 33.8 |
| step | 96 | 0.86 (0.78-0.92) | 0.65 | 0.74 | 1.1 | 2.0 |
| consistent takeover < 0.15 m/s^2 | 192 | 0.55 (0.48-0.62) | 0.70 | 0.62 | 37.9 | 122.5 |
| consistent takeover >= 0.15 m/s^2 | 288 | 0.94 (0.91-0.97) | 0.86 | 0.90 | 13.4 | 31.5 |

## simulated_gps_convergent (580 sessions, 20 clean segments, 1.55 clean h)

False alarms: 1 events, 0.65/h, 95% Poisson upper bound 3.59/h. Row PR-AUC 0.980.

| attacks | n | detection (95% Wilson) | precision | F1 | delay median (s) | delay p90 (s) |
|---|---|---|---|---|---|---|
| all | 560 | 0.84 (0.81-0.87) | 1.00 | 0.91 | 12.7 | 37.7 |
| consistent_takeover | 400 | 0.81 (0.76-0.84) | 1.00 | 0.89 | 14.3 | 44.9 |
| ramp | 80 | 0.90 (0.81-0.95) | 0.99 | 0.94 | 9.4 | 34.2 |
| step | 80 | 0.99 (0.93-1.00) | 0.99 | 0.99 | 1.1 | 2.0 |
| consistent takeover < 0.15 m/s^2 | 160 | 0.54 (0.47-0.62) | 0.99 | 0.70 | 34.5 | 111.1 |
| consistent takeover >= 0.15 m/s^2 | 240 | 0.98 (0.95-0.99) | 1.00 | 0.99 | 12.9 | 16.6 |

