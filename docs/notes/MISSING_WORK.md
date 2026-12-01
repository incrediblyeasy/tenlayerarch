# What Is Missing — Ten-Layer GNSS Spoofing Detector
## Based on archive `997ddd31-10_layer_review.zip` (reviewed 2026-11-23)

This document lists everything that is not done yet, what the actual result was for things already done, what the paper must say honestly, and the next steps in order.

---

## Quick Summary: What Is New in This ZIP vs. the Previous One

| Item | Previous ZIP (`e3d42f9f`) | This ZIP (`997ddd31`) |
|---|---|---|
| Kinematic estimator Week 3 (classifier retrain) | Not run — marked "pending" | **DONE** — results in `reports_v7/kinematic_week3_test.md` |
| Spearman feature cleanup | Not run | **DONE** — 20 → 18 features (only 2 dropped) |
| Bench runbook | Not present | Added: `docs/hardware/BENCH_RUNBOOK.md` |
| Hardware inventory | Not present | Added: `docs/hardware/PHASE0_HARDWARE_INVENTORY.md` |
| Code status review | Not present | Added: `docs/hardware/CODE_STATUS_REVIEW.md` |
| Research proposal | Rough draft | Updated with Week 3 status |
| Clock features (Set C) | Not run | Run but NOT accepted (rule failed on validation) |

---

## Part 1 — Simulation Results: What Was Done and What the Numbers Are

### Week 1: kinematic consistency estimator AUC test ✅ DONE
- **Rule:** AUC ≥ 0.90 for consistent takeover on at least 3 of 4 platforms, wind sigma 0.3, consumer IMU grade
- **Result:** PASSED on 3rd attempt (amendment 2, fresh seeds, T_ref = 30 s)
  - Maneuver: 0.912, Fixed-wing: 0.912, Large-slow: 0.904, Hover: 0.83
- **Still fails:** wind sigma 1.0 m/s (0.54–0.73), tactical IMU grade not better

### Week 2: CUSUM gate ✅ DONE
- **Gate parameters:** k = 10.29 m, h = 126.0 m·s, e99 = 13.5 m
- **Check 1 (corridor bound): ❌ FAILED** — 32 of 160 ramp sessions exceed bound by up to 21.1 m
- **Check 2 (clean FA): ✅ PASSED** — 0.50/h (upper 95%: 0.82)
- **Check 4 (gate load): ✅ PASSED** — 0.07%
- **Gate-only consistent takeover:** 0.56 overall; slow attacks (< 0.15 m/s²): only 0.23
- **Consequence:** Classifier must run on ALL rows — gate cannot be used to skip the classifier

### Week 3: Classifier retrain with kinematic estimator residual features ✅ DONE (NEW in this ZIP)

#### Step 1: Spearman feature cleanup
- Started with 20 features
- Only **2 pairs** exceeded |rho| > 0.85:
  - `imu_resid_mps2` vs `imu_resid_long_mps2`: |rho| = 0.96 → dropped `imu_resid_long_mps2`
  - `cn0_rise_db` vs `cn0_fall_db`: |rho| = 0.86 → dropped `cn0_fall_db`
- **Result: 20 → 18 features (Set A)**
- Note: Professor expected more redundancy; only 2 features dropped, not 8

#### Step 2: Add 8 kinematic estimator residual features → Set B (26 features total)
The 8 new features added:
1. `residual_magnitude` — Week 2 CUSUM statistic (3 s smoothed horizontal residual)
2. `residual_rate` — rate of change of residual over 10 s
3. `residual_direction_n` — north component of residual
4. `residual_direction_e` — east component of residual
5. `cusum_score` — running CUSUM S value (as feature, not gate; k frozen from Week 2)
6. `baro_vs_gps_alt` — barometer altitude minus GPS altitude, baseline-removed
7. `imu_vs_gps_accel` — IMU-implied acceleration minus GPS-implied acceleration
8. `residual_variance_10s` — trailing 10 s variance of the residual

**Set B accepted** (validation rule passed: CT +0.33, weak CT +0.53, FA hold-out OK)

#### Step 3: Add 2 clock features → Set C (27 features total)
- `clock_bias_rate_mps` — rate of GPS clock bias change
- `allan_dev_nsps` — Allan deviation (already in S_v3)

**Set C NOT accepted** (CT gain = 0.0 on validation, gain_ct_weak = 0.017, below 0.03 threshold)

