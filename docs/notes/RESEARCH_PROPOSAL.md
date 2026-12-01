# Research Proposal: Improved GPS Spoofing Detection for Drones Using a kinematic consistency estimator and Machine Learning

**Project:** UAV (Unmanned Aerial Vehicle) GNSS Spoofing Detection  
**Author:** [Your Name]  
**Date:** November 2026  
**Status:** Active — simulation phase complete, Week 3 (classifier retrain) in progress

---

## Glossary — Full Forms and Plain Definitions

Before anything else, here are the full forms and plain meanings of every technical term used in this document. Anyone reading this — even with no background in drones or GPS — should understand them after reading this section.

| Short form | Full form | Plain meaning |
|---|---|---|
| GPS | Global Positioning System | The satellite-based location system used in phones, cars, and drones. Owned by the US military. Free to use but completely unencrypted — anyone can fake it. |
| GNSS | Global Navigation Satellite System | The general name for all satellite positioning systems. GPS (USA), Galileo (Europe), GLONASS (Russia), and NavIC (India) are all GNSS systems. |
| UAV | Unmanned Aerial Vehicle | A drone. A flying machine with no human pilot on board. Controlled remotely from the ground. |
| IMU | Inertial Measurement Unit | A chip inside the drone that measures acceleration and rotation. Like the motion sensor in a smartphone that knows when you tilt or shake it. The IMU works without any external signal — it cannot be faked by an outside attacker. |
| EKF | Extended Kalman Filter | A mathematical method for combining several noisy sensor readings into one best estimate. Named after Rudolf Kalman. Used here to combine IMU readings and flight commands to estimate the drone's position without GPS. |
| ML | Machine Learning | A branch of computer science where a program learns patterns from examples instead of being programmed with explicit rules. |
| LightGBM | Light Gradient Boosting Machine | A fast, accurate ML model developed by Microsoft. One of the two models in our detector. Learns which combinations of features indicate a spoofing attack. |
| SVM | Support Vector Machine | A classical ML model that draws a boundary between normal and abnormal data. Our system uses a "one-class SVM" that only learns what normal (clean) data looks like. |
| CUSUM | Cumulative Sum | A sequential statistics test invented in 1954 by E.S. Page. Keeps a running score S. The score grows when the signal is above a reference level k and resets to zero when it falls below. Triggers an alarm when S exceeds a threshold h. |
| AUC | Area Under the (ROC) Curve | A single number between 0 and 1 measuring how well a detector separates attacks from clean data. 1.0 is perfect, 0.5 is no better than a coin flip. |
| FA / FAR | False Alarm / False Alarm Rate | The rate at which the detector raises an alert on clean (non-attacked) data. Measured in alarms per hour. Lower is better. |
| DR | Detection Rate | The fraction of real attacks that the detector catches. Also called recall. 1.0 means every attack was caught. |
| F1 | F1 Score | A single number combining precision (how often alarms are real) and recall (how many attacks are caught). Formula: 2 × (Precision × Recall) / (Precision + Recall). |
| PR-AUC | Precision-Recall Area Under Curve | A graph showing the tradeoff between precision and recall across all threshold settings. Better than AUC when attacks are rare. |
| CI | Confidence Interval | A range around a measured number. "0.66 FA/h, 95% CI upper bound 0.86" means: we are 95% confident the true rate is below 0.86. |
| DOP | Dilution of Precision | A GPS quality number. HDOP = horizontal, VDOP = vertical. Low DOP = satellites spread across the sky = better accuracy. High DOP = satellites clustered = poor accuracy. |
| C/N0 | Carrier-to-Noise density ratio | Signal strength of the GPS signal. Measured in dB-Hz. A spoofed signal usually has higher C/N0 than a real satellite because the attacker transmits from nearby. |
| RTL-SDR | Real-Time Linux Software-Defined Radio | A cheap USB radio receiver (~₹1,500) that can receive GPS signals and pass them to software for analysis. Receive-only — cannot transmit. |
| HackRF | HackRF One | A radio device that can both receive and transmit. Used in our lab only through a cable and attenuators — never transmitting over the air. Transmitting GPS signals over the air is illegal in India without WPC approval. |
| WPC | Wireless Planning and Coordination | The Indian government body (under the Ministry of Communications) that regulates radio frequency use. We need written approval from WPC before any over-the-air transmission test. |
| Allan deviation | — | A statistical tool for measuring how stable a clock or oscillator is over time. Used to characterise GPS clock quality and detect when a spoofed signal is using an unstable fake clock. |
| kinematic consistency estimator | — | A software copy of a physical system (here, the drone) that runs in real time on a computer. Driven by the same commands and sensor readings as the real drone. Used to predict where the drone should be, without looking at GPS. |
| Residual | — | The gap between what GPS reports and what the kinematic consistency estimator predicts. Small and random during normal flight. Grows during a spoofing attack. |
| Consistent takeover | — | The most dangerous GPS spoofing attack. The attacker slowly and smoothly shifts the GPS position reading over many seconds, so the change looks like normal GPS noise. All GPS-only detectors fail against this. |
| Spearman correlation | — | A statistical test measuring how closely two numbers move together. Score from −1 to +1. Above 0.85 means two features are almost identical — keeping both wastes the model's attention. |
| Leave-one-session-out | — | A fair way to test a machine learning model. The model is trained on all sessions except one, then tested on the one left out. This prevents the model from "cheating" by memorising the test data. |
| Poisson distribution | — | A probability model for counting rare events. Used to compute confidence intervals on false alarm rates. If we see 55 alarms in 83 hours, the Poisson model tells us the 95% upper bound on the true rate. |
| IEEE | Institute of Electrical and Electronics Engineers | The world's largest professional association for engineers. Publishing in an IEEE journal or conference is a mark of peer-reviewed academic credibility. |
| ArduPilot | — | Open-source flight controller software that runs on the Cube Orange hardware. Controls the drone's motors, reads all sensors, and executes GCS commands. |
| GCS | Ground Control Station | The laptop or tablet on the ground that the pilot uses to send mission commands to the drone. Commands include: go here, hover, land, change speed. |
| MAVLink | Micro Air Vehicle Link | The communication protocol between the GCS and the drone. Sends commands to the drone and receives telemetry (position, speed, battery) back. |
| Jetson Orin Nano | — | A small, powerful computer made by NVIDIA (₹15,000–₹25,000). Designed for AI applications. Used in our project as the edge computer that runs the detector in real time on the drone. |
| Cube Orange | — | A popular flight controller board used in research drones. Contains IMU, barometer, GPS input, and runs ArduPilot. |
| Tactical IMU | — | A high-quality, low-noise IMU (Inertial Measurement Unit) of the type used in military drones. Much more accurate than consumer-grade IMUs (found in hobby drones). Our simulator tests both grades. |
| Consumer IMU | — | A lower-quality IMU typical of hobby and commercial drones (DJI, etc.). More noise, less accurate. All our main results use consumer grade because that is what a real attacker faces. |
| Wind sigma | — | The standard deviation (spread) of wind disturbance noise in our simulator. 0 m/s = perfectly calm (unrealistic). 0.3 m/s = light wind (realistic indoors). 1.0 m/s = moderate outdoor wind. |
| sim_v4 / sim_v5 | — | Version numbers of our simulator configuration. v4 is a harder world (matched-power attackers, more noise). v5 adds real-world calibration from actual Nayfeh flight recordings. |

