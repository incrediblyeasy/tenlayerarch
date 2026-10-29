# CODE_FIX_PLAN step 4 (measurement only): which attack types drive the delay (simulated)

Source: `results/v6_match.json`, the matched false-alarm comparison on the attacked validation sessions of the calibrated world (`sim_b6_val` validation split and `sim_b6_weakval`; thresholds set so the clean false-alarm count on 83.3 h has a 95% upper bound of at most 1 per hour). Delay is measured only on detected sessions; undetected sessions have no delay and are shown through the detection rate. No new run was needed. The plan's second part (testing a shorter persistence or a faster alarm path) is not started: it needs its own config and rule.

Persistence is 5 samples at 10 Hz, so the shortest possible delay after onset is 0.5 s.

## B0 ten-layer recipe

| Attack type | Detection | Median delay (s) | p90 delay (s) |
|---|---|---|---|
| static | 1.00 | 0.5 | 2.4 |
| step | 1.00 | 0.5 | 0.8 |
| step_then_ramp | 1.00 | 0.5 | 4.2 |
| ramp_then_step | 0.94 | 10.5 | 15.5 |
| ramp | 1.00 | 12.3 | 20.1 |
| dynamic_takeover | 0.67 | 6.8 | 18.1 |
| consistent_takeover | 0.44 | 13.7 | 24.1 |
| **all attacks** | 0.865 | 1.1 | 15.8 |

## B2 + drift-corrected residual

| Attack type | Detection | Median delay (s) | p90 delay (s) |
|---|---|---|---|
| static | 1.00 | 0.5 | 0.8 |
| step | 1.00 | 0.5 | 0.8 |
| step_then_ramp | 1.00 | 0.5 | 3.0 |
| ramp_then_step | 0.94 | 10.5 | 15.0 |
| ramp | 1.00 | 12.4 | 20.1 |
| dynamic_takeover | 1.00 | 2.6 | 4.5 |
| consistent_takeover | 0.44 | 12.5 | 24.0 |
| **all attacks** | 0.913 | 1.5 | 14.4 |

## R0 old primary

| Attack type | Detection | Median delay (s) | p90 delay (s) |
|---|---|---|---|
| static | 1.00 | 0.5 | 0.8 |
| step | 1.00 | 0.5 | 0.6 |
| step_then_ramp | 1.00 | 0.7 | 6.2 |
| ramp_then_step | 0.94 | 10.5 | 16.0 |
| ramp | 1.00 | 12.6 | 20.4 |
| dynamic_takeover | 0.78 | 6.5 | 22.1 |
| consistent_takeover | 0.50 | 13.5 | 20.3 |
| **all attacks** | 0.889 | 0.9 | 17.0 |

## G1 XGBoost, 20 features

| Attack type | Detection | Median delay (s) | p90 delay (s) |
|---|---|---|---|
| static | 1.00 | 1.1 | 5.3 |
| step | 1.00 | 1.1 | 2.8 |
| step_then_ramp | 1.00 | 1.9 | 5.4 |
| ramp_then_step | 1.00 | 13.0 | 18.4 |
| ramp | 1.00 | 11.0 | 18.4 |
| dynamic_takeover | 0.83 | 6.1 | 12.6 |
| consistent_takeover | 0.44 | 8.9 | 23.4 |
| **all attacks** | 0.897 | 2.1 | 15.9 |

## X2 Kalman innovation (generic)

| Attack type | Detection | Median delay (s) | p90 delay (s) |
|---|---|---|---|
| static | 1.00 | 0.1 | 0.1 |
| step | 1.00 | 0.1 | 0.3 |
| step_then_ramp | 1.00 | 0.8 | 2.7 |
| ramp_then_step | 1.00 | 12.0 | 13.6 |
| ramp | 0.94 | 7.1 | 13.6 |
| dynamic_takeover | 1.00 | 1.4 | 4.5 |
| consistent_takeover | 0.00 | n/a (none detected) | n/a (none detected) |
| **all attacks** | 0.849 | 1.3 | 12.2 |

## What drives the 90th-percentile delay

1. **Abrupt attacks are fast.** Static, step and step-then-ramp attacks have a median delay of 0.5 s, the floor set by the persistence rule, and are detected in every session (B0, detection 1.00). They do not contribute to the tail.
2. **The tail comes from the slow and the covert attacks:** ramp (median 12.3 s for B0), ramp-then-step (10.5 s), consistent takeover (13.7 s) and dynamic takeover (6.8 s). With these four types making up four of the seven attack types, their delays set the 90th percentile of the whole set (15.8 s for B0).
3. **Consistent takeover is the worst on both counts:** it has the longest median delay (13.7 s for B0) and the lowest detection (0.44). Ramp has a similar delay (12.3 s) but is detected in every session, so it is late, not missed. Dynamic takeover is missed in a third of the sessions (detection 0.67). My interpretation, not measured here: for slow attacks the delay is the time the offset needs to grow beyond what the features can separate from noise, so a shorter persistence rule (which only changes the 0.5 s floor) is unlikely to shorten it much; a faster alarm path would have to act on that growth time.
4. **Where the delay can be cut:** the dynamic-takeover median is 6.8 s for B0 against 2.6 s for B2, so evidence design changes it; the ramp and consistent-takeover medians (12 to 14 s) do not move with B2. Candidates for step 4's second part should therefore be tested against the slow-growth types, with delay reported per type.

Not measured here: delay for attacks that are never detected (they are missed, not late), and delay on the original simulator, where per-type delays were not stored.