#### Sealed test results (Set B = accepted full system):

| Metric | Set A (18 GPS only) | Set B (26, GPS+kinematic estimator) | Set C (27, +clock) | Target |
|---|---|---|---|---|
| Detection (LightGBM) | 0.849 | **0.965** | 0.963 | ≥ 0.90 ✅ |
| Consistent takeover | 0.406 | **0.787** | 0.769 | ≥ 0.80 ❌ (missed by 0.013) |
| Slow CT (< 0.15 m/s²) | 0.348 | **0.609** | 0.594 | ≥ 0.65 ❌ |
| FA/h (upper 95%) | 0.11 (0.21) | 0.91 **(1.14)** | 0.67 (0.87) | < 0.50 ❌ |
| Delay median / p90 | 5.3 / 18.2 s | 1.7 / 14.5 s | 1.9 / 14.7 s | — |

**Using locked v4 recipe (0.25 LightGBM + 0.75 one-class SVM, persistence 5):**

| Metric | Set B/primary | Target |
|---|---|---|
| Detection | 0.950 | ≥ 0.90 ✅ |
| Consistent takeover | 0.769 | ≥ 0.80 ❌ |
| FA/h (upper 95%) | 0.61 (0.80) | < 0.50 ❌ |

**Weak spoofer results (Set B/LightGBM):**
- Overall detection: 0.954
- Consistent takeover: 0.731
- Slow CT: 0.507
- FA/h: 0.72 (upper 95%: 2.60) — wide CI because test set is small

---

## Part 2 — What Is Still Missing (Must Be Done Before Paper Submission)

### CRITICAL GAPS (block the paper)

#### Gap 1: FA rate exceeds target with kinematic estimator features ⚠️
- **Problem:** Set B FA/h upper 95% = 1.14 (target was < 0.50). The kinematic estimator residual features increase false alarms.
- **Why:** The residual fluctuates more than expected during complex manoeuvres — the same nuisances (wind, vibration) that affect the kinematic estimator in real hardware also appear in simulation with wind sigma 0.3.
- **What to do:** Report this honestly. The FA target was not met. The paper can still be published — this is a known gap, not a disqualifier.
- **Do NOT:** Silently use the locked v4 recipe (0.80 upper) without disclosing which configuration was used.

#### Gap 2: Consistent takeover target narrowly missed
- **Problem:** Best CT = 0.787 (target 0.80). Missed by 0.013.
- **Why:** Slow attacks (< 0.15 m/s²) are only detected at 0.609. These look like normal kinematic estimator drift.
- **What to do:** Report as missed. State that the locked v4 recipe gives 0.769, also below target.

#### Gap 3: Clock features (Set C) did not help
- **Problem:** Allan deviation and clock bias rate were added in Set C but the acceptance rule failed — no CT improvement on validation.
- **What to do:** Report Set C results in the ablation table (they are in `kinematic_week3_test.md`) but do NOT claim clock features improve detection. They are neither harmful nor helpful in simulation.
- **Hardware implication:** Allan deviation still needs calibration from real GPS hardware (NAV-CLOCK messages). The simulation uses assumed clock parameters.

---

### IMPORTANT GAPS (needed for a complete paper)

#### Gap 4: Ablation table missing from paper
The paper needs a table with all three sets A, B, C on the same test set. This data exists in `reports_v7/kinematic_week3_test.md` but has NOT been added to `paper/main.tex`.

Needed rows for the ablation table:
- A/LightGBM: DR=0.849, CT=0.406, FA=0.11
- B/LightGBM: DR=0.965, CT=0.787, FA=0.91 (upper 1.14)
- B/primary: DR=0.950, CT=0.769, FA=0.61 (upper 0.80)
- C/LightGBM: DR=0.963, CT=0.769, FA=0.67 (upper 0.87)

#### Gap 5: Paper numbers not updated with Week 3 results
`paper/main.tex` and `paper/paper_draft.pdf` predate Week 3. The following sections need updating:
- Abstract: detection rate (now 0.965 with kinematic estimator features vs whatever was written)
- Table V / comparison table: Xie cascade 0.087 vs ours — confirm this uses matched FA
- Introduction claims: remove any "far more precise" / "two orders of magnitude" language
- Conclusion: add kinematic estimator residual as the key contribution, remove corridor bound claim

