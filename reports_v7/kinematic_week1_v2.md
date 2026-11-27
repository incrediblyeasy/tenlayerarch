# Kinematic estimator Week 1 (simulated)

Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md`, config `configs/kinematic_week1_amend1.json`. AUC = window-maximum residual, attacked against clean. Clean p95/p99 = window-maximum residual on clean sessions (m).

| grade | wind sigma | T_ref | platform | clean p50 / p95 / p99 | CT r10 / r20 median | CT AUC | CT AUC a<0.15 | CT AUC a>=0.15 | ramp AUC |
|---|---|---|---|---|---|---|---|---|---|
| consumer | 0.0 | 30.0 | multirotor_hover | 5.8 / 9.7 / 12.8 | 7.0 / 14.8 | 0.93 | 0.88 | 1.00 | 0.94 |
| consumer | 0.0 | 30.0 | multirotor_maneuver | 5.2 / 9.1 / 12.5 | 10.9 / 21.1 | 1.00 | 1.00 | 1.00 | 0.92 |
| consumer | 0.0 | 30.0 | fixed_wing | 5.1 / 10.0 / 13.5 | 8.8 / 17.8 | 0.90 | 0.71 | 1.00 | 0.87 |
| consumer | 0.0 | 30.0 | large_slow | 5.4 / 10.7 / 11.1 | 9.5 / 23.7 | 0.94 | 0.83 | 0.99 | 0.87 |
| consumer | 0.0 | 100.0 | multirotor_hover | 7.2 / 13.9 / 16.2 | 7.9 / 18.3 | 0.90 | 0.83 | 1.00 | 0.93 |
| consumer | 0.0 | 100.0 | multirotor_maneuver | 7.1 / 13.8 / 18.6 | 11.9 / 27.5 | 0.98 | 0.98 | 0.99 | 0.90 |
| consumer | 0.0 | 100.0 | fixed_wing | 7.2 / 14.6 / 21.2 | 10.9 / 24.0 | 0.89 | 0.70 | 0.99 | 0.85 |
| consumer | 0.0 | 100.0 | large_slow | 7.1 / 14.8 / 16.2 | 10.2 / 28.3 | 0.93 | 0.81 | 0.98 | 0.86 |
| consumer | 0.0 | None | multirotor_hover | 8.4 / 17.0 / 18.9 | 8.7 / 20.4 | 0.88 | 0.79 | 0.99 | 0.91 |
| consumer | 0.0 | None | multirotor_maneuver | 8.7 / 17.0 / 22.8 | 13.0 / 30.8 | 0.97 | 0.96 | 0.97 | 0.89 |
| consumer | 0.0 | None | fixed_wing | 8.4 / 17.5 / 27.2 | 11.0 / 26.9 | 0.88 | 0.69 | 0.99 | 0.84 |
| consumer | 0.0 | None | large_slow | 8.7 / 17.5 / 20.0 | 10.8 / 30.7 | 0.92 | 0.79 | 0.97 | 0.85 |
| consumer | 0.3 | 30.0 | multirotor_hover | 9.1 / 17.3 / 19.6 | 8.3 / 18.0 | 0.79 | 0.65 | 0.97 | 0.82 |
| consumer | 0.3 | 30.0 | multirotor_maneuver | 9.6 / 15.7 / 26.1 | 12.3 / 24.7 | 0.95 | 0.94 | 0.96 | 0.80 |
| consumer | 0.3 | 30.0 | fixed_wing | 9.3 / 15.9 / 16.8 | 10.8 / 20.4 | 0.84 | 0.62 | 0.95 | 0.81 |
| consumer | 0.3 | 30.0 | large_slow | 8.7 / 14.3 / 14.7 | 10.4 / 26.6 | 0.90 | 0.78 | 0.95 | 0.73 |
| consumer | 0.3 | 100.0 | multirotor_hover | 11.7 / 24.7 / 28.7 | 10.0 / 21.7 | 0.74 | 0.59 | 0.92 | 0.82 |
| consumer | 0.3 | 100.0 | multirotor_maneuver | 12.7 / 22.8 / 38.0 | 15.2 / 31.0 | 0.92 | 0.90 | 0.93 | 0.77 |
| consumer | 0.3 | 100.0 | fixed_wing | 11.7 / 22.8 / 25.5 | 13.0 / 26.4 | 0.83 | 0.63 | 0.95 | 0.79 |
| consumer | 0.3 | 100.0 | large_slow | 11.8 / 20.5 / 23.5 | 12.1 / 32.5 | 0.89 | 0.76 | 0.94 | 0.71 |
| consumer | 0.3 | None | multirotor_hover | 13.8 / 30.3 / 35.3 | 11.6 / 24.2 | 0.70 | 0.58 | 0.86 | 0.81 |
| consumer | 0.3 | None | multirotor_maneuver | 14.5 / 27.8 / 46.0 | 16.9 / 34.9 | 0.90 | 0.88 | 0.90 | 0.75 |
| consumer | 0.3 | None | fixed_wing | 14.0 / 28.8 / 32.3 | 14.2 / 30.7 | 0.81 | 0.62 | 0.92 | 0.77 |
| consumer | 0.3 | None | large_slow | 13.8 / 26.3 / 29.9 | 13.1 / 35.3 | 0.87 | 0.74 | 0.93 | 0.70 |
| consumer | 1.0 | 30.0 | multirotor_hover | 24.4 / 45.7 / 48.0 | 16.5 / 22.6 | 0.50 | 0.45 | 0.56 | 0.55 |
| consumer | 1.0 | 30.0 | multirotor_maneuver | 25.1 / 43.8 / 70.3 | 20.4 / 29.7 | 0.63 | 0.68 | 0.60 | 0.64 |
| consumer | 1.0 | 30.0 | fixed_wing | 20.6 / 42.8 / 48.5 | 17.9 / 25.2 | 0.67 | 0.53 | 0.75 | 0.65 |
| consumer | 1.0 | 30.0 | large_slow | 25.3 / 40.8 / 42.4 | 23.6 / 36.4 | 0.74 | 0.61 | 0.80 | 0.49 |
| consumer | 1.0 | 100.0 | multirotor_hover | 33.0 / 65.6 / 69.7 | 20.5 / 32.3 | 0.49 | 0.46 | 0.52 | 0.53 |
| consumer | 1.0 | 100.0 | multirotor_maneuver | 35.2 / 60.1 / 102.6 | 27.8 / 40.9 | 0.60 | 0.67 | 0.57 | 0.60 |
| consumer | 1.0 | 100.0 | fixed_wing | 26.6 / 59.0 / 74.1 | 25.6 / 35.1 | 0.65 | 0.51 | 0.73 | 0.63 |
| consumer | 1.0 | 100.0 | large_slow | 36.2 / 55.9 / 63.0 | 31.0 / 47.9 | 0.72 | 0.59 | 0.77 | 0.49 |
| consumer | 1.0 | None | multirotor_hover | 38.2 / 81.4 / 85.0 | 22.8 / 38.6 | 0.48 | 0.47 | 0.49 | 0.53 |
| consumer | 1.0 | None | multirotor_maneuver | 42.5 / 73.1 / 124.5 | 32.6 / 47.7 | 0.58 | 0.66 | 0.54 | 0.57 |
| consumer | 1.0 | None | fixed_wing | 30.1 / 69.2 / 92.4 | 31.5 / 42.9 | 0.63 | 0.49 | 0.71 | 0.63 |
| consumer | 1.0 | None | large_slow | 43.9 / 65.5 / 79.8 | 35.8 / 56.7 | 0.69 | 0.58 | 0.73 | 0.49 |
| tactical | 0.0 | 30.0 | multirotor_hover | 3.5 / 4.8 / 8.1 | 5.6 / 14.7 | 0.96 | 0.92 | 1.00 | 0.99 |
| tactical | 0.0 | 30.0 | multirotor_maneuver | 3.6 / 5.2 / 5.7 | 9.1 / 18.9 | 1.00 | 1.00 | 1.00 | 0.99 |
| tactical | 0.0 | 30.0 | fixed_wing | 3.8 / 6.1 / 6.6 | 7.2 / 17.4 | 0.94 | 0.83 | 1.00 | 0.99 |
| tactical | 0.0 | 30.0 | large_slow | 3.5 / 5.8 / 7.9 | 9.0 / 24.8 | 0.99 | 0.98 | 1.00 | 0.95 |
| tactical | 0.0 | 100.0 | multirotor_hover | 4.2 / 5.9 / 8.7 | 6.1 / 18.0 | 0.96 | 0.93 | 1.00 | 1.00 |
| tactical | 0.0 | 100.0 | multirotor_maneuver | 4.0 / 6.6 / 6.7 | 9.9 / 22.6 | 1.00 | 1.00 | 1.00 | 0.99 |
| tactical | 0.0 | 100.0 | fixed_wing | 4.9 / 7.5 / 8.4 | 8.6 / 20.3 | 0.92 | 0.78 | 1.00 | 1.00 |
| tactical | 0.0 | 100.0 | large_slow | 4.0 / 6.2 / 10.2 | 9.8 / 29.0 | 0.98 | 0.95 | 1.00 | 0.94 |
| tactical | 0.0 | None | multirotor_hover | 4.5 / 6.7 / 9.4 | 6.4 / 19.8 | 0.96 | 0.92 | 1.00 | 1.00 |
| tactical | 0.0 | None | multirotor_maneuver | 4.4 / 7.4 / 8.1 | 10.2 / 24.8 | 1.00 | 1.00 | 1.00 | 0.99 |
| tactical | 0.0 | None | fixed_wing | 5.7 / 9.1 / 9.5 | 8.3 / 21.4 | 0.91 | 0.73 | 1.00 | 1.00 |
| tactical | 0.0 | None | large_slow | 4.4 / 7.2 / 11.7 | 10.1 / 31.0 | 0.98 | 0.93 | 1.00 | 0.94 |
| tactical | 0.3 | 30.0 | multirotor_hover | 8.2 / 14.6 / 15.1 | 8.3 / 16.9 | 0.88 | 0.79 | 0.99 | 0.89 |
| tactical | 0.3 | 30.0 | multirotor_maneuver | 8.6 / 14.2 / 21.5 | 11.2 / 23.6 | 0.96 | 0.94 | 0.98 | 0.82 |
| tactical | 0.3 | 30.0 | fixed_wing | 7.2 / 13.3 / 15.6 | 9.4 / 19.0 | 0.88 | 0.70 | 0.97 | 0.83 |
| tactical | 0.3 | 30.0 | large_slow | 8.8 / 13.2 / 13.9 | 10.6 / 25.5 | 0.93 | 0.81 | 0.98 | 0.72 |
| tactical | 0.3 | 100.0 | multirotor_hover | 10.9 / 20.0 / 21.2 | 9.8 / 20.8 | 0.83 | 0.72 | 0.96 | 0.86 |
| tactical | 0.3 | 100.0 | multirotor_maneuver | 11.5 / 19.3 / 31.3 | 13.6 / 30.7 | 0.92 | 0.87 | 0.94 | 0.81 |
| tactical | 0.3 | 100.0 | fixed_wing | 10.3 / 18.7 / 23.5 | 12.8 / 24.2 | 0.86 | 0.66 | 0.97 | 0.81 |
| tactical | 0.3 | 100.0 | large_slow | 11.5 / 18.7 / 19.9 | 13.7 / 32.2 | 0.89 | 0.74 | 0.95 | 0.70 |
| tactical | 0.3 | None | multirotor_hover | 13.0 / 24.0 / 25.9 | 11.2 / 22.8 | 0.81 | 0.71 | 0.93 | 0.85 |
| tactical | 0.3 | None | multirotor_maneuver | 13.2 / 23.1 / 37.8 | 15.3 / 35.3 | 0.88 | 0.82 | 0.92 | 0.79 |
| tactical | 0.3 | None | fixed_wing | 12.1 / 22.1 / 29.6 | 14.0 / 27.4 | 0.85 | 0.65 | 0.95 | 0.79 |
| tactical | 0.3 | None | large_slow | 13.4 / 22.1 / 25.1 | 13.9 / 35.3 | 0.86 | 0.69 | 0.93 | 0.67 |
| tactical | 1.0 | 30.0 | multirotor_hover | 23.2 / 44.8 / 47.1 | 15.3 / 22.1 | 0.51 | 0.45 | 0.58 | 0.55 |
| tactical | 1.0 | 30.0 | multirotor_maneuver | 26.2 / 41.4 / 66.0 | 18.7 / 29.8 | 0.62 | 0.66 | 0.60 | 0.65 |
| tactical | 1.0 | 30.0 | fixed_wing | 22.4 / 43.3 / 47.8 | 17.2 / 25.7 | 0.67 | 0.53 | 0.75 | 0.65 |
| tactical | 1.0 | 30.0 | large_slow | 24.3 / 40.0 / 42.3 | 23.4 / 31.6 | 0.74 | 0.63 | 0.79 | 0.47 |
| tactical | 1.0 | 100.0 | multirotor_hover | 30.8 / 61.1 / 66.6 | 19.9 / 35.0 | 0.49 | 0.46 | 0.52 | 0.53 |
| tactical | 1.0 | 100.0 | multirotor_maneuver | 35.2 / 55.5 / 97.5 | 26.8 / 39.1 | 0.58 | 0.64 | 0.55 | 0.60 |
| tactical | 1.0 | 100.0 | fixed_wing | 29.7 / 60.2 / 72.9 | 24.7 / 35.5 | 0.64 | 0.49 | 0.72 | 0.64 |
| tactical | 1.0 | 100.0 | large_slow | 34.2 / 56.0 / 62.7 | 29.1 / 45.0 | 0.70 | 0.57 | 0.75 | 0.48 |
| tactical | 1.0 | None | multirotor_hover | 36.4 / 74.3 / 80.9 | 22.8 / 36.9 | 0.48 | 0.47 | 0.49 | 0.53 |
| tactical | 1.0 | None | multirotor_maneuver | 43.3 / 70.0 / 118.6 | 31.4 / 44.3 | 0.56 | 0.65 | 0.52 | 0.57 |
| tactical | 1.0 | None | fixed_wing | 33.3 / 70.6 / 90.9 | 28.4 / 42.8 | 0.63 | 0.48 | 0.71 | 0.64 |
| tactical | 1.0 | None | large_slow | 41.2 / 67.9 / 79.5 | 32.8 / 52.6 | 0.66 | 0.55 | 0.71 | 0.47 |

Rule (consumer, wind sigma 0.3, AUC >= 0.9 in >= 3 of 4 platforms for at least one T_ref): platforms passing by T_ref [(30.0, 2), (100.0, 1), (None, 0)]. **NOT MET**.

## Reading (written after the run)

- The rule was not met. Under the pre-registered conditions (consumer grade, wind sigma 0.3, `T_ref` 30 s) two of four platforms reach AUC 0.90 (maneuver 0.95, large_slow 0.90); hover is 0.79 and fixed wing 0.84. Run 1 (kinematic estimator without lag compensation) passed one platform; both runs count. Weeks 2-5 are not started.
- Even with the command known exactly (wind sigma 0) the clean window-maximum residual is 9-10 m (95th percentile): the kinematic estimator starts from the GPS position and GPS error itself is several metres. A consistent takeover with acceleration below 0.15 m/s^2 moves the fix only a few metres in the first 20 s, so it cannot be separated in that window (AUC 0.62-0.88 at sigma 0 to 0.3); at 0.15 and above it can (0.92-1.00 at sigma 0.3 for hover, maneuver and large_slow, 0.95 for fixed wing).
- At wind sigma 1.0 the kinematic estimator does not separate anything (AUC 0.49-0.80): the clean residual is 40-65 m.
- IMU grade made no difference (the tabulated tactical rows equal the consumer rows) because the commanded velocity dominates the kinematic estimator; this is a different mechanism from the drift-corrected residual of step 1.
- The proposal's expected consistent-takeover gain therefore depends on the disturbance level, which is assumed here and unmeasured. It is not supported at wind sigma 1.0 and is partial at 0.3. A longer window (the rule used 20 s) was not tested; testing it would be a new pre-registered run.
