# CODE_FIX_PLAN step 2: bounded position error (simulated)

Config `configs/b3_mitigation.json` (commit fdce1ec) was committed before any mitigation result. Code `ten_layer_detector/mitigation.py`, runner `v7_b3.py`, results `results/b3_mitigation.json`. Data: the paired worlds of step 1 (`b1_<grade>_*`, hashes in DATASETS.md). Position error is measured against the session's unspoofed paired session (the same seed generated as clean), which includes about 1 m of ordinary receiver noise.

## Calibrated parameters (clean calibration sessions only)

Both IMU grades calibrate to the same cap: **L = 5 m, T = 5 s, R = 10 s**, the tightest limit in the grid that keeps holds on clean calibration sessions at or below 0.5 per hour (consumer: 3 events in 11.1 clean hours; tactical: 1 event). Tighter limits (L = 5 m with T = 1 or 2 s) give 1.5 to 2.3 holds per hour on clean data and were excluded by the rule. Clean holds on the 41.7-hour hold-out: 0.38 per hour (consumer) and 0.24 per hour (tactical); per airframe at most 0.58 and 0.29.

## Maximum position error after onset (metres): median and 95th percentile, 240 attacked sessions per type

| Attack type | No cap, median / p95 | Cap, consumer IMU, median / p95 | Cap, tactical IMU, median / p95 | Never held (consumer / tactical) |
|---|---|---|---|---|
| static | 228.8 / 1000.9 | 168.1 / 301.3 | 164.4 / 293.5 | 0 / 0 |
| step | 53.0 / 96.1 | 65.8 / 125.8 | 52.8 / 96.1 | 0 / 0 |
| ramp | 37.5 / 70.6 | 19.7 / 123.7 | 11.8 / 16.3 | 22 / 21 |
| step_then_ramp | 34.9 / 54.2 | 33.8 / 145.2 | 18.5 / 28.9 | 1 / 2 |
| ramp_then_step | 34.3 / 54.4 | 37.8 / 74.0 | 31.0 / 53.1 | 0 / 0 |
| consistent_takeover | 46.9 / 107.5 | 47.0 / 108.9 | 47.0 / 108.9 | 237 / 237 |
| dynamic_takeover | 79.1 / 259.8 | 90.7 / 385.0 | 87.3 / 329.8 | 148 / 154 |

## Acceptance rule

The pre-registered criterion is a reduction of at least 50% in the 95th-percentile maximum position error for **consistent takeover**, with at most 1 hold per hour per airframe on clean data. The reduction is **-1.2%** (107.5 m without the cap, 108.9 m with it) for both grades, so **the cap is not accepted**. The clean-hold part is met (at most 0.58 per hour per airframe). By the plan no fresh test set is generated.

## What the numbers show

1. **A consistent takeover is invisible to this cap.** It is held in only 3 of 240 sessions (237 never), because its position and velocity drift together and slowly: the filter's once-per-second GNSS correction absorbs it and the innovation never exceeds 5 m for 5 seconds. This is a limit of the design: a filter that is corrected by the GNSS cannot be an independent reference for an attack that stays consistent with it.
2. **The IMU grade matters for slow ramps, not for consistent takeover.** With the tactical IMU the cap cuts the ramp 95th-percentile error from 70.6 m to 16.3 m (77%) and the step-then-ramp error from 54.2 m to 28.9 m (47%). With the consumer IMU the same cap makes ramps worse (123.7 m), because the coasting inertial estimate drifts further than the attack. This was not the pre-registered criterion, so it is an observation and not a result.
3. **Abrupt attacks keep their first seconds.** The output follows the spoofed fix for T = 5 s before the hold, so the maximum error after a step stays at the step size (step p95 96.1 m in the tactical world; worse with the consumer IMU, 125.8 m, because the coasting estimate then drifts).
4. **Dynamic takeover gets worse with the cap** (95th percentile 259.8 m uncapped, 385.0 m consumer and 329.8 m tactical): the cap is never triggered in 148 (consumer) and 154 (tactical) of 240 sessions. Where it is triggered, one possible reason (a hypothesis, not tested) is that the inertial estimate coasts away from a vehicle that the spoofer is following. This needs a closer look before any claim.
5. Static offsets are large by construction (up to 1000 m); the cap reduces their median error (228.8 m to 164-168 m), but a 5-second exposure at that size dominates.

## Limits

The reference is the paired unspoofed session's GNSS track, which carries receiver noise. The error is horizontal only. The filter is the same one used for the Xie baseline, with its assumed noise values. A cap that is independent of the GNSS correction (for example a barometer and IMU-only height hold, or a longer coasting memory) was not tried and would need its own plan.