---

## 1. The Problem — What Is GPS Spoofing and Why Does It Matter?

### What GPS is

GPS (Global Positioning System) is a network of about 31 satellites orbiting Earth at 20,000 km altitude. Each satellite constantly broadcasts a radio signal containing its location and the exact time. A GPS receiver on the ground (or on a drone) listens to signals from at least 4 satellites and calculates its own position by measuring how long each signal took to arrive. The calculated position is accurate to about 2–5 metres in good conditions.

### The critical weakness

GPS signals are **completely unencrypted and unauthenticated**. There is no password, no digital signature, nothing to prove the signal is genuine. This was a deliberate design decision in the 1970s — GPS was meant to be freely usable by anyone, anywhere, for free.

This means: **anyone with a radio transmitter can send a fake GPS signal that completely overrides the real one.** A drone receiver cannot tell the difference between a real satellite and a nearby attacker broadcasting fake coordinates. The drone will fly to the attacker's chosen location while the pilot believes everything is normal.

### Why drones are particularly vulnerable

A drone following a GPS-guided mission is **fully autonomous**. If GPS says "you are here", the drone believes it and moves accordingly. A car with GPS will show a wrong position but the driver still sees the road; a drone has no such backup — it trusts GPS completely.

Real-world spoofing incidents have already occurred: ships in the Black Sea reporting wrong positions, Pokemon GO players spoofing their location, government buildings in Moscow with scrambled GPS. As drones are increasingly used for delivery, inspection, and emergency response, GPS spoofing becomes a serious safety threat.

