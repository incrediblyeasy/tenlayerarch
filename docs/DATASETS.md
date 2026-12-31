# Datasets (not in the archive; rebuilt from seeds)

All use `configs/sim_v2.json` and the commands below. Rebuild, then check with
`python -m ten_layer_detector.dataset_hash datasets/<name>`. Regeneration was checked to be deterministic on a single machine (same seed, same hash). Across machines the hashes can differ; see the v4 hash note below.

| Name | Use | Command (after `python -m ten_layer_detector.cli --config configs/sim_v2.json generate`) | Sessions | Hash (sha256, first 16) |
|---|---|---|---|---|
| `sim_fa2` | train, calibration, validation (selection) | `--out datasets/sim_fa2 --n-clean 4000 --n-per-attack 60 --seed 4444` | 4420 | `1cfed463a74b3576` |
| `sim_test2` | v3 test, opened once | `--out datasets/sim_test2 --n-clean 6000 --n-per-attack 150 --seed 9999` | 7050 | `52a2cac0c128f4e5` |
| `sim_weak` | v3 weak-power (0-1 dB) | `--out datasets/sim_weak --n-clean 100 --n-per-attack 60 --seed 7777 --power-range 0 1` | 520 | `4b6fbeb77e7def34` |
| `sim_test3` | pre-registered three-model test | `--out datasets/sim_test3 --n-clean 6000 --n-per-attack 150 --seed 6666` | 7050 | `af453a77bf15a97a` |
| `sim_weak3` | pre-registered weak-power | `--out datasets/sim_weak3 --n-clean 100 --n-per-attack 60 --seed 5555 --power-range 0 1` | 520 | `92cafa8ce659b7fa` |
| `sim_test4` | pre-registered LightGBM confirmation | `--out datasets/sim_test4 --n-clean 6000 --n-per-attack 150 --seed 3131` | 7050 | `daede0a5e2628fa8` |
| `sim_weak4` | pre-registered weak-power | `--out datasets/sim_weak4 --n-clean 100 --n-per-attack 60 --seed 2121 --power-range 0 1` | 520 | `f3812adb3c54fb39` |
| `sim_test5` | gate test, read once | `--config configs/sim_v3.json --out datasets/sim_test5 --n-clean 6000 --n-per-attack 150 --seed 4242` | 7050 | `dcbe2fd67d9807f6` |
| `sim_weak5` | gate weak-power test | `--out datasets/sim_weak5 --n-clean 100 --n-per-attack 150 --seed 2424 --power-range 0 1` | 1150 | `ca991614e120e3f2` |
| `sim_weakval` | weak-power validation (tuning) | `--out datasets/sim_weakval --n-clean 300 --n-per-attack 150 --seed 1212 --power-range 0 1` | 1350 | `75380847c1587a25` |
| `sim_weaktrain` | weak-power training experiment (rejected) | `--out datasets/sim_weaktrain --n-clean 1 --n-per-attack 150 --seed 1313 --power-range 0 1` | 1051 | `34e1a04286eba2c7` |
| `sim_default1` | C1 baseline (default attackers) | `--config configs/sim_v3.json --out datasets/sim_default1 --n-clean 300 --n-per-attack 150 --seed 6161` | 1350 | `d694c8538f398625` |
| `sim_matched1` | C1 matched-power attackers | `--out datasets/sim_matched1 --n-clean 300 --n-per-attack 150 --seed 6060 --matched-power` | 1350 | `2496a0678c013a0f` |

Earlier rounds: `sim_v1`, `sim_dev` (first comparison), `sim_fa` (small, 1620 sessions, used for quick feature checks), `sim_test` (v2 test, used once). Their generation commands are in README.md and STATUS.md; `sim_test` is `--n-clean 1500 --n-per-attack 60 --seed 8888`.

## v4 world (configs/sim_v4.json; built by `ten_layer_detector/world_v4.py`, all use realistic IMU, ionosphere, multipath, four platform classes, half matched-power attackers)

| Name | Use | Command | Sessions | Hash (sha256, first 16) |
|---|---|---|---|---|
| `sim_v4_val` | train, calibration, validation (all v4 choices) | `python -m ten_layer_detector.world_v4 --out datasets/sim_v4_val --seed 41000 --n-clean 1000 --n-per-attack 15` | 4420 | `0a2d4fc093fbcf33` |
| `sim_v4_weakval` | weak-power validation | `... --out datasets/sim_v4_weakval --seed 42000 --n-clean 25 --n-per-attack 15 --weak` | 520 | `cc2260c32a5305f3` |
| `sim_v4_fahold` | clean-only false-alarm hold-out | `... --out datasets/sim_v4_fahold --seed 45000 --n-clean 750 --n-per-attack 0` | 3000 | `e3b48d0949ca9fe3` |
| `sim_v4_test` | v4 test, opened once | `... --out datasets/sim_v4_test --seed 43000 --n-clean 1500 --n-per-attack 40` | 7120 | `f9158bccb30cca2d` |
| `sim_v4_weaktest` | v4 weak-power test, opened once | `... --out datasets/sim_v4_weaktest --seed 44000 --n-clean 50 --n-per-attack 40 --weak` | 1320 | `dae37c57d9a1add9` |
| `sim_fa_clean_999000` | clean-only false-alarm check of the locked detector (2026-12-30); not for tuning or threshold choice | `python -m ten_layer_detector.world_v4 --out datasets/sim_fa_clean_999000 --seed 999000 --n-clean 750 --n-per-attack 0` | 3000 | `bbdc4e226ab91098` (Jetson, aarch64); `e7b1c6b347f57384` (x86_64) |

