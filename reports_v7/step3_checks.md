# Step 3: independent check (code-minus-carrier level shift), simulated

Config: `configs/b2_checks.json` (commit 71df9a8), committed before the data. World: `configs/sim_v8_iono.json` (ionosphere, with ordinary attackers that do not reproduce the code-carrier divergence). Runner: `ten_layer_detector/v7_b2.py`. Result file: `results/b2_checks.json`.
Data (simulated): `sim_v8_val` b96896d9567aa6b2, `sim_v8_eval` fc1ad24a5eef1999, `sim_v8_match` 8200d26456b9548d, `sim_v8_verify` 067fbd4f7ac6f905. `sim_v8_test` was not generated because the rule was not met.

## Result at the matched false-alarm level (cap 65 events in 83.3 h)

| Arm | Overall detection | Consistent takeover | p90 delay (s) |
|---|---|---|---|
| B0 (current recipe) | 0.865 | 0.512 | 15.4 |
| B0 + cmc_shift | 0.883 | 0.588 | 14.7 |

Consistent-takeover gain: +0.075. Split by attacker type: ordinary attackers +0.142 (0.733 to 0.875), matched-power attackers +0.008 (0.292 to 0.300).

## False alarms on the clean verification set (events, upper 95% bound per hour)

| Airframe | B0 | B0 + cmc_shift |
|---|---|---|
| Hover | 8, 1.51 | 10, 1.77 |
| Maneuver | 2, 0.69 | 4, 0.98 |
| Fixed wing | 10, 1.77 | 7, 1.38 |
| Large slow | 9, 1.64 | 8, 1.51 |

## Rule outcome: not met

The gain rule (at least +0.05) is met. The false-alarm rule (every airframe at or below max(1.0, B0's own bound)) is not: hover rises from 1.51 to 1.77. The feature does not enter the model.

## What the result says

- The level shift helps against attackers that do not reproduce the ionospheric divergence, and does nothing against matched-power attackers, which is what the design predicts. The gain therefore depends on an assumption about the attacker.
- The hover false-alarm change (8 to 10 events) is small in counts, and earlier checks showed that alarms cluster in sessions and that rates vary between clean sets; the rule was written to be strict on this and is applied as written.
- The ephemeris check was not built: with single-frequency ionosphere residuals of several metres, the broadcast-orbit error is below the noise floor (arithmetic in `configs/b2_checks.json`).

Label: simulated.
