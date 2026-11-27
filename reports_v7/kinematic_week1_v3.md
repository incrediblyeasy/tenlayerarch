# Kinematic estimator Week 1 (simulated)

Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md`, config `configs/kinematic_week1_amend2.json`. AUC = window-maximum residual, attacked against clean. Clean p95/p99 = window-maximum residual on clean sessions (m).

| grade | wind sigma | T_ref | platform | clean p50 / p95 / p99 | CT r10 / r20 median | CT AUC | CT AUC a<0.15 | CT AUC a>=0.15 | ramp AUC |
|---|---|---|---|---|---|---|---|---|---|
| consumer | 0.0 | 30.0 | multirotor_hover | 3.1 / 8.4 / 11.3 | 4.8 / 12.9 | 0.94 | 0.87 | 1.00 | 0.95 |
| consumer | 0.0 | 30.0 | multirotor_maneuver | 2.3 / 4.4 / 5.6 | 5.5 / 20.3 | 0.99 | 0.97 | 1.00 | 0.96 |
| consumer | 0.0 | 30.0 | fixed_wing | 2.8 / 4.8 / 5.4 | 4.8 / 19.3 | 0.98 | 0.88 | 1.00 | 0.91 |
| consumer | 0.0 | 30.0 | large_slow | 2.9 / 5.8 / 6.8 | 3.3 / 16.1 | 0.97 | 0.93 | 1.00 | 0.89 |
| consumer | 0.0 | 100.0 | multirotor_hover | 5.5 / 14.0 / 15.1 | 6.2 / 17.0 | 0.92 | 0.83 | 1.00 | 0.93 |
| consumer | 0.0 | 100.0 | multirotor_maneuver | 3.5 / 6.4 / 8.4 | 6.3 / 24.6 | 0.99 | 0.97 | 1.00 | 0.96 |
| consumer | 0.0 | 100.0 | fixed_wing | 4.3 / 6.7 / 9.0 | 5.2 / 23.0 | 0.97 | 0.84 | 1.00 | 0.89 |
| consumer | 0.0 | 100.0 | large_slow | 4.5 / 7.9 / 11.2 | 4.1 / 19.3 | 0.95 | 0.91 | 1.00 | 0.87 |
| consumer | 0.0 | None | multirotor_hover | 6.9 / 14.7 / 19.9 | 7.0 / 20.2 | 0.91 | 0.80 | 1.00 | 0.89 |
| consumer | 0.0 | None | multirotor_maneuver | 4.8 / 7.9 / 10.8 | 6.8 / 26.5 | 0.98 | 0.93 | 1.00 | 0.96 |
| consumer | 0.0 | None | fixed_wing | 5.1 / 9.3 / 11.6 | 5.9 / 24.5 | 0.96 | 0.82 | 1.00 | 0.88 |
| consumer | 0.0 | None | large_slow | 5.5 / 10.4 / 14.2 | 4.6 / 20.9 | 0.94 | 0.88 | 1.00 | 0.87 |
| consumer | 0.3 | 30.0 | multirotor_hover | 5.9 / 11.6 / 15.9 | 6.0 / 13.3 | 0.83 | 0.64 | 0.99 | 0.88 |
| consumer | 0.3 | 30.0 | multirotor_maneuver | 5.5 / 10.0 / 13.3 | 6.8 / 22.9 | 0.91 | 0.73 | 0.99 | 0.84 |
| consumer | 0.3 | 30.0 | fixed_wing | 5.8 / 12.3 / 13.4 | 5.1 / 21.5 | 0.91 | 0.59 | 0.99 | 0.80 |
| consumer | 0.3 | 30.0 | large_slow | 3.5 / 11.4 / 12.5 | 3.4 / 15.8 | 0.90 | 0.83 | 0.97 | 0.89 |
| consumer | 0.3 | 100.0 | multirotor_hover | 8.6 / 16.4 / 21.3 | 8.3 / 16.5 | 0.81 | 0.61 | 0.98 | 0.85 |
| consumer | 0.3 | 100.0 | multirotor_maneuver | 7.2 / 14.5 / 23.6 | 8.0 / 27.3 | 0.88 | 0.70 | 0.96 | 0.83 |
| consumer | 0.3 | 100.0 | fixed_wing | 8.6 / 17.3 / 21.2 | 6.4 / 24.6 | 0.89 | 0.62 | 0.96 | 0.73 |
| consumer | 0.3 | 100.0 | large_slow | 5.6 / 18.1 / 18.9 | 3.1 / 18.4 | 0.82 | 0.73 | 0.92 | 0.85 |
| consumer | 0.3 | None | multirotor_hover | 10.7 / 19.6 / 26.1 | 9.5 / 19.3 | 0.80 | 0.61 | 0.96 | 0.82 |
| consumer | 0.3 | None | multirotor_maneuver | 8.8 / 19.9 / 30.8 | 8.7 / 30.4 | 0.88 | 0.70 | 0.96 | 0.80 |
| consumer | 0.3 | None | fixed_wing | 10.4 / 21.0 / 26.5 | 7.4 / 26.3 | 0.86 | 0.62 | 0.93 | 0.68 |
| consumer | 0.3 | None | large_slow | 7.9 / 22.5 / 23.4 | 2.9 / 20.1 | 0.78 | 0.70 | 0.86 | 0.82 |
| consumer | 1.0 | 30.0 | multirotor_hover | 14.9 / 32.0 / 37.7 | 12.4 / 21.4 | 0.67 | 0.53 | 0.78 | 0.65 |
| consumer | 1.0 | 30.0 | multirotor_maneuver | 14.7 / 31.7 / 40.8 | 15.1 / 26.4 | 0.73 | 0.57 | 0.79 | 0.53 |
| consumer | 1.0 | 30.0 | fixed_wing | 17.1 / 34.7 / 43.9 | 9.6 / 22.7 | 0.64 | 0.51 | 0.67 | 0.56 |
| consumer | 1.0 | 30.0 | large_slow | 13.7 / 28.3 / 35.5 | 10.4 / 16.4 | 0.67 | 0.69 | 0.65 | 0.60 |
| consumer | 1.0 | 100.0 | multirotor_hover | 21.2 / 46.5 / 55.3 | 20.6 / 29.9 | 0.68 | 0.57 | 0.76 | 0.68 |
| consumer | 1.0 | 100.0 | multirotor_maneuver | 21.2 / 43.9 / 67.4 | 17.0 / 36.3 | 0.71 | 0.58 | 0.77 | 0.54 |
| consumer | 1.0 | 100.0 | fixed_wing | 24.3 / 55.5 / 68.2 | 16.3 / 26.5 | 0.56 | 0.50 | 0.58 | 0.54 |
| consumer | 1.0 | 100.0 | large_slow | 20.3 / 46.3 / 53.9 | 14.6 / 26.4 | 0.57 | 0.60 | 0.54 | 0.55 |
| consumer | 1.0 | None | multirotor_hover | 25.0 / 57.0 / 69.4 | 27.0 / 35.6 | 0.66 | 0.57 | 0.74 | 0.70 |
| consumer | 1.0 | None | multirotor_maneuver | 25.0 / 55.4 / 85.4 | 17.8 / 41.4 | 0.69 | 0.58 | 0.74 | 0.53 |
| consumer | 1.0 | None | fixed_wing | 30.6 / 68.2 / 85.4 | 19.9 / 31.8 | 0.54 | 0.47 | 0.55 | 0.52 |
| consumer | 1.0 | None | large_slow | 24.1 / 60.4 / 68.4 | 16.6 / 28.5 | 0.54 | 0.56 | 0.51 | 0.54 |
| tactical | 0.0 | 30.0 | multirotor_hover | 1.3 / 3.7 / 9.2 | 3.7 / 13.0 | 0.99 | 0.97 | 1.00 | 0.97 |
| tactical | 0.0 | 30.0 | multirotor_maneuver | 1.1 / 2.6 / 2.8 | 5.1 / 22.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | 30.0 | fixed_wing | 1.1 / 3.1 / 3.2 | 4.3 / 20.5 | 1.00 | 0.98 | 1.00 | 0.94 |
| tactical | 0.0 | 30.0 | large_slow | 1.4 / 3.0 / 5.0 | 3.3 / 15.8 | 0.99 | 0.99 | 1.00 | 0.99 |
| tactical | 0.0 | 100.0 | multirotor_hover | 1.4 / 4.7 / 10.1 | 4.0 / 15.7 | 0.99 | 0.98 | 1.00 | 0.96 |
| tactical | 0.0 | 100.0 | multirotor_maneuver | 1.4 / 3.4 / 3.9 | 5.6 / 25.3 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | 100.0 | fixed_wing | 1.5 / 4.1 / 4.6 | 5.3 / 23.9 | 0.99 | 0.96 | 1.00 | 0.93 |
| tactical | 0.0 | 100.0 | large_slow | 1.8 / 4.0 / 5.8 | 3.5 / 18.4 | 0.97 | 0.94 | 1.00 | 0.99 |
| tactical | 0.0 | None | multirotor_hover | 1.9 / 5.4 / 10.6 | 4.5 / 17.0 | 0.99 | 0.98 | 1.00 | 0.96 |
| tactical | 0.0 | None | multirotor_maneuver | 1.8 / 4.2 / 4.9 | 5.7 / 26.8 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | None | fixed_wing | 1.8 / 4.5 / 5.6 | 5.5 / 25.7 | 0.99 | 0.94 | 1.00 | 0.93 |
| tactical | 0.0 | None | large_slow | 2.0 / 4.7 / 6.2 | 3.5 / 19.6 | 0.97 | 0.94 | 1.00 | 0.98 |
| tactical | 0.3 | 30.0 | multirotor_hover | 4.8 / 11.4 / 13.8 | 5.9 / 13.7 | 0.85 | 0.71 | 0.98 | 0.91 |
| tactical | 0.3 | 30.0 | multirotor_maneuver | 4.5 / 9.5 / 10.1 | 7.3 / 23.9 | 0.95 | 0.82 | 1.00 | 0.87 |
| tactical | 0.3 | 30.0 | fixed_wing | 4.9 / 10.3 / 12.3 | 3.8 / 20.0 | 0.94 | 0.68 | 1.00 | 0.82 |
| tactical | 0.3 | 30.0 | large_slow | 4.3 / 8.8 / 10.3 | 4.2 / 14.5 | 0.95 | 0.91 | 0.99 | 0.90 |
| tactical | 0.3 | 100.0 | multirotor_hover | 6.7 / 15.3 / 17.3 | 7.4 / 15.7 | 0.81 | 0.66 | 0.94 | 0.89 |
| tactical | 0.3 | 100.0 | multirotor_maneuver | 6.4 / 13.9 / 17.0 | 8.2 / 29.2 | 0.93 | 0.78 | 0.99 | 0.86 |
| tactical | 0.3 | 100.0 | fixed_wing | 6.7 / 15.5 / 19.5 | 5.0 / 23.3 | 0.92 | 0.68 | 0.97 | 0.75 |
| tactical | 0.3 | 100.0 | large_slow | 6.7 / 13.9 / 15.5 | 4.5 / 17.9 | 0.87 | 0.78 | 0.96 | 0.87 |
| tactical | 0.3 | None | multirotor_hover | 8.7 / 17.5 / 19.9 | 8.7 / 18.0 | 0.81 | 0.65 | 0.93 | 0.87 |
| tactical | 0.3 | None | multirotor_maneuver | 7.8 / 17.1 / 22.0 | 8.4 / 31.5 | 0.92 | 0.76 | 0.98 | 0.84 |
| tactical | 0.3 | None | fixed_wing | 8.7 / 19.2 / 24.5 | 5.3 / 25.0 | 0.89 | 0.68 | 0.94 | 0.70 |
| tactical | 0.3 | None | large_slow | 8.6 / 18.5 / 19.7 | 5.1 / 19.7 | 0.82 | 0.72 | 0.92 | 0.82 |
| tactical | 1.0 | 30.0 | multirotor_hover | 15.9 / 32.6 / 36.6 | 11.9 / 22.1 | 0.65 | 0.50 | 0.78 | 0.64 |
| tactical | 1.0 | 30.0 | multirotor_maneuver | 14.6 / 31.4 / 37.4 | 14.9 / 26.7 | 0.75 | 0.59 | 0.82 | 0.53 |
| tactical | 1.0 | 30.0 | fixed_wing | 16.6 / 35.6 / 43.5 | 10.0 / 20.9 | 0.60 | 0.49 | 0.63 | 0.56 |
| tactical | 1.0 | 30.0 | large_slow | 12.9 / 25.1 / 36.2 | 9.0 / 17.4 | 0.68 | 0.68 | 0.67 | 0.59 |
| tactical | 1.0 | 100.0 | multirotor_hover | 23.5 / 46.6 / 52.7 | 20.1 / 31.8 | 0.65 | 0.53 | 0.75 | 0.67 |
| tactical | 1.0 | 100.0 | multirotor_maneuver | 20.7 / 43.2 / 61.0 | 17.7 / 36.9 | 0.74 | 0.60 | 0.80 | 0.51 |
| tactical | 1.0 | 100.0 | fixed_wing | 24.7 / 51.6 / 67.9 | 15.5 / 28.2 | 0.57 | 0.50 | 0.58 | 0.53 |
| tactical | 1.0 | 100.0 | large_slow | 20.7 / 43.5 / 55.0 | 12.0 / 27.9 | 0.58 | 0.59 | 0.56 | 0.54 |
| tactical | 1.0 | None | multirotor_hover | 29.0 / 58.6 / 65.4 | 26.5 / 37.1 | 0.65 | 0.55 | 0.73 | 0.68 |
| tactical | 1.0 | None | multirotor_maneuver | 25.1 / 53.0 / 76.9 | 19.4 / 41.6 | 0.70 | 0.58 | 0.76 | 0.50 |
| tactical | 1.0 | None | fixed_wing | 32.1 / 64.3 / 84.7 | 19.2 / 31.7 | 0.55 | 0.49 | 0.56 | 0.51 |
| tactical | 1.0 | None | large_slow | 26.2 / 61.4 / 68.2 | 14.0 / 30.2 | 0.55 | 0.57 | 0.54 | 0.52 |

Rule (consumer, wind sigma 0.3, AUC >= 0.9 in >= 3 of 4 platforms for at least one T_ref): platforms passing by T_ref [(30.0, 3), (100.0, 0), (None, 0)]. **MET**.

## Reading (written after the run)

- Rule **met**, narrowly and on the third look at the same question (runs 1 and 2 failed; amendment 2 changed only the statistic, on fresh seeds): consumer grade, wind sigma 0.3, `T_ref` 30 s, consistent-takeover AUC maneuver 0.912, fixed wing 0.912, large_slow 0.904 (threshold 0.90), hover 0.83. `T_ref` 100 s and no anchor do not pass.
- Still not solved: takeovers below 0.15 m/s^2 (AUC 0.59-0.83 at sigma 0.3); wind sigma 1.0 (AUC 0.54-0.73, nothing passes); hover. The gain depends on the assumed disturbance level (unmeasured) and on a 30 s slow anchor.
- The baseline is the residual's mean over 5-15 s, so a session whose attack starts before 15 s would corrupt it; onsets in this simulator are 15-35 s.
- This is a Week 1 feasibility result in a simulator with an assumed command model, not a detection rate. Week 2 (CUSUM gate, false-alarm and skip-rate checks) needs its own pre-registration.