#### Gap 6: Precision, Recall, F1 and PR-AUC not in paper
Week 3 test results include precision, F1, and PR-AUC per set/recipe. These need to be in the paper. The reviewer will ask for them.

Current values (B/LightGBM, full-power test):
- Precision: 0.934, F1: 0.949, PR-AUC: 0.938
- Note: precision/F1 depend on the clean:attacked ratio of the test set (1500:280 ≈ 5.4:1)

#### Gap 7: Three required disclosures still need to be in the paper
From `PAPER_NUMBERS.md`:
1. The long-window IMU feature was designed after seeing the v2 CT weakness — not a blind design
2. The selection rule was amended (minimum detection 0.5 added after decision tree passed with zero detection)
3. The model choice was a judgement on a 0.08 s delay difference — the selection rule and the adopted model are different

#### Gap 8: Deviations from the proposal not stated in paper
From `configs/kinematic_week3_plan.json`:
- Leave-one-session-out cross-validation is NOT used (stated deviation: not feasible at 5,000 sessions with one-class SVM)
- CUSUM gate does NOT skip the classifier (Week 2 result changed this)
- Set C (clock features) was not accepted

---

### HARDWARE PHASE GAPS (needed after paper, before hardware claims)

#### Gap 9: Row assembler not tested on real hardware
`ten_layer_detector/io/assemble.py` builds detector rows from UBX + DataFlash log. Only tested on synthetic frames. A real recording will have:
- No Galileo-only solution column
- Possibly no NAV-CLOCK (need to confirm u-blox firmware settings)
- Different column count → model must be retrained on reduced column set before scoring real data

#### Gap 10: UBX and DataFlash parsers untested on real logs
From `docs/hardware/CODE_STATUS_REVIEW.md`:
- NAV-PVT decoder field names incomplete
- DataFlash `.bin` reader tested on synthetic log only
- `read_serial` for live use untested
- UBX module model not yet confirmed

#### Gap 11: Jetson latency not measured
Decision time on PC: 0.007 ms. Target on Jetson: ≤ 10 ms. Not yet measured. Jetson model not yet confirmed.

#### Gap 12: Command lag not measured on Cube Orange
Kinematic estimator assumes lag = 1.0 s (from datasheet, not measured). If actual lag differs, kinematic estimator residual will have systematic offset → false alarms in real flight. Must be measured with a bench step-velocity test before hardware claims.

#### Gap 13: Allan deviation not calibrated on real GPS module
Layer 9 (`l09_allan.py`) is coded but uses assumed clock parameters (10 ps, 0.1 ps, 30 ns). These must be measured from real NAV-CLOCK data from your u-blox module.

#### Gap 14: Layers 3, 4, 7 incomplete
| Layer | Gap | Likely fixable? |
|---|---|---|
| 3 Geometry | Cannot recompute DOP — no per-satellite azimuth/elevation in schema | Needs NAV-SAT on hardware |
| 4 Multi-constellation | Needs Galileo-only second solution | GPS module may not provide it |
| 7 Raw signal | Needs RTL-SDR carrier tracking (GNSS-SDR) | Not built; may not be possible |

The paper should say "not evaluated" for Layers 4 and 7 with an explanation.

#### Gap 15: Sim-to-real nuisance calibration at your test site
The v5 calibration was done on Nayfeh data (probably USA/Europe, open-sky site). Your test site in India may have different:
- Satellite constellation geometry (different azimuth/elevation angles)
- Ionospheric conditions (India is near the equatorial ionospheric anomaly — higher ionospheric delay than Europe/USA)
- Multipath environment

Before hardware claims: record 30–60 min of clean GPS data at your outdoor test site, measure nuisance event rates, compare to sim_v5, recalibrate if >20% mismatch.

#### Gap 16: Safety approvals
From the project constraints (must not be violated):
- **No over-the-air GNSS transmission**
- Written institutional approval required before any transmit test
- WPC (Wireless Planning and Coordination) check for India before any HackRF test
- Props OFF for all Cube Orange bench tests
- Vehicle never flown without full approval

---

## Part 3 — What the Paper Must Say Honestly

The following are retractions or disclosures that must appear in the paper. Do NOT hide them.