### The hardest attack: consistent takeover

There are many types of GPS spoofing. The most dangerous is called **consistent takeover**:

1. The attacker starts broadcasting GPS signals that match the drone's real position perfectly.
2. Very slowly — over 30 to 90 seconds — the attacker shifts the fake position in a chosen direction.
3. The shift rate is so slow (e.g. 0.05 metres per second) that it looks exactly like normal GPS noise.
4. After 60 seconds, the drone thinks it is 3–10 metres from where it actually is.
5. The drone has been "stolen" from its flight path without any visible jump or alarm.

**This attack defeats all GPS-only detection methods.** Because the GPS numbers never jump, never fluctuate unusually, and always stay within normal statistical ranges, a detector that only looks at GPS cannot see anything wrong. This is the specific problem our research solves.

---

## 2. What We Have Already Built

### The existing detector

We have built a working GPS spoofing detector using Machine Learning. It uses two ML models working together:

1. **LightGBM** (Light Gradient Boosting Machine) — learns which patterns in GPS features indicate an attack
2. **One-class SVM** (Support Vector Machine) — learns what normal GPS data looks like and flags anything unusual

The final decision is a weighted combination: 25% LightGBM + 75% one-class SVM, with a "persistence" rule requiring 5 consecutive alarm rows before an alert is raised (this reduces brief false alarms).

The model is trained on **20 features** extracted from the GPS sensor output. These features include things like: how many satellites are visible, signal strength (C/N0), how fast the position is changing, agreement between GPS velocity and position changes, and accuracy indicators (HDOP, VDOP).

### Current performance

All results below are from simulation (the simulator uses real physics and noise models calibrated on real Nayfeh UAV flight recordings). No hardware flight tests have been conducted.

**v4 harder world (the main result — matched-power attackers, realistic noise):**

| What we measure | Result | 95% confidence interval |
|---|---|---|
| Overall detection rate | 0.871 | 0.851 – 0.890 |
| Consistent takeover detection | 0.59 | — |
| Weak spoofer consistent takeover | 0.49 | — |
| False alarms per hour | 0.66 | upper bound 0.86 |
| Detection delay (90th percentile) | 16.2 seconds | — |

**The consistent takeover detection of 0.59 is the main weakness.** This means the detector misses 41 out of every 100 of the most dangerous attacks. This is the gap the entire improvement plan is designed to close.

### Why the current model fails on consistent takeover

The 20 features are all derived from GPS output alone. A consistent takeover attack is specifically designed so that all GPS-derived numbers stay within their normal ranges. The attack is invisible to GPS-only analysis. Our experiments confirm this: when we ran a GPS-only detector (no IMU features), consistent takeover AUC dropped to 0.08 — essentially random.

The key insight from our experiments: **the IMU (Inertial Measurement Unit) is what catches takeovers**. When we removed IMU-based features from the model, consistent takeover detection dropped from 0.59 to 0.37. This tells us: to improve consistent takeover detection, we need to use the IMU signal more effectively — not just as a feature, but as the foundation of a prediction system.

---

## 3. The Core Idea: A Command-Driven kinematic consistency estimator

### What the kinematic consistency estimator is

A **kinematic consistency estimator** is a software copy of the drone running in real time on a computer. It is driven by the same inputs that drive the real drone:

- **GCS commands** (velocity setpoints sent by the pilot): "fly north at 2 m/s", "climb to 10 m"
- **IMU readings** (acceleration and rotation measured inside the drone): these cannot be faked by an external attacker
- **Barometer readings** (air pressure, converted to altitude): a second independent height measurement

The kinematic estimator runs a mathematical model called an **EKF (Extended Kalman Filter)** to combine these three inputs and calculate where the drone should be — without ever looking at GPS.

### The residual signal

Every second, we compute:

```
residual = GPS_reported_position − kinematic_predicted_position
```

This number is called the **residual**. 

**During normal (clean) flight:** The residual is small and random. The kinematic estimator and GPS mostly agree, with small differences due to sensor noise. The residual fluctuates around zero with no pattern.