**Hash note (2026-12-31).** The `sim_v4_val` hash above was recorded in an earlier environment and is not reproduced on either machine it was regenerated on. The other v4 hashes have not been rechecked on this machine. Regenerating `sim_v4_val` with the commands above gave `686fa7e92f51f9da` on x86_64 and `c95e3460bd0db2c5` on aarch64 (Jetson, numpy 1.26.4, scipy 1.13.1). Each machine reproduces its own hash on rerun. The calibrated persistence k=5 threshold of the locked model matches to 16 digits on both machines (0.9964325237500011), so the platform difference does not change the threshold. The arrays themselves have not been compared element by element across machines.
| `sim_v5_cal` | v5 false-alarm fix: threshold calibration (clean only) | `python -m ten_layer_detector.world_v4 --out datasets/sim_v5_cal --seed 51000 --n-clean 1500 --n-per-attack 0` | 6000 | `c6dd390c46f5e15f` |
| `sim_v5_val` | v5 fix choice (validation) | `... --out datasets/sim_v5_val --seed 52000 --n-clean 1000 --n-per-attack 30` | 4840 | `618db6d845eda8bf` |

`sim_v5_test` (seed 53000) and `sim_v5_weaktest` (seed 54000) are planned in `configs/v5_plan.json` but were not generated: no fix passed the choice rule.

## Round 2 (v5 world, configs/sim_v5.json; commands in that file, built by `world_v4.py --quiet-json configs/sim_v5.json`)

| Name | Use | Sessions | Hash (sha256, first 16) |
|---|---|---|---|
| `sim_r2_val` | train, calibration, validation | 4420 | `dbb850779ae3e0b8` |
| `sim_r2_weakval` | weak-power validation | 520 | `83e4e900284e59f4` |
| `sim_r2_fahold` | clean-only per-type false-alarm check | 3000 | `2cfdf2c045c527b4` |
| `sim_r2_test` | round 2 test, opened once | 7120 | `2917ef6fd711fccf` |
| `sim_r2_weaktest` | weak-power test, opened once | 1320 | `3c215d163f000177` |
| `sim_r2_resettest` | attackers reset the lock at onset (`--force-reset`), opened once | 1120 | `b194c99dd5293428` |

`sim_r2_cal` (Step 4) was not generated. Real clean recordings used for calibration: Nayfeh et al. `Clean.xlsx` (12 sheets), not part of this repository.

## Borrowed-methods study (v5 calibrated world, `world_v4.py --quiet-json configs/sim_v5.json`; plans configs/borrowed_v6_plan.json and borrowed_v6_amend1.json)

| Name | Use | Sessions | Hash (sha256, first 16) |
|---|---|---|---|
| `sim_b6_val` | train, calibration, validation (seed 81000, 1000 clean + 15 per attack type per airframe) | 4420 | `f307eb5c050ac604` |
| `sim_b6_weakval` | weak-power validation (seed 82000) | 520 | `f1074853b82cdf14` |
| `sim_b6_fahold` | clean-only false-alarm hold-out (seed 85000) | 3000 | `ab6278f33b0cdd32` |
| `sim_b6_match` | clean-only matching set for the matched false-alarm thresholds (seed 88000, 1500 per airframe) | 6000 | `79bcde9c7bc1b05b` |
| `sim_b6_verify` | clean-only verification set (seed 89000, 750 per airframe) | 3000 | `1f23b7462b35b696` |

`sim_b6_test` and companions were not generated: no variant passed the pre-registered rule.

## CODE_FIX_PLAN datasets (simulated)

| Dataset | Content | Sessions | Hash |
|---|---|---|---|
| `b1_consumer_val` / `b1_tactical_val` | seed 91000, consumer / tactical IMU | 4420 each | `c74f8e05e946dcd6` / `6d3f1e82ebeafafa` |
| `b1_consumer_eval` / `b1_tactical_eval` | seed 92000, attacked evaluation | 2080 each | `dab16904aee5b47d` / `525d8c1f14b6656e` |
| `b1_consumer_fahold` / `b1_tactical_fahold` | seed 95000, clean only | 3000 each | `40a0113a868bce23` / `b8b1b98d8c0d849c` |
| `sim_v8_val` | seed 101000 | 4420 | `b96896d9567aa6b2` |
| `sim_v8_eval` | seed 102000 | 2080 | `fc1ad24a5eef1999` |
| `sim_v8_match` | seed 108000 | 6000 | `8200d26456b9548d` |
| `sim_v8_verify` | seed 109000, clean only | 3000 | `067fbd4f7ac6f905` |

`sim_v8_test` was not generated (step 3 rule not met). `b1_*_test` (seed 93000) was generated because the step 1 rule was met; its hashes are `b1_consumer_test` `c49dc2547142ad4e` and `b1_tactical_test` `6ab31ca19bf505ae` (7120 sessions each).
