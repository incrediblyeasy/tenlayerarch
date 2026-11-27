# Kinematic estimator Week 3: sealed test (simulated)

Sets A, B, C scored once on sim_t3_test and sim_t3_weaktest. Rule-accepted full system: **B**. Precision and F1 count false-alarm events on clean sessions against detected attacked sessions, so they depend on the clean-to-attacked ratio of the test set.

## main

| set / recipe | detection (CI) | consistent takeover | slow CT (<0.15) | precision | F1 | PR-AUC | FA/h (upper 95%) | delay median / p90 s |
|---|---|---|---|---|---|---|---|---|
| A/lightgbm | 0.849 (0.83-0.87) | 0.406 (n=160) | 0.348 (n=69) | 0.991 | 0.914 | 0.880 | 0.11 (0.21) | 5.3 / 18.2 |
| A/primary | 0.865 (0.84-0.88) | 0.494 (n=160) | 0.435 (n=69) | 0.943 | 0.902 | 0.882 | 0.71 (0.91) | 1.0 / 15.4 |
| B/lightgbm | 0.965 (0.95-0.97) | 0.787 (n=160) | 0.609 (n=69) | 0.934 | 0.949 | 0.938 | 0.91 (1.14) | 1.7 / 14.5 |
| B/primary | 0.950 (0.94-0.96) | 0.769 (n=160) | 0.580 (n=69) | 0.954 | 0.952 | 0.939 | 0.61 (0.80) | 1.4 / 15.0 |
| C/lightgbm | 0.963 (0.95-0.97) | 0.769 (n=160) | 0.594 (n=69) | 0.951 | 0.957 | 0.939 | 0.67 (0.87) | 1.9 / 14.7 |
| C/primary | 0.944 (0.93-0.96) | 0.756 (n=160) | 0.551 (n=69) | 0.965 | 0.954 | 0.939 | 0.46 (0.63) | 1.5 / 15.1 |

## weak

| set / recipe | detection (CI) | consistent takeover | slow CT (<0.15) | precision | F1 | PR-AUC | FA/h (upper 95%) | delay median / p90 s |
|---|---|---|---|---|---|---|---|---|
| A/lightgbm | 0.781 (0.76-0.80) | 0.169 (n=160) | 0.056 (n=71) | 1.000 | 0.877 | 0.966 | 0.00 (1.33) | 5.9 / 20.7 |
| A/primary | 0.851 (0.83-0.87) | 0.456 (n=160) | 0.408 (n=71) | 0.999 | 0.919 | 0.966 | 0.36 (2.01) | 0.8 / 15.3 |
| B/lightgbm | 0.954 (0.94-0.97) | 0.731 (n=160) | 0.507 (n=71) | 0.998 | 0.976 | 0.984 | 0.72 (2.60) | 1.7 / 15.1 |
| B/primary | 0.953 (0.94-0.96) | 0.769 (n=160) | 0.577 (n=71) | 0.998 | 0.975 | 0.987 | 0.72 (2.60) | 0.9 / 15.0 |
| C/lightgbm | 0.951 (0.94-0.96) | 0.706 (n=160) | 0.479 (n=71) | 0.999 | 0.974 | 0.985 | 0.36 (2.01) | 1.8 / 15.1 |
| C/primary | 0.946 (0.93-0.96) | 0.750 (n=160) | 0.549 (n=71) | 0.999 | 0.972 | 0.988 | 0.36 (2.01) | 0.8 / 15.0 |