| Claim that was planned | What actually happened | What to say in the paper |
|---|---|---|
| "Corridor safety bound — provable guarantee" | Week 2 Check 1 FAILED (32 of 160 violations, up to 21.1 m excess) | "A corridor bound was derived and tested; 32 of 160 ramp sessions exceeded it. The bound is not claimed." |
| "95% of readings skip the classifier (CUSUM gate)" | Gate-only CT = 0.56; slow attacks = 0.23. Gate cannot skip classifier. | "The CUSUM score is used as an ML feature; the classifier runs on all rows." |
| Consistent takeover detection target ≥ 0.80 | Best result: 0.787 (missed by 0.013) | Report exact number, state target was missed. |
| FA/h < 0.50 with kinematic estimator features | Upper 95% = 1.14 with LightGBM; 0.80 with locked v4 recipe | Report both. State which configuration is claimed. |
| Clock features improve detection | Set C not accepted on validation (CT gain < 0.03 threshold) | "Clock features were tested and not accepted by the pre-registered rule." |
| All results are simulation | True — no bench or flight data yet | State explicitly in abstract and results section. |

---

## Part 4 — Next Steps in Order

### Immediate (before paper submission)

1. **Update paper numbers** — Replace old detection/FA numbers with Week 3 results
2. **Add ablation table** — Sets A, B, C side by side (data in `reports_v7/kinematic_week3_test.md`)
3. **Add precision/F1/PR-AUC** — Week 3 test results include these; add to paper
4. **Add honest retractions** — Corridor bound, 95% skip, missed targets, clock features not accepted
5. **Fix abstract** — 0.994 vs 0.965 discrepancy; use the correct number with the correct configuration label
6. **Fix Table V Xie comparison** — Confirm the 0.087 figure uses matched FA level (from `reports_v6/final.md`)
7. **Remove overclaiming language** — "far more precise", "two orders of magnitude" (cite exact numbers instead)
8. **Add known limitations section** — Wind < 0.5 m/s, lag assumed at 1.0 s, IMU bias from datasheet only

### Before hardware phase (simulation complete)

9. **Confirm gate targets with professor** — Two still missed (CT and weak CT delay); accept as simulator limits or revise
10. **Decide final model** — LightGBM (adopted) or one-class SVM (rule-selected) — write decision in repo
11. **Decide on SpaceSec 2027** — Deadline 6 December 2026; paper must be anonymised for double-blind review

### Hardware Phase 0 (bench, props off, no flight)

12. **Confirm GPS module** — Model, firmware version, and which messages are enabled (NAV-CLOCK, NAV-SAT, NAV-DOP, RXM-RAWX)
13. **Measure command lag** — Bench step-velocity test with Mission Planner → measure actual lag → update `lag_comp_s`
14. **Record Phase 0 clean sessions** — 30–60 min outdoors at test site, following `docs/hardware/BENCH_RUNBOOK.md`
15. **Test row assembler on real log** — Run `io/assemble.py` on a real DataFlash `.bin` + UBX recording
16. **Calibrate Allan deviation** — From real NAV-CLOCK messages from GPS module
17. **Measure Jetson latency** — Run `ten_layer_detector/bench_latency.py` on target hardware
18. **Nuisance recalibration** — Compare real recording event rates to sim_v5; retrain if mismatch > 20%

---

## Part 5 — Key Files for Each Gap

| Gap | File to look at |
|---|---|
| Week 3 results (all numbers) | `reports_v7/kinematic_week3_test.md`, `reports_v7/kinematic_week3_val.md` |
| Week 2 results (CUSUM gate) | `reports_v7/kinematic_week2.md` |
| Week 1 results | `reports_v7/kinematic_week1_v3.md` |
| Paper numbers (all versions) | `PAPER_NUMBERS.md` |
| Feature list (what was kept/dropped) | `reports_v7/kinematic_week3_val.md` Step 1 section |
| Corridor bound failure details | `results/kinematic_week2.json` (check1 section) |
| Hardware code gaps | `docs/hardware/CODE_STATUS_REVIEW.md` |
| Bench runbook | `docs/hardware/BENCH_RUNBOOK.md` |
| Hardware inventory | `docs/hardware/PHASE0_HARDWARE_INVENTORY.md` |
| Week 3 config (what was planned) | `configs/kinematic_week3_plan.json` |
| Locked Week 3 model | `configs/locked_kinematic_week3.json` |
| All remaining simulation work | `REMAINING_WORK.md` |
| Safety constraints | Safety section of `RESEARCH_PROPOSAL.md` |

---

*Document generated 2026-11-23 from ZIP review. All results simulated — no bench or flight data.*