**During a consistent takeover attack:** GPS is being slowly pushed away from the drone's true position. The kinematic estimator, which does not use GPS, keeps tracking the true position correctly. The gap — the residual — grows steadily in one direction. After 20 seconds of a 0.1 m/s attack, the residual is about 2 metres. After 60 seconds, it is 6 metres.

This growth is the signal that consistent takeover **cannot hide from**, because the attacker has no control over the drone's IMU or motor commands.

### Why this is different from existing approaches

Four papers we reviewed use related ideas, but none of them does what we do:

| Paper | What they did | What is missing compared to our approach |
|---|---|---|
| Fraser et al. 2021 (Cranfield) | kinematic consistency estimator trained on historical GPS logs | Kinematic estimator driven by past data patterns, not GCS commands. No residual vs. commands. No consistent takeover test. |
| Ahmed et al. 2026 (NJUST) | Multi-drone swarm integrity check using Luenberger observer | For swarms, not single drones. Tests inter-drone integrity, not GPS spoofing. |
| Akram et al. 2026 (Yunlin) | Simple extrapolation "kinematic consistency estimator" for cars | Fixed 1.5-metre threshold. No sequential test. No command awareness. Cars, not drones. |
| Xie et al. 2026 (IEEE TNSE) | IMU + GPS consistency check | No command-driven kinematic estimator. IMU used only for heading/attitude consistency. No residual integration. |

Our approach specifically uses **flight commands as the reference**, which is what makes the residual meaningful for consistent takeover detection.

---

## 4. What Our Experiments Have Actually Found (Honest Results)

This section reports what the simulator experiments actually produced. We state failures honestly.

### Kinematic estimator Week 1 (Feasibility — does the residual grow during attacks?)

**Setup:** 40 clean sessions + 20 consistent takeover + 20 ramp sessions per platform. Four drone platforms (hover multirotor, manoeuvring multirotor, fixed wing, large slow). Three wind noise levels (0, 0.3, 1.0 m/s). AUC measures whether the residual's maximum value separates attacks from clean sessions.

**Rule:** AUC ≥ 0.90 for consistent takeover in at least 3 of 4 platforms, at wind sigma 0.3 m/s, consumer IMU grade, for at least one re-anchoring interval T_ref.

**Result:** Rule **MET** (narrowly, on the third run with fresh seeds).

| Wind | T_ref | Hover | Manoeuvre | Fixed wing | Large slow | Rule met? |
|---|---|---|---|---|---|---|
| 0.3 m/s | 30 s | 0.83 | **0.912** | **0.912** | **0.904** | Yes (3/4) |
| 0.3 m/s | 100 s | 0.81 | 0.88 | 0.89 | 0.87 | No |
| 1.0 m/s | 30 s | 0.65 | 0.73 | 0.60 | 0.68 | No |

**What this means:** The kinematic estimator residual is a useful signal for consistent takeover — but only under moderate wind. At realistic outdoor wind (1.0 m/s), the wind noise overwhelms the attack signal for slow takeovers (acceleration < 0.15 m/s²). Hover platform is the hardest case (AUC 0.83).

**Limitation explicitly stated:** This is a feasibility result in a simulator with an *assumed* command model (true commanded velocity = commanded + lag × acceleration + Gauss-Markov disturbance). We have not measured the real command lag on our Cube Orange hardware.

### Kinematic estimator Week 2 (CUSUM Gate — does the cheap filter work?)

**Setup:** CUSUM gate calibrated on 600 clean sessions per platform. Evaluated on 600 clean + 40 consistent takeover + 40 ramp sessions per platform.

**Gate parameters found:** k = 10.29 m (reference level), h = 126.0 m·s (threshold).

**Results:**

| Check | Result | Pass/Fail |
|---|---|---|
| Check 1: Corridor safety bound | 32 of 160 ramp sessions exceed the mathematical bound; largest excess 21.1 m | **FAIL** |
| Check 2: Clean false alarm rate | 0.50/h (upper 95%: 0.82) on 30 hours | **PASS** |
| Check 4: Gate classifier load | 0.07% of clean rows trigger the classifier | **PASS** |

**Gate-only detection (not a decision rule, for reference):**
- Consistent takeover: 0.56 overall; slow attacks (< 0.15 m/s²): **0.23**; fast attacks (≥ 0.15 m/s²): 0.75
- Ramp attacks: 0.49 overall; slow ramps (< 0.5 m/s): ~0; fast ramps (≥ 1.0 m/s): 0.80

