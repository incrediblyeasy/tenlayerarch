# Kinematic estimator Week 1 (simulated)

Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md`, config `configs/kinematic_week1_plan.json`. AUC = window-maximum residual, attacked against clean. Clean p95/p99 = window-maximum residual on clean sessions (m).

| grade | wind sigma | T_ref | platform | clean p50 / p95 / p99 | CT r10 / r20 median | CT AUC | CT AUC a<0.15 | CT AUC a>=0.15 | ramp AUC |
|---|---|---|---|---|---|---|---|---|---|
| consumer | 0.0 | 30.0 | multirotor_hover | 3.2 / 4.9 / 5.2 | 9.6 / 19.8 | 1.00 | 1.00 | 1.00 | 1.00 |
| consumer | 0.0 | 30.0 | multirotor_maneuver | 5.3 / 9.9 / 16.7 | 8.9 / 16.2 | 0.97 | 0.95 | 1.00 | 0.92 |
| consumer | 0.0 | 30.0 | fixed_wing | 18.1 / 31.5 / 33.8 | 15.9 / 23.9 | 0.76 | 0.75 | 0.76 | 0.56 |
| consumer | 0.0 | 30.0 | large_slow | 4.3 / 8.1 / 8.5 | 9.4 / 25.4 | 0.97 | 0.87 | 1.00 | 0.97 |
| consumer | 0.0 | 100.0 | multirotor_hover | 3.8 / 5.8 / 5.9 | 10.1 / 23.4 | 1.00 | 1.00 | 1.00 | 1.00 |
| consumer | 0.0 | 100.0 | multirotor_maneuver | 6.2 / 13.2 / 18.5 | 9.2 / 19.5 | 0.97 | 0.93 | 1.00 | 0.92 |
| consumer | 0.0 | 100.0 | fixed_wing | 24.7 / 41.6 / 43.8 | 22.1 / 32.1 | 0.79 | 0.78 | 0.79 | 0.53 |
| consumer | 0.0 | 100.0 | large_slow | 5.0 / 10.6 / 11.2 | 10.4 / 29.4 | 0.97 | 0.84 | 1.00 | 0.96 |
| consumer | 0.0 | None | multirotor_hover | 4.3 / 6.7 / 6.7 | 10.6 / 25.6 | 1.00 | 1.00 | 1.00 | 1.00 |
| consumer | 0.0 | None | multirotor_maneuver | 6.9 / 16.0 / 19.8 | 9.2 / 21.2 | 0.96 | 0.91 | 1.00 | 0.91 |
| consumer | 0.0 | None | fixed_wing | 28.0 / 48.3 / 50.1 | 26.8 / 37.9 | 0.80 | 0.80 | 0.80 | 0.53 |
| consumer | 0.0 | None | large_slow | 5.5 / 11.7 / 13.0 | 11.5 / 31.6 | 0.96 | 0.80 | 1.00 | 0.95 |
| consumer | 0.3 | 30.0 | multirotor_hover | 8.1 / 15.0 / 18.5 | 7.3 / 16.4 | 0.86 | 0.76 | 0.94 | 0.88 |
| consumer | 0.3 | 30.0 | multirotor_maneuver | 9.0 / 15.8 / 21.2 | 10.6 / 15.8 | 0.86 | 0.72 | 0.97 | 0.88 |
| consumer | 0.3 | 30.0 | fixed_wing | 19.3 / 35.1 / 41.8 | 19.5 / 25.6 | 0.75 | 0.69 | 0.78 | 0.59 |
| consumer | 0.3 | 30.0 | large_slow | 8.8 / 16.6 / 18.2 | 9.9 / 25.5 | 0.94 | 0.74 | 0.99 | 0.85 |
| consumer | 0.3 | 100.0 | multirotor_hover | 10.2 / 22.5 / 27.2 | 8.9 / 18.6 | 0.82 | 0.67 | 0.91 | 0.83 |
| consumer | 0.3 | 100.0 | multirotor_maneuver | 12.1 / 20.2 / 24.4 | 13.4 / 19.3 | 0.81 | 0.65 | 0.94 | 0.85 |
| consumer | 0.3 | 100.0 | fixed_wing | 23.8 / 45.8 / 52.0 | 25.9 / 36.4 | 0.75 | 0.71 | 0.77 | 0.58 |
| consumer | 0.3 | 100.0 | large_slow | 11.0 / 23.0 / 25.1 | 11.0 / 30.9 | 0.92 | 0.71 | 0.97 | 0.82 |
| consumer | 0.3 | None | multirotor_hover | 12.0 / 28.0 / 33.3 | 9.8 / 19.6 | 0.79 | 0.64 | 0.89 | 0.80 |
| consumer | 0.3 | None | multirotor_maneuver | 14.3 / 23.8 / 27.0 | 14.8 / 22.1 | 0.78 | 0.62 | 0.91 | 0.84 |
| consumer | 0.3 | None | fixed_wing | 28.0 / 52.8 / 58.9 | 30.2 / 43.5 | 0.75 | 0.72 | 0.77 | 0.57 |
| consumer | 0.3 | None | large_slow | 13.0 / 27.0 / 30.4 | 12.3 / 34.1 | 0.90 | 0.69 | 0.95 | 0.79 |
| consumer | 1.0 | 30.0 | multirotor_hover | 24.5 / 49.0 / 54.3 | 19.7 / 21.5 | 0.54 | 0.33 | 0.68 | 0.48 |
| consumer | 1.0 | 30.0 | multirotor_maneuver | 24.2 / 40.8 / 48.3 | 21.4 / 29.4 | 0.68 | 0.55 | 0.79 | 0.66 |
| consumer | 1.0 | 30.0 | fixed_wing | 26.9 / 56.3 / 70.4 | 29.9 / 32.1 | 0.73 | 0.65 | 0.76 | 0.58 |
| consumer | 1.0 | 30.0 | large_slow | 22.5 / 49.4 / 57.4 | 16.7 / 28.1 | 0.62 | 0.57 | 0.64 | 0.63 |
| consumer | 1.0 | 100.0 | multirotor_hover | 33.4 / 73.6 / 85.1 | 28.5 / 28.2 | 0.55 | 0.36 | 0.67 | 0.43 |
| consumer | 1.0 | 100.0 | multirotor_maneuver | 31.6 / 54.9 / 67.5 | 31.5 / 38.7 | 0.69 | 0.57 | 0.79 | 0.69 |
| consumer | 1.0 | 100.0 | fixed_wing | 35.1 / 75.0 / 93.6 | 41.8 / 47.3 | 0.69 | 0.64 | 0.72 | 0.57 |
| consumer | 1.0 | 100.0 | large_slow | 30.6 / 68.5 / 85.0 | 24.8 / 36.8 | 0.60 | 0.60 | 0.60 | 0.61 |
| consumer | 1.0 | None | multirotor_hover | 40.4 / 91.3 / 106.6 | 33.0 / 34.9 | 0.54 | 0.36 | 0.66 | 0.40 |
| consumer | 1.0 | None | multirotor_maneuver | 36.9 / 67.0 / 81.7 | 37.7 / 42.1 | 0.67 | 0.57 | 0.75 | 0.69 |
| consumer | 1.0 | None | fixed_wing | 43.4 / 90.0 / 108.0 | 46.6 / 54.5 | 0.66 | 0.63 | 0.67 | 0.55 |
| consumer | 1.0 | None | large_slow | 35.8 / 80.3 / 107.7 | 29.5 / 43.3 | 0.58 | 0.57 | 0.58 | 0.59 |
| tactical | 0.0 | 30.0 | multirotor_hover | 3.2 / 4.9 / 5.2 | 9.6 / 19.8 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | 30.0 | multirotor_maneuver | 5.3 / 9.9 / 16.7 | 8.9 / 16.2 | 0.97 | 0.95 | 1.00 | 0.92 |
| tactical | 0.0 | 30.0 | fixed_wing | 18.1 / 31.5 / 33.8 | 15.9 / 23.9 | 0.76 | 0.75 | 0.76 | 0.56 |
| tactical | 0.0 | 30.0 | large_slow | 4.3 / 8.1 / 8.5 | 9.4 / 25.4 | 0.97 | 0.87 | 1.00 | 0.97 |
| tactical | 0.0 | 100.0 | multirotor_hover | 3.8 / 5.8 / 5.9 | 10.1 / 23.4 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | 100.0 | multirotor_maneuver | 6.2 / 13.2 / 18.5 | 9.2 / 19.5 | 0.97 | 0.93 | 1.00 | 0.92 |
| tactical | 0.0 | 100.0 | fixed_wing | 24.7 / 41.6 / 43.8 | 22.1 / 32.1 | 0.79 | 0.78 | 0.79 | 0.53 |
| tactical | 0.0 | 100.0 | large_slow | 5.0 / 10.6 / 11.2 | 10.4 / 29.4 | 0.97 | 0.84 | 1.00 | 0.96 |
| tactical | 0.0 | None | multirotor_hover | 4.3 / 6.7 / 6.7 | 10.6 / 25.6 | 1.00 | 1.00 | 1.00 | 1.00 |
| tactical | 0.0 | None | multirotor_maneuver | 6.9 / 16.0 / 19.8 | 9.2 / 21.2 | 0.96 | 0.91 | 1.00 | 0.91 |
| tactical | 0.0 | None | fixed_wing | 28.0 / 48.3 / 50.1 | 26.8 / 37.9 | 0.80 | 0.80 | 0.80 | 0.53 |
| tactical | 0.0 | None | large_slow | 5.5 / 11.7 / 13.0 | 11.5 / 31.6 | 0.96 | 0.80 | 1.00 | 0.95 |
| tactical | 0.3 | 30.0 | multirotor_hover | 8.1 / 15.0 / 18.5 | 7.3 / 16.4 | 0.86 | 0.76 | 0.94 | 0.88 |
| tactical | 0.3 | 30.0 | multirotor_maneuver | 9.0 / 15.8 / 21.2 | 10.6 / 15.8 | 0.86 | 0.72 | 0.97 | 0.88 |
| tactical | 0.3 | 30.0 | fixed_wing | 19.3 / 35.1 / 41.8 | 19.5 / 25.6 | 0.75 | 0.69 | 0.78 | 0.59 |
| tactical | 0.3 | 30.0 | large_slow | 8.8 / 16.6 / 18.2 | 9.9 / 25.5 | 0.94 | 0.74 | 0.99 | 0.85 |
| tactical | 0.3 | 100.0 | multirotor_hover | 10.2 / 22.5 / 27.2 | 8.9 / 18.6 | 0.82 | 0.67 | 0.91 | 0.83 |
| tactical | 0.3 | 100.0 | multirotor_maneuver | 12.1 / 20.2 / 24.4 | 13.4 / 19.3 | 0.81 | 0.65 | 0.94 | 0.85 |
| tactical | 0.3 | 100.0 | fixed_wing | 23.8 / 45.8 / 52.0 | 25.9 / 36.4 | 0.75 | 0.71 | 0.77 | 0.58 |
| tactical | 0.3 | 100.0 | large_slow | 11.0 / 23.0 / 25.1 | 11.0 / 30.9 | 0.92 | 0.71 | 0.97 | 0.82 |
| tactical | 0.3 | None | multirotor_hover | 12.0 / 28.0 / 33.3 | 9.8 / 19.6 | 0.79 | 0.64 | 0.89 | 0.80 |
| tactical | 0.3 | None | multirotor_maneuver | 14.3 / 23.9 / 27.0 | 14.8 / 22.1 | 0.78 | 0.62 | 0.91 | 0.85 |
| tactical | 0.3 | None | fixed_wing | 28.0 / 52.8 / 58.9 | 30.2 / 43.5 | 0.75 | 0.72 | 0.77 | 0.57 |
| tactical | 0.3 | None | large_slow | 13.0 / 27.0 / 30.4 | 12.3 / 34.1 | 0.90 | 0.69 | 0.95 | 0.79 |
| tactical | 1.0 | 30.0 | multirotor_hover | 24.5 / 49.1 / 54.3 | 19.7 / 21.5 | 0.54 | 0.33 | 0.68 | 0.48 |
| tactical | 1.0 | 30.0 | multirotor_maneuver | 24.2 / 40.8 / 48.3 | 21.4 / 29.4 | 0.68 | 0.55 | 0.79 | 0.66 |
| tactical | 1.0 | 30.0 | fixed_wing | 26.9 / 56.3 / 70.4 | 29.9 / 32.1 | 0.73 | 0.65 | 0.76 | 0.58 |
| tactical | 1.0 | 30.0 | large_slow | 22.5 / 49.4 / 57.4 | 16.8 / 28.1 | 0.62 | 0.57 | 0.64 | 0.63 |
| tactical | 1.0 | 100.0 | multirotor_hover | 33.4 / 73.7 / 85.1 | 28.5 / 28.2 | 0.55 | 0.36 | 0.67 | 0.43 |
| tactical | 1.0 | 100.0 | multirotor_maneuver | 31.7 / 54.9 / 67.5 | 31.5 / 38.7 | 0.69 | 0.57 | 0.79 | 0.69 |
| tactical | 1.0 | 100.0 | fixed_wing | 35.1 / 75.0 / 93.6 | 41.8 / 47.3 | 0.69 | 0.64 | 0.72 | 0.57 |
| tactical | 1.0 | 100.0 | large_slow | 30.6 / 68.6 / 84.9 | 24.8 / 36.8 | 0.60 | 0.60 | 0.60 | 0.61 |
| tactical | 1.0 | None | multirotor_hover | 40.4 / 91.3 / 106.6 | 33.0 / 34.9 | 0.54 | 0.36 | 0.66 | 0.41 |
| tactical | 1.0 | None | multirotor_maneuver | 36.9 / 67.0 / 81.7 | 37.7 / 42.1 | 0.67 | 0.57 | 0.75 | 0.69 |
| tactical | 1.0 | None | fixed_wing | 43.4 / 89.9 / 108.0 | 46.6 / 54.5 | 0.66 | 0.63 | 0.67 | 0.55 |
| tactical | 1.0 | None | large_slow | 35.8 / 80.3 / 107.7 | 29.5 / 43.3 | 0.58 | 0.57 | 0.58 | 0.59 |

Rule (consumer, wind sigma 0.3, AUC >= 0.9 in >= 3 of 4 platforms for at least one T_ref): platforms passing by T_ref [(30.0, 1), (100.0, 1), (None, 0)]. **NOT MET**.
