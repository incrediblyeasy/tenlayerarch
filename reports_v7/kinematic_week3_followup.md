# Kinematic estimator Week 3 follow-ups (simulated)

Plan: `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` (Week 3 follow-ups), `configs/kinematic_week3_followup_plan.json`.

## Part 1: feature attribution (exploratory; validation sets; LightGBM, persistence 5)

| arm | features | detection | CT val (95%) | weak CT (95%) | weak detection | hold-out FA/h |
|---|---|---|---|---|---|---|
| A | 18 | 0.849 | 0.44 (0.25-0.66) | 0.18 (0.11-0.30) | 0.781 | 0.43 |
| B | 26 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.955 | 0.96 |
| A+residual_magnitude | 19 | 0.976 | 0.83 (0.61-0.94) | 0.80 (0.68-0.88) | 0.962 | 1.78 |
| A+residual_rate | 19 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.952 | 1.42 |
| A+residual_direction_n | 19 | 0.937 | 0.56 (0.34-0.75) | 0.50 (0.38-0.62) | 0.898 | 1.06 |
| A+residual_direction_e | 19 | 0.952 | 0.72 (0.49-0.88) | 0.57 (0.44-0.68) | 0.910 | 0.60 |
| A+cusum_score | 19 | 0.984 | 0.89 (0.67-0.97) | 0.77 (0.65-0.86) | 0.950 | 2.02 |
| A+baro_vs_gps_alt | 19 | 0.857 | 0.50 (0.29-0.71) | 0.22 (0.13-0.34) | 0.800 | 0.29 |
| A+imu_vs_gps_accel | 19 | 0.921 | 0.50 (0.29-0.71) | 0.17 (0.09-0.28) | 0.857 | 0.34 |
| A+residual_variance_10s | 19 | 0.960 | 0.72 (0.49-0.88) | 0.62 (0.49-0.73) | 0.938 | 1.46 |
| B-residual_magnitude | 25 | 0.968 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.950 | 1.08 |
| B-residual_rate | 25 | 0.968 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.950 | 0.86 |
| B-residual_direction_n | 25 | 0.968 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.950 | 0.84 |
| B-residual_direction_e | 25 | 0.968 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.950 | 1.15 |
| B-cusum_score | 25 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.955 | 1.01 |
| B-baro_vs_gps_alt | 25 | 0.968 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.950 | 0.89 |
| B-imu_vs_gps_accel | 25 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.950 | 1.37 |
| B-residual_variance_10s | 25 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.955 | 1.10 |
| A+G1_residual_size | 22 | 0.960 | 0.78 (0.55-0.91) | 0.70 (0.57-0.80) | 0.945 | 0.55 |
| A+G2_residual_direction | 20 | 0.952 | 0.72 (0.49-0.88) | 0.60 (0.47-0.71) | 0.912 | 1.27 |
| A+G3_no_kinematic | 20 | 0.921 | 0.50 (0.29-0.71) | 0.23 (0.14-0.35) | 0.881 | 0.48 |
| A+G1+G2 | 24 | 0.968 | 0.78 (0.55-0.91) | 0.72 (0.59-0.81) | 0.952 | 1.37 |

## Part 2: false-alarm fix (sim_t3_test2, fresh; set B, LightGBM)

Accepted arm by the pre-registered rule: **None**

| arm | detection | CT | slow CT | precision | F1 | FA/h (upper 95%) | FA/h by airframe | p90 delay s | rule |
|---|---|---|---|---|---|---|---|---|---|
| F0 | 0.970 | 0.831 | 0.667 | 0.940 | 0.955 | 1.66 (2.10) | multihov 0.86, multiman 1.63, fixedwin 2.98, largeslo 1.15 | 14.0 | - |
| F1 | 0.961 | 0.787 | 0.596 | 0.975 | 0.968 | 0.67 (0.97) | multihov 0.19, multiman 1.25, fixedwin 0.77, largeslo 0.48 | 14.8 | False |
| F2 | 0.965 | 0.806 | 0.632 | 0.957 | 0.961 | 1.15 (1.53) | multihov 0.10, multiman 1.25, fixedwin 2.50, largeslo 0.77 | 14.6 | False |
| F3 | 0.960 | 0.781 | 0.596 | 0.981 | 0.970 | 0.50 (0.77) | multihov 0.10, multiman 0.77, fixedwin 0.77, largeslo 0.38 | 15.1 | False |

## Part 3: robustness to a wrong command model (kinematic estimator assumes lag 1.0 s, wind 0.3 m/s)

| scenario | arm | detection | CT | slow CT | FA/h (upper 95%) | rule |
|---|---|---|---|---|---|---|
| nominal | A | 0.864 | 0.463 (n=160) | 0.368 | 0.86 (1.20) |  |
| nominal | B | 0.970 | 0.831 (n=160) | 0.667 | 1.66 (2.10) | robust |
| nominal | B_recal | 0.963 | 0.800 (n=160) | 0.614 | 0.91 (1.42) |  |
| lag05 | A | 0.866 | 0.475 (n=80) | 0.323 | 0.24 (0.44) |  |
| lag05 | B | 0.982 | 0.887 (n=80) | 0.710 | 1.90 (2.36) | robust |
| lag05 | B_recal | 0.955 | 0.738 (n=80) | 0.419 | 0.43 (0.82) |  |
| lag15 | A | 0.866 | 0.500 (n=80) | 0.419 | 0.26 (0.47) |  |
| lag15 | B | 0.968 | 0.863 (n=80) | 0.710 | 3.53 (4.15) | NOT robust |
| lag15 | B_recal | 0.948 | 0.725 (n=80) | 0.484 | 0.53 (0.94) |  |
| wind06 | A | 0.846 | 0.487 (n=80) | 0.385 | 0.12 (0.28) |  |
| wind06 | B | 0.959 | 0.775 (n=80) | 0.667 | 19.18 (20.55) | NOT robust |
| wind06 | B_recal | 0.841 | 0.500 (n=80) | 0.333 | 0.72 (1.19) |  |
| wind10 | A | 0.854 | 0.438 (n=80) | 0.250 | 0.55 (0.83) |  |
| wind10 | B | 0.893 | 0.800 (n=80) | 0.719 | 106.27 (109.45) | NOT robust |
| wind10 | B_recal | 0.766 | 0.325 (n=80) | 0.188 | 0.38 (0.76) |  |