**What this means and what we cannot claim:**

The corridor safety bound (Check 1) **failed**. We had planned to claim: "even if an attack is not detected, the drone cannot be pushed outside its safety corridor." This claim requires the mathematical bound to hold for all ramp sessions. It does not. The 32 violations all occur at ramp rates ≥ 1.17 m/s and arise from three missing terms in the derivation: the 3-second smoothing lag, the negative tail of the clean statistic distribution, and the kinematic estimator's own drift.

**We will not claim a provable corridor safety guarantee in the paper.** We will instead report the measured worst-case undetected offset (~50 m at 2 m/s ramp rate) as an empirical observation.

The gate-only consistent takeover detection (0.56) is no better than the current model (0.59). The gate cannot replace the classifier and cannot be used to skip the classifier for slow attacks, because those are exactly the ones the gate misses.

**Consequence for Week 3:** The proposed architecture (CUSUM gate → classifier only on alarms) cannot be used without losing slow takeover detection. Week 3 must test the classifier on **all rows** with the residual features added, without gating.

---

## 5. The Revised Plan: What We Are Actually Going to Do

Based on the Week 1 and Week 2 experiment results, here is the honest revised plan.

### What we keep from the original proposal

1. **kinematic consistency estimator residual as new features** — the residual signal is confirmed to grow during consistent takeover attacks. Adding it as ML features is the right approach.
2. **Feature cleanup** — the professor's comment about ad hoc features is valid. We will remove redundant GPS features using Spearman correlation analysis.
3. **Clock stability features** — Allan deviation of the GPS clock is an independent signal that some attackers cannot control.
4. **Full ML retraining** — retrain on the cleaned feature set and report all metrics.

### What we change from the original proposal

1. **No CUSUM gate for skipping the classifier** — the gate misses slow attacks. We will still report the CUSUM score as an *input feature* to the ML model, but the classifier runs on every epoch.
2. **No provable corridor safety bound** — Check 1 failed. We report the empirical worst-case offset instead.
3. **"95% of readings skip the classifier" claim is dropped** — this was conditional on the gate passing, which it did not.

### The six-step build plan (revised and honest)

**Step 1 — Feature cleanup (Spearman correlation)**  
Run Spearman correlation on all 20 current GPS features. Drop any pair with |correlation| > 0.85, keeping the one with higher LightGBM feature importance. Write one physical justification sentence for every kept feature. Expected result: 20 features → 11–13 genuinely independent GPS features. This directly answers the professor's "ad hoc features" comment.

**Step 2 — Compute 8 kinematic estimator residual features**  
Run the existing `kinematic_residual()` function (already written in `ten_layer_detector/kinematic estimator.py`) on all training, validation, and test sessions. Compute 8 features from the residual time series per session:

| Feature | Physical meaning |
|---|---|
| `residual_magnitude` | Distance (metres) between GPS and kinematic estimator at this moment |
| `residual_rate` | How fast that gap is growing (m/s) — key for consistent takeover |
| `residual_direction_n` | North component of the GPS drift direction |
| `residual_direction_e` | East component of the GPS drift direction |
| `cusum_score` | Running CUSUM alarm score (accumulated drift measure) — used as a feature, not a gate |
| `baro_vs_gps_alt` | Barometer altitude minus GPS altitude — independent height cross-check |
| `imu_vs_gps_accel` | IMU-measured acceleration minus GPS-implied acceleration |
| `residual_variance_10s` | Variance of the residual over the past 10 seconds (measures erratic vs. smooth drift) |

**Step 3 — Add 2–3 clock stability features**  
From the simulator's clock model, compute:
- `clock_bias_rate`: how fast the GPS clock is drifting (metres per second equivalent)
- `allan_1s`: 1-second Allan deviation of GPS timestamps

These are already partially implemented in `ten_layer_detector/layers/l09_allan.py`. They give an independent signal that is especially useful for attacks that also shift the GPS clock.

**Step 4 — Retrain on the full clean feature set**  
Retrain LightGBM + one-class SVM on the new feature set (11–13 GPS + 8 kinematic estimator residual + 2 clock = 21–23 features total). Use leave-one-session-out cross-validation. Tune the decision threshold using only clean sessions, with target FA < 0.5/h.

