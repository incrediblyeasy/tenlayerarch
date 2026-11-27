# Real PX4 logs: kinematic estimator residual on unedited flights and hybrid sessions

Plan `configs/px4_hybrid_plan.json`. Week 3 kinematic estimator settings, no re-tuning. Residual = baseline-removed, 3 s smoothed GPS-minus-kinematic estimator distance after 15 s.

Logs: 30; usable segments (at least 60 s with GPS, IMU, attitude, barometer and setpoint): 25; hybrid sessions: 700.

| segment | hw | GPS provenance | s | resid mean | p95 | max (m) | CUSUM end | frac > k | clean? |
|---|---|---|---|---|---|---|---|---|---|
| 05873753_s0 | SITL | simulated_gps | 74 | 6.3 | 12.7 | 13.9 | 0 | 0.17 | yes |
| 2e7c33db_s0 | FMU_V3 | simulated_gps | 106 | 0.2 | 0.2 | 1.4 | 0 | 0.00 | yes |
| 2eb639d6_s0 | FMU_V3 | real_gps | 77 | 1.6 | 3.1 | 3.8 | 0 | 0.00 | yes |
| 3881f022_s0 | SITL | simulated_gps | 566 | 1.9 | 4.5 | 6.5 | 0 | 0.00 | yes |
| 3a88d5e1_s0 | FMU_V3 | simulated_gps | 108 | 0.2 | 0.5 | 1.4 | 0 | 0.00 | yes |
| 3c13fe34_s0 | SITL | simulated_gps | 314 | 1.6 | 4.2 | 6.0 | 0 | 0.00 | yes |
| 78d7daaa_s0 | FMU_V3 | simulated_gps | 517 | 0.9 | 1.1 | 1.3 | 0 | 0.00 | yes |
| 834bb031_s0 | SITL | simulated_gps | 658 | 323.7 | 349.7 | 352.2 | 201377 | 1.00 | NO |
| 8fa8fcc6_s0 | SITL | simulated_gps | 226 | 2.5 | 4.8 | 5.6 | 0 | 0.00 | yes |
| 9c384bc6_s0 | SITL | simulated_gps | 566 | 2.0 | 4.5 | 6.4 | 0 | 0.00 | yes |
| a1bb3d67_s0 | FMU_V3 | simulated_gps | 131 | 1.5 | 2.7 | 2.8 | 0 | 0.00 | yes |
| a3dc824f_s0 | SITL | simulated_gps | 72 | 1.1 | 2.3 | 2.7 | 0 | 0.00 | yes |
| a3dc824f_s1 | SITL | simulated_gps | 169 | 1.8 | 4.1 | 5.5 | 0 | 0.00 | yes |
| a3dc824f_s2 | SITL | simulated_gps | 76 | 1.3 | 2.5 | 2.6 | 0 | 0.00 | yes |
| b586564f_s0 | FMU_V3 | simulated_gps | 266 | 0.6 | 1.6 | 2.6 | 0 | 0.00 | yes |
| bb622592_s0 | SITL | simulated_gps | 82 | 29.3 | 58.2 | 59.6 | 1287 | 0.86 | NO |
| bcf10a06_s0 | SITL | simulated_gps | 187 | 1.5 | 4.1 | 5.1 | 0 | 0.00 | yes |
| d146fd4e_s0 | SITL | simulated_gps | 73 | 54.9 | 94.0 | 94.3 | 2586 | 0.99 | NO |
| df746f30_s0 | SITL | simulated_gps | 315 | 1.6 | 3.9 | 6.1 | 0 | 0.00 | yes |
| e39b04bf_s0 | SITL | simulated_gps | 565 | 1.9 | 4.5 | 6.3 | 0 | 0.00 | yes |
| e4728d43_s0 | FMU_V3 | simulated_gps | 103 | 0.2 | 0.3 | 0.3 | 0 | 0.00 | yes |
| ec6f3963_s0 | SITL | simulated_gps | 536 | 13.8 | 95.0 | 141.6 | 3216 | 0.22 | NO |
| f2a396e0_s0 | FMU_V3 | simulated_gps | 123 | 0.4 | 0.8 | 1.1 | 0 | 0.00 | yes |
| fbbec1fe_s0 | FMU_V3 | simulated_gps | 206 | 1.0 | 1.2 | 1.2 | 0 | 0.00 | yes |
| fbbec1fe_s1 | FMU_V3 | simulated_gps | 1087 | 1.5 | 1.7 | 1.8 | 0 | 0.00 | yes |

real_gps: 1 segments, 1.3 min, median p95 3.1 m, clean in 1 of 1.

simulated_gps: 24 segments, 118.8 min, median p95 4.0 m, clean in 20 of 24.
