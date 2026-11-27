# Same-search comparison on the sealed sim_t3_test4 (simulation)

Plan `configs/baselines_tuned_plan.json`. Optuna (30 trials, session-grouped 3-fold average precision) for B_tuned, Xie12 and Gormus13; defaults for the others; persistence k and thresholds from the clean-flight rule on the calibration split.

| method | k | detection | CT (95%) | slow CT | precision | F1 | row PR-AUC | FA/h (95% upper) | delay med/p90 (s) |
|---|---|---|---|---|---|---|---|---|---|
| B_default | 5 | 0.966 | 0.81 (0.74-0.87) | 0.59 | 0.959 | 0.963 | 0.951 | 1.10 (1.47) | 1.8 / 14.5 |
| B_tuned | 1 | 0.952 | 0.79 (0.72-0.84) | 0.56 | 0.969 | 0.960 | 0.957 | 0.82 (1.14) | 2.3 / 14.2 |
| Xie12 | 2 | 0.489 | 0.01 (0.00-0.03) | 0.02 | 0.938 | 0.643 | 0.548 | 0.86 (1.20) | 0.8 / 14.2 |
| Gormus13 | 5 | 0.316 | 0.23 (0.17-0.30) | 0.23 | 0.797 | 0.453 | 0.646 | 2.16 (2.66) | 0.8 / 12.8 |
| Gormus13_default | 5 | 0.224 | 0.21 (0.16-0.28) | 0.19 | 0.797 | 0.350 | 0.569 | 1.54 (1.96) | 0.6 / 15.6 |
| KF14 | 1 | 0.838 | 0.01 (0.00-0.03) | 0.00 | 0.980 | 0.903 | 0.875 | 0.46 (0.71) | 1.5 / 12.1 |