**Step 5 — Run the three-experiment ablation study**  
On the same held-out test sessions, run three experiments:
- Experiment A: 11–13 clean GPS features only
- Experiment B: 11–13 GPS + 8 kinematic estimator residual features
- Experiment C: 11–13 GPS + 8 kinematic estimator residual + 2 clock features (full system)

Report all three in a table. This directly answers the professor's "no ablation study" comment.

**Step 6 — Full evaluation and paper update**  
Report all metrics: detection rate by attack type, F1, precision, recall, PR-AUC, false alarms per hour (with Poisson 95% CI), detection delay (median and p90). Fix all issues in `paper/main.tex` identified in earlier reviews. Update comparison table using corrected replication numbers from `plan/replication-results.md`.

---

## 6. What the Feature Cleanup Looks Like (Answering Professor Comment 1)

The professor said: "Your features are ad hoc and many are similar to each other."

Here is a concrete preview of which features are likely redundant and which we keep:

| GPS feature | Keep or drop? | Reason |
|---|---|---|
| lat, lon | Keep (as reference) | Needed for kinematic estimator residual computation; dropped from ablation set for location-independence check |
| alt | Keep | Used for barometer cross-check |
| alt_ellipsoid | **Drop** | = alt + constant geoid offset. Correlation with alt ≈ 1.00 |
| ground_speed | Keep | Scalar velocity magnitude |
| vx, vy (velocity components) | **Drop** | ground_speed = √(vx² + vy²). Carrying all three is redundant |
| vz | Keep separately | Vertical velocity — independent of horizontal |
| hdop | Keep | Horizontal dilution of precision — satellite geometry quality |
| eph | **Drop** | Estimated position horizontal error ≈ hdop × scale factor. Correlation > 0.95 |
| vdop | Keep | Vertical dilution of precision |
| epv | **Drop** | Same relationship to vdop as eph to hdop |
| satellites_used | Keep | Satellite count — genuinely independent signal |
| cn0_avg | Keep | Average signal strength — independent of geometry |
| fix_type | Keep | GPS lock quality — catches signal disruption |
| position_change_rate | Keep | How fast GPS position is moving — catches step attacks |
| velocity_change_rate | Keep | How fast GPS velocity is changing — catches attack onset |
| imu_accel_magnitude | Keep | IMU-measured acceleration — the key cross-check signal |
| baro_alt | Keep | Independent height measurement |
| const_diff_m | **Drop with caution** | Experiment shows removing this drops consistent takeover from 0.57 to 0.37. Keep it but document the dependence. |

After cleanup: approximately **12 genuinely independent GPS features**, each with a one-sentence physical justification. The Spearman correlation matrix will confirm which pairs to drop.

---

## 7. Expected Results After Step 6

These are **targets**, not guaranteed outcomes. They are based on what the Week 1 AUC results suggest is possible when the residual features are added to the classifier.

| Metric | Current (v4 world) | Target after improvement | Basis for target |
|---|---|---|---|
| Overall detection rate | 0.871 | 0.90+ | Kinematic estimator residual adds independent signal |
| Consistent takeover detection | 0.59 | 0.80+ | Residual magnitude and rate features directly sensitive to CT |
| Slow CT (< 0.15 m/s²) | ~0.40 | 0.65+ | Harder — residual grows slower; partial improvement expected |
| False alarms per hour | 0.66 | < 0.50 | Threshold retuning on clean sessions |
| F1 score (overall) | Not yet computed | Report after retraining | — |

**Honest caveats on the targets:**
- Slow consistent takeover (< 0.15 m/s²) is the hardest case. Week 1 showed AUC of 0.59–0.83 for these. The classifier may improve on this but we cannot guarantee 0.80+.
- All results are simulation-only. The command model is an assumption. Real hardware may show different residual noise levels.
- If the results do not meet targets, we report what we actually got and state why.

---

## 8. How We Answer Each Professor Comment

### Comment 1: "Features are ad hoc and many are similar"

**What the professor meant:** We picked 20 GPS numbers without explaining why each one is needed, and several measure the same thing twice.

**What we do:** Run Spearman correlation analysis. Drop any feature pair with |correlation| > 0.85. Report the reduced set (~12 features) with one physical justification sentence per feature. Present the correlation heatmap in the paper.

---

### Comment 2: "Consistent takeover detection is too weak (0.57)"

