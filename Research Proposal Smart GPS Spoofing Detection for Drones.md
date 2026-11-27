# Research Proposal: Smart GPS Spoofing Detection for Drones

Prepared for professor review — November 2026

---

## &#32;1. The Problem We Are Solving

Drones (UAVs) navigate using GPS. GPS is completely open and unauthenticated — anyone with a cheap radio can broadcast fake GPS signals and trick the drone into thinking it is somewhere else. This is called **GPS spoofing**.

The most dangerous version is a **consistent takeover attack**. The attacker smoothly and slowly shifts the drone's GPS reading so everything looks normal — speed fine, signal strong, satellites look real — but the drone is silently being dragged off course. By the time anyone notices, the drone could be kilometres away or inside a restricted zone.

All existing detectors fail on this attack. That is the gap we are filling.

---

## 2. What Exists Today and Why It Is Not Enough

There are four categories of existing work, and each one falls short in a specific way.

**Pattern-based ML detectors** (like our current LightGBM + SVM): they look at GPS features and ask whether the reading looks normal. A consistent takeover stays within the normal range on purpose. The attacker moves slowly enough to stay undetected.

**Data-driven digital twins** (Fraser et al., Cranfield 2021): they train a model on historical flight logs. Same problem — the twin has no idea what command was just sent to the drone. If the drone was told to fly north and GPS says north, the twin calls it normal even if a spoofer forced it.

**Consensus-based twins** (Ahmed et al. 2026): only work for swarms of multiple drones exchanging information. Fail completely for a single UAV flying alone.

**Car-based detectors** (Akram et al. 2026): designed for cars with a simple position extrapolation. No physics model, no IMU, no barometer. A fixed 1.5 m threshold with no sequential accumulation — misses slow ramps entirely.

The gap: nobody has built a detector for a single UAV that uses commands and physics together, with a sequential test and a provable safety guarantee.

---

## 3. Our Idea — The Three-Layer Detector

Our solution has three layers that work together.

**Layer 1 — The Digital Twin (the reference)** When the ground station sends a command to the drone ("fly north at 5 m/s"), we simultaneously run that same command through a software copy of the drone. This virtual drone uses only things that cannot be spoofed wirelessly: the drone's own IMU (accelerometer and gyroscope), the barometer (altitude), and the magnetometer (heading). It has no GPS at all. It computes where the drone should be based purely on physics and the commands given.

**Layer 2 — The CUSUM Gate (the cheap alarm)** Every moment (10 times per second), we compute the gap between what GPS reports and what the twin predicts. We call this the residual. If GPS is clean, the residual is small noise. If a spoofer is shifting GPS, the residual grows — even in a consistent takeover, because the twin is driven by commands and physics, not GPS.

We feed this residual into a CUSUM test, which accumulates small consistent shifts across many readings. It is essentially free to run. When it exceeds a threshold, it fires a cheap alarm.

**Layer 3 — The ML Classifier (the expensive check)** Only when the cheap alarm fires do we run the full machine learning classifier (our existing LightGBM + SVM with the 20 features, plus 8 new residual-based features). This is the expensive step and it now runs only when something is already suspicious — not on every single reading.

A final logistic regression layer fuses the CUSUM score and the ML score into one decision.

---

## 4. How It Works — Step by Step

**Step 1:** Ground station sends command to drone. Same command goes to the digital twin.

**Step 2:** Twin integrates the command with IMU + barometer readings to predict where the drone should be right now. Call this the twin estimate.

**Step 3:** Compute residual = GPS reported position minus twin estimate. If honest: small noise. If spoofed: grows over time.

**Step 4:** CUSUM accumulates the residual. If the sum exceeds a threshold, raise a cheap alarm.

**Step 5:** On cheap alarm only, run the full ML classifier on 28 features (20 existing + 8 new residual features).

**Step 6:** Fuse CUSUM score + ML score with logistic regression to give a final spoofing probability.

**Step 7:** If final probability exceeds the decision threshold, raise an alert. The autopilot switches to IMU-only dead reckoning until GPS is considered safe again.

---

## 5. Why This Is Novel

Each individual component exists somewhere in the literature. The novelty is in the specific combination, applied to a single UAV, with a provable guarantee.

| What is new | Why it matters |
| --- | --- |
| Command-driven twin with IMU + baro | Makes consistent takeover visible in the residual for the first time |
| CUSUM on twin residual (not raw GPS) | Accumulates physical inconsistency across hundreds of readings |
| Provable corridor safety bound | Undetected offset is bounded; drone cannot be silently dragged outside the safety zone |
| Skip rule with formal cost bound | Expensive ML runs only on cheap alarms; 95%+ of readings skip the classifier |

No paper we have found combines all four for a single UAV.

---

## 6. What We Will Build and Test

**What we build (simulation only at this stage):**

1. EKF-based digital twin (Extended Kalman Filter fusing IMU + barometer + commands)
2. CUSUM gate on the twin residual
3. 8 new features extracted from the residual (magnitude, rate of change, direction, CUSUM score at alarm time)
4. Retrained LightGBM + SVM classifier with the new features added
5. Logistic regression fusion layer

**Four simulation checks we must pass:**

1. The largest undetected GPS offset across all test seeds stays within the predicted corridor bound
2. Clean false alarms per hour stay below 1.0
3. Consistent takeover detection rate rises above 0.80 (currently 0.57 and falls to 0.38 without one feature)
4. The fraction of readings that reach the expensive classifier is below 5%

If all four pass, the main claims of the paper are verified in simulation. Real hardware testing comes after.

---

## 7. Expected Results

If the twin drifts slowly enough (which we expect from barometer re-anchoring every few seconds), we expect:

- Overall detection rate: above 0.92 (current: 0.871)
- Consistent takeover detection: above 0.80 (current: 0.57)
- False alarms per hour: below 1.0 (current: 0.66, upper bound 0.86)
- Classifier called on less than 5% of all readings
- Undetected offset bounded below the corridor margin

The corridor bound is the key result. It converts "we detect most attacks" into "we can prove the drone stays in its zone."

---

## 8. Timeline

| Week | Task |
| --- | --- |
| Week 1 | Build and test EKF twin in simulator; verify residual grows on consistent takeover |
| Week 2 | Add CUSUM gate; run simulation checks 1 and 2; tune k\_ref and threshold |
| Week 3 | Extract 8 new features; retrain classifier; run checks 3 and 4 |
| Week 4 | Add fusion layer; run full evaluation; write results section of paper |
| Week 5 | Complete paper draft; address professor comments; prepare submission |

All work is simulation-only. No over-the-air transmission. Hardware testing is a future phase after simulation results are solid.
