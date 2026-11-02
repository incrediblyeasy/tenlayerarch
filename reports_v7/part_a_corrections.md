# Part A corrections (CODE_IMPROVEMENT_TODO.md), simulated, validation data only

Plan: `configs/code_fix_a_plan.json` (committed before the changes). Old files are kept in `results/before_part_a/` and `reports_v7/before_part_a/`.

| Fix | What changed | Effect on numbers |
|---|---|---|
| A1 | A detection needs a rising alarm edge at or after onset (`metrics.session_outcome`; old rule kept as `detected_legacy`) | Gormus comparison and Spanghero comparison: no change in any arm. Xie arms: XC validation detection 0.849 to 0.817, XL1 0.365 to 0.333, XL2 0.849 to 0.817; p90 delay XC 14.2 to 15.1 s. Xie paper-test: XC 9 m 0.509 to 0.455, 27 m 0.925 to 0.900; XL1 0.143 to 0.122. The Xie arms alarm very often (about 138 false alarms per hour), so many old "detections" were alarms already on at onset. |
| A2 | `fa_target_threshold` checks the binary-search result against lower candidates and warns if it was not the lowest | No warning in these re-runs; thresholds unchanged (false-alarm figures identical in all arms) |
| A3 | Xie injection seed uses `zlib.crc32` instead of `hash()` | Heading is now identical across runs (test). Xie paper-test numbers moved as listed above (A1 and A3 together; the old run's headings were not reproducible) |
| A4 | Gormus seed arms GF_seed1 and GF_seed2 removed | The two arms were copies of GF (XGBoost settings have no randomness); no other arm changed |
| A5 | Checked, see `reports_v7/xie_validation.md` | XL1 "detection" in the paper test is the clean-session false-alarm rate after onset, not a response to the injected offset |

Not changed: results on sealed test sets. Earlier reports that used the old counting rule keep their numbers; where they matter, the paper states the correction (Part D, still to do). Our own locked-model numbers on the v4 validation sets (R0: detection 0.897, p90 16.7 s) did not change.