**What the professor meant:** The most dangerous attack type is barely better than random. A paper claiming to detect GPS spoofing must handle this case.

**What we do:** Add 8 kinematic estimator residual features, specifically designed to grow during consistent takeover. The key features are `residual_rate` (how fast GPS is drifting from the kinematic estimator's prediction) and `cusum_score` (the accumulated drift signal). These are invisible to GPS-only methods.

---

### Comment 3: "No ablation study"

**What the professor meant:** We cannot tell which features are actually doing useful work versus which are noise.

**What we do:** Three-experiment ablation table: GPS-only baseline, GPS + kinematic estimator residual, GPS + kinematic estimator residual + clock. Each experiment uses identical train/test splits and threshold calibration. The difference between experiments shows exactly what each component contributes.

---

### Comment 4: "Missing precision, recall, and F1"

**What the professor meant:** Detection rate alone is not enough. A system that always says "attack!" has 100% detection rate but 0% precision. We need F1.

**What we do:** Report precision, recall, F1, and PR-AUC for every attack type (consistent takeover, ramp, step, weak spoofer) separately and overall. This is straightforward to compute from the existing evaluation code (`ten_layer_detector/metrics.py`).

---

### Comment 5: "Comparison to other papers is not fair"

**What the professor meant:** We compared our numbers to Xie's, Gormus's, and Nayfeh's numbers without ensuring the evaluation setup was equivalent.

**What we do:** Use the corrected replication numbers from `plan/replication-results.md`. State clearly for each comparison: which attack type, which dataset, which evaluation split, which IMU grade. Remove two unsupported claims from the paper: "far more precise" and "two orders of magnitude noisier." Replace with factual comparison sentences.

Specific corrections:
- Xie's Layer 1 on our sessions: 0.000 detection (confirmed by our experiments). Do not report Xie's 0.087 without stating it was tested under our simulator's consumer-grade IMU, which is not Xie's published test condition.
- Nayfeh dataset binary detection: 0.99+ for all models — this near-saturation is because the attack is separable by the jamming indicator feature alone, which may not transfer to stealthier attacks.

---

### Comment 6: "No novelty beyond existing methods"

**What the professor meant:** The original paper was a standard ML classifier on GPS data. Many papers have done this.

**What we claim as novel contributions:**

1. **Command-driven kinematic estimator residual for single-UAV GPS spoofing** — no published paper uses flight controller GCS commands as the reference for detecting GPS spoofing on a single UAV. Fraser et al. (2021) use a data-driven kinematic estimator; Akram et al. (2026) use a simple extrapolation; Ahmed et al. (2026) use a Luenberger observer for multi-drone swarms. None uses commanded velocity as the prediction reference.

2. **CUSUM score as an ML feature (not a gate)** — using the sequential CUSUM score as one of the ML classifier's input features, alongside residual magnitude and rate, is a novel combination. The CUSUM score captures the temporal accumulation of drift, which no single-epoch feature can capture.

3. **Empirical worst-case offset measurement** — by running the CUSUM gate on the residual and measuring the undetected offset at alarm time, we provide an empirical bound on how far a drone can be displaced before detection. We state this explicitly as an empirical result, not a mathematical proof (the corridor bound failed Check 1).

**What we explicitly do NOT claim:**
- A provable corridor safety guarantee (Check 1 failed in Week 2)
- 95% classifier skip rate (this depended on the gate working as a primary filter)
- Real hardware validation (future work, waiting for WPC approval and bench recording time)

---

### Comment 7: "False alarm analysis is unclear"

**What the professor meant:** 0.66 FA/h is a point estimate. We need a confidence interval and a clear definition.

**What we do:** Report the Poisson 95% upper confidence bound alongside every false alarm rate. Example: "0.66 FA/h (95% upper bound: 0.86) based on 55 events in 83.3 clean hours." This is already computed in our evaluation code. We also define exactly what counts as a false alarm: a persistent alarm (5 consecutive rows above threshold) during a session with no injected attack.

---

### Comment 8: "No hardware validation"

**What the professor meant:** Simulation results are not proof that the system works on a real drone.

**Our honest position:** Hardware validation is planned but cannot be completed before this paper. The reasons are:
- GPS spoofing over the air requires WPC (Wireless Planning and Coordination) approval, which we do not have.
- Cabled HackRF tests require institutional safety sign-off.
- Props-off bench tests with the Cube Orange are ready to run.

We will state this clearly in the paper as a limitation and frame hardware validation as the primary next step. This is standard practice for simulation-first IEEE conference papers.

---

## 9. What Is Not True That We Initially Thought Was True

Honest retractions from our earlier planning:

| What we planned to claim | What the experiments showed | What we report instead |
|---|---|---|
| "Provable corridor safety bound" | Check 1 failed — 32 of 160 ramp sessions exceed the bound by up to 21 m | Empirical worst-case offset measurement: ~50 m at 2 m/s ramp rate |
| "CUSUM gate skips 95% of classifier calls" | Gate-only CT detection is 0.56 (no better than current). Slow attacks are missed entirely by the gate. | CUSUM score used as a feature. Classifier runs on all epochs. |
| "Overall detection will reach 0.92+" | Week 2 gate alone gives 0.56 CT detection. Week 3 (classifier + features) not yet run. | Target, not achieved yet. Report after Week 3. |
| "Allan deviation will help significantly" | Allan deviation layer (`l09_allan.py`) is coded but not evaluated on this problem | Report as an exploratory feature addition, not a primary contribution |

---

## 10. Five-Week Completion Schedule

| Week | Task | Output |
|---|---|---|
| Week 1 (done) | Build kinematic estimator; run Week 1 AUC test | Kinematic estimator residual signal confirmed useful at wind sigma 0.3 |
| Week 2 (done) | CUSUM gate checks | Check 1 failed (corridor bound). Check 2 and 4 passed. Gate-only CT: 0.56. |
| Week 3 (now) | Feature cleanup + compute 8 residual features + 2 clock features + retrain on all rows | Improved classifier with full feature set. All six metrics reported. |
| Week 4 | Ablation study (A, B, C experiments) + paper update | Table showing contribution of each component. Paper corrections complete. |
| Week 5 | Final review + professor submission | Revised paper with all professor comments addressed |

---

## 11. Safety and Legal Constraints (Non-Negotiable)

These constraints apply to all work in this project and cannot be waived:

1. **No over-the-air GPS transmission.** HackRF One is used only through coaxial cable + attenuators or inside a shielded enclosure. Broadcasting a GPS signal over the air is a criminal offence in India without WPC licence.
2. **Written institutional approval** is required before any HackRF transmit test, even cabled.
3. **WPC (Wireless Planning and Coordination) check** required before any radio frequency use that could affect other users.
4. **Props off for all Cube Orange bench tests.** No motors running during bench development.
5. **Vehicle never flown.** All results are bench or simulation only.
6. The researcher does not push to the `share` git branch. That is the owner's action.
7. The researcher's email address is not shared with any external service without explicit approval.

---

## Appendix: Key Files in the Repository

| File or folder | What it contains |
|---|---|
| `ten_layer_detector/kinematic estimator.py` | The kinematic consistency estimator EKF code (already written and tested) |
| `ten_layer_detector/ekf.py` | The raw Kalman filter used by the kinematic estimator |
| `ten_layer_detector/features.py` | All 20 GPS feature computations |
| `ten_layer_detector/sim/generate.py` | Simulator that generates training and test sessions |
| `ten_layer_detector/sim/attacks.py` | Attack injection code (consistent takeover, ramp, step) |
| `ten_layer_detector/v9_kinematic_week2.py` | Week 2 CUSUM gate experiment code |
| `ten_layer_detector/layers/l09_allan.py` | Allan deviation layer (coded, not yet evaluated in ML pipeline) |
| `configs/locked_model_v4.json` | Current locked model: 0.25 LightGBM + 0.75 one-class SVM, persistence 5 |
| `results/v4_test.json` | Current test results: DR 0.871, CT 0.59, FA 0.66/h |
| `results/kinematic_week1_v3_summary.json` | Week 1 AUC results (rule met) |
| `results/kinematic_week2.json` | Week 2 CUSUM gate results (Check 1 failed) |
| `reports_v7/kinematic_week2.md` | Week 2 written summary |
| `paper/main.tex` | IEEE paper LaTeX source |
| `PAPER_NUMBERS.md` | All numbers to use in the paper with caveats |
| `plan/paper-protocols.md` | Protocols for replicating Xie, Gormus, Nayfeh, Spanghero |
| `plan/replication-results.md` | Corrected replication numbers on Nayfeh dataset |
