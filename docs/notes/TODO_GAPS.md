# What You Need To Do — Unaddressed Professor Comments
## Ten-Layer GNSS Spoofing Detector — Journal Revision
*Generated 2026-11-25 from ZIP `8a1fb5d8`*

---

## Recommended Day-by-Day Order

```
Day 1    Fig. 1 in draw.io + remove target columns + write Comment 2 limitation text
Day 2–3  Code dual OC-SVM Stage 2 in l10_learned.py
Day 4    Code LightGBM meta-learner Stage 3 in vote.py + run training
Day 5    Run Optuna hyperparameter tuning overnight
Day 6    Run Optuna on baselines + generate SHAP plot + heatmap
Day 7    Generate 3 baseline comparison plots + run Comment 4 generalization experiment
Day 8    Update paper/main.tex — new numbers, new figures, journal format, limitations
```

---

## 🟢 QUICK WINS — Do These Today (No Coding)

---

### Quick 1 — Remove Target Columns from Table IV (1 hour)
**Addresses: Comment 3b**

Open `paper/main.tex`. Find Table IV (ablation table). Delete every cell that says "Target", delete the "Target" column header, and delete any sentence in the text that reads "the target was 0.80" or "the FA/h target is 0.50".

Replace with this note below the table:
```latex
Targets from the pre-registered plan are not shown; all numbers are
empirical measurements with 95\% confidence intervals.
```

---

### Quick 2 — Write Hybrid Limitation Text (2 hours)
**Addresses: Comment 2 (partially — honest disclosure)**

Add this paragraph to `paper/main.tex` Section V-F (Scope and Limitations):

```latex
\textbf{Hybrid dataset attempt.}
We evaluated the trained model (Set~B, LightGBM) on 1{,}176 sessions
constructed from 12 real clean flights of the Nayfeh et al.\ dataset
with simulated consistent-takeover attacks injected onto the real GNSS
stream~\cite{nayfeh2023machine}.
Detection across all sessions was 0.00 (95\,\% Wilson upper bound 0.01).
The failure arises because the Nayfeh dataset does not include
ground-control-station (GCS) command logs or synchronised flight-controller
IMU --- both required to compute the kinematic estimator residual features that drive
consistent-takeover detection.
A meaningful hybrid evaluation therefore requires bench recordings in which
a flight controller, GPS module, GCS command log, and IMU are captured
simultaneously; this is planned as future work.
```

---

### Quick 3 — Redesign Fig. 1 in draw.io (2–4 hours)
**Addresses: Comment 5**

**Step 1:** Go to [app.diagrams.net](https://app.diagrams.net) in your browser.

**Step 2:** Build two panels side by side.

**Left panel — Physical scene:**
- GNSS satellites at top (use satellite icon from search bar)
- Two arrow sets going down: "Authentic RF signals" (solid) and "Spoofed/drifted signals" (dashed, red)
- Ground-based spoofer icon on the left at bottom
- Quadrotor UAV icon in the center
- Inside the UAV box label four components: IMU (Accel/Gyro), Barometer, GNSS Receiver, Flight Controller
- Two diverging dashed paths below UAV: "True Trajectory" (green) and "Spoofed GPS Trajectory" (red)

**Right panel — Detection pipeline (three boxes with arrows):**
```
Box 1: Command-Driven EKF Kinematic estimator
       Inputs: GCS velocity commands, IMU
       Outputs: r_t (residual), NIS_t
         ↓
Box 2: Dual OC-SVMs (clean manifold)
       M_kin: kinematic subspace → d_kin
       M_sig: signal subspace   → d_sig
         ↓
Box 3: LightGBM Meta-Learner
       + M-of-N Persistence Filter
         ↓
       [SPOOFING ALERT]
```

**Step 3:** Export → PDF → save as `paper/figs/architecture.pdf`

**Step 4:** In `paper/main.tex` change:
```latex
\includegraphics[width=0.78\columnwidth]{figs/architecture.png}
```
to:
```latex
\includegraphics[width=0.78\columnwidth]{figs/architecture.pdf}
```

---

## 🔴 BIG TASK 1 — New ML Architecture (Days 2–4)
**Addresses: Comment 1a**

### What to build: 3-Stage Physics-Informed Stacked Architecture

**Stage 1** is already done — the EKF kinematic estimator residual features (set B). Add NIS_t:

**File: `ten_layer_detector/kinematic_features.py`**
Add this feature computation after the existing residual features:
```python
# Normalized Innovation Squared
# NIS_t = r_t^T * S_t^-1 * r_t
# where S_t is the innovation covariance from the EKF
# Simple approximation: NIS = (r_n^2 + r_e^2) / sigma_kinematic^2
# sigma_kinematic estimated as trailing 30s std of residual on clean segment
def compute_nis(residual_n, residual_e, sigma_ref):
    return (residual_n**2 + residual_e**2) / (sigma_ref**2 + 1e-6)
```

**Stage 2 — Dual OC-SVMs**

**File: `ten_layer_detector/layers/l10_learned.py`**
```python
# Define two feature subsets
KIN_FEATURES = [
    'residual_magnitude', 'residual_rate', 'cusum_score',
    'residual_variance_10s', 'imu_vs_gps_accel', 'baro_vs_gps_alt', 'nis'
]
SIG_FEATURES = [
    'cn0_shift_db', 'hdop_change', 'vdop_change',
    'allan_dev_nsps', 'clock_bias_rate_mps'
]

# Train two OC-SVMs on clean rows only
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler

# Fit on clean training rows
oc_kin = OneClassSVM(kernel='rbf', nu=nu_kin, gamma=gamma_kin)
oc_sig = OneClassSVM(kernel='rbf', nu=nu_sig, gamma=gamma_sig)

clean_rows = X_train[y_train == 0]
scaler_kin = StandardScaler().fit(clean_rows[KIN_FEATURES])
scaler_sig = StandardScaler().fit(clean_rows[SIG_FEATURES])

oc_kin.fit(scaler_kin.transform(clean_rows[KIN_FEATURES]))
oc_sig.fit(scaler_sig.transform(clean_rows[SIG_FEATURES]))

# At inference: compute signed distances
d_kin = oc_kin.decision_function(scaler_kin.transform(X[KIN_FEATURES]))
d_sig = oc_sig.decision_function(scaler_sig.transform(X[SIG_FEATURES]))

# Add d_kin, d_sig as new columns to feature matrix
```

**Stage 3 — LightGBM meta-learner with asymmetric weights**

**File: `ten_layer_detector/vote.py`**
```python
import lightgbm as lgb

# Up-weight slow consistent takeover rows
# slow CT = attack_type == 'consistent_takeover' AND drift_rate < 0.15 m/s^2
sample_weight = np.ones(len(y_train))
slow_ct_mask = (y_train == 1) & (drift_rate < 0.15)
sample_weight[slow_ct_mask] = ct_sample_weight  # tuned by Optuna

# Full feature set for meta-learner:
# pruned physical features + d_kin + d_sig
meta_features = pruned_features + ['d_kin', 'd_sig']

meta_lgb = lgb.LGBMClassifier(
    n_estimators=300,
    num_leaves=num_leaves,       # tuned by Optuna
    learning_rate=learning_rate, # tuned by Optuna
    class_weight='balanced'
)
meta_lgb.fit(X_train[meta_features], y_train, sample_weight=sample_weight)

# Replace fixed 0.25/0.75 blend:
# score = meta_lgb.predict_proba(X[meta_features])[:, 1]
```

---

## 🔴 BIG TASK 2 — Hyperparameter Optimization (Day 5)
**Addresses: Comments 1b and 3e**

**Create new file: `ten_layer_detector/optimize_hyperparams.py`**

```python
import optuna
import numpy as np

def objective(trial):
    # --- Parameters to tune ---
    nu_kin    = trial.suggest_float('nu_kin',    0.005, 0.15,  log=True)
    nu_sig    = trial.suggest_float('nu_sig',    0.005, 0.15,  log=True)
    gamma_kin = trial.suggest_float('gamma_kin', 1e-3,  1.0,   log=True)
    gamma_sig = trial.suggest_float('gamma_sig', 1e-3,  1.0,   log=True)
    num_leaves      = trial.suggest_int('num_leaves',      15,  127)
    max_depth       = trial.suggest_int('max_depth',        3,   10)
    learning_rate   = trial.suggest_float('learning_rate', 0.01, 0.2, log=True)
    min_child       = trial.suggest_int('min_child_samples', 10, 100)
    subsample       = trial.suggest_float('subsample',     0.6,  1.0)
    colsample       = trial.suggest_float('colsample_bytree', 0.6, 1.0)
    reg_alpha       = trial.suggest_float('reg_alpha',    1e-4,  1.0, log=True)
    reg_lambda      = trial.suggest_float('reg_lambda',   1e-4,  1.0, log=True)
    ct_weight       = trial.suggest_float('ct_sample_weight', 1.0, 5.0)
    persist_n       = trial.suggest_int('persist_n', 1, 10)
    persist_m       = trial.suggest_int('persist_m', 1, persist_n)

    # --- Train model with these params on train split ---
    # ... (call your existing training pipeline) ...

    # --- Evaluate on validation split ---
    fa_per_hour = compute_fa_per_hour(model, X_fahold, y_fahold)

    # Hard constraint: FA/h must be <= 0.50
    if fa_per_hour > 0.50:
        return 0.0  # infeasible

    pr_auc = compute_pr_auc(model, X_val, y_val)
    return pr_auc

study = optuna.create_study(direction='maximize')
study.optimize(objective, n_trials=100, n_jobs=4)

print("Best params:", study.best_params)
print("Best PR-AUC:", study.best_value)
```

**Also run Optuna on all 3 baselines** (Xie, Gormus, KF-innovation) on the same LOSO splits so the comparison is fair. Add a hyperparameter table to the paper showing the ranges and chosen values for every model.

---

## 🟡 MEDIUM TASK 1 — SHAP Plot + Correlation Heatmap (Day 6)
**Addresses: Comment 1c (completes it)**

**Run this script after training Set B model:**

```python
import shap
import lightgbm as lgb
import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd

# --- SHAP summary plot ---
explainer = shap.TreeExplainer(lgb_model)
shap_values = explainer.shap_values(X_val)
# For binary classification take class 1
sv = shap_values[1] if isinstance(shap_values, list) else shap_values

plt.figure(figsize=(8, 6))
shap.summary_plot(sv, X_val, feature_names=feature_names,
                  show=False, max_display=20)
plt.tight_layout()
plt.savefig('paper/figs/feature_shap.pdf', bbox_inches='tight')
plt.close()

# --- Spearman correlation heatmap ---
corr = X_train[feature_names].corr(method='spearman').abs()
mask = np.triu(np.ones_like(corr, dtype=bool))

fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr, mask=mask, cmap='RdYlGn_r', vmin=0, vmax=1,
            annot=False, ax=ax,
            cbar_kws={'label': 'Spearman |ρ|'})
# Highlight the 2 dropped pairs
ax.set_title('Pairwise Spearman |ρ| — 18 retained features')
plt.tight_layout()
plt.savefig('paper/figs/feature_heatmap.pdf', bbox_inches='tight')
plt.close()
```

**Add to `paper/main.tex` Section IV-C**, one sentence per feature group:
```
Receiver signal features (Layers 1–3, 7, 9): capture anomalies in
signal strength, geometry, carrier phase, and clock stability that are
disturbed when a spoofer injects a parallel signal chain.

Cross-sensor features (Layer 5): IMU-vs-GPS acceleration residual and
the command-driven kinematic estimator residual catch the navigation-solution drift
that is the defining signature of a consistent takeover attack.

Physical consistency features (Layer 6): barometer altitude vs GPS
altitude diverges when spoofed position is dragged vertically.
```

---

## 🟡 MEDIUM TASK 2 — Baseline Comparison Plots (Day 7)
**Addresses: Comment 3a**

Check whether `paper/figs/fig_baseline_comparison.pdf` already has 95% CI error bars. If not, update `paper/make_journal_plots.py` to generate these three figures:

**Figure 1 — Grouped bar chart:**
```python
# Groups: Proposed (Set B) | Xie [12] | Gormus [13] | KF-Innovation [14]
# Bars per group: overall DR, CT DR, slow CT DR, Precision, F1
# Error bars: Wilson 95% CI for detection, Poisson 95% for FA
```

**Figure 2 — PR curves:**
```python
# One PR curve per method, evaluated on CT-only test sessions
# Show PR-AUC in legend
# Use sklearn.metrics.precision_recall_curve
```

**Figure 3 — Detection Delay vs FA/h Pareto:**
```python
# X-axis: FA/h (log scale)
# Y-axis: median detection delay (s)
# One point per method, labeled
# Lower-left corner = best
```

Data is already in `reports_v7/` — you just need to read it and plot.

---

## 🟡 MEDIUM TASK 3 — Comment 4 Justification + Experiment (Day 7)
**Addresses: Comment 4**

**Add this text to `paper/main.tex` Section IV-D:**

```latex
\textbf{Why clean-only training for the OC-SVM.}
A one-class SVM estimates the support of the nominal flight manifold
$\mathcal{X}_{\text{clean}}$ without requiring knowledge of specific attack
parameters. Training a binary SVM on both clean and attacked sessions
would implicitly tune the boundary to the ramp rates seen during training,
degrading generalisation to slower or faster unseen attacks. The Stage~3
LightGBM meta-learner uses both clean and attacked data to learn
discriminative attack signatures, while the OC-SVM provides
parameter-free novelty detection grounded in the physics of normal flight.

\textbf{Why the threshold is calibrated on clean sessions only.}
Calibrating the decision threshold $\tau$ on a clean hold-out set enforces
a Neyman--Pearson false-alarm bound that is independent of the
attacked-to-clean ratio in the training data. Setting $\tau$ on mixed data
would let the threshold absorb class-ratio artefacts and inflate the
apparent detection rate on the training distribution.
```

**Run the generalization experiment** in `ten_layer_detector/v9_kinematic_followup.py`:
```python
# Train on: clean + attacked with drift_rate >= 0.15 m/s^2
# Test on:  clean + attacked with drift_rate in [0.05, 0.10] m/s^2
# Compare:
#   (A) clean-only OC-SVM stacking (current approach)
#   (B) binary SVM trained on clean + spoofed
# Report: CT detection rate gap between A and B on the held-out slow attacks
```

Report the gap in a small table in Section V. Even a 5–10% gap strongly justifies the design choice.

---

## 🟢 QUICK TASK — Journal Format (Day 8)
**Addresses: journal restructuring**

**Change document class in `paper/main.tex`:**
```latex
% Change this line:
\documentclass[conference]{IEEEtran}
% To:
\documentclass[journal]{IEEEtran}
```

**Expand these sections:**

| Section | What to add |
|---|---|
| Section II (Related Work) | 1 paragraph each on Xie [12], Gormus [13], Nayfeh [14]: what they do, what their limits are, how yours differs |
| Section IV-G (new) | "Hybrid Dataset" — describe 3 subsets, report 0% detection result, explain why (no GCS commands in Nayfeh) |
| Section IV-H (new) | "Hyperparameter Optimization" — Optuna method, search ranges table, chosen values |
| Section V | Add fig_baseline_f1_dr, fig_pr_curves, fig_delay_far_tradeoff as new figures |
| Author fields | Replace all placeholder "First Author / Department / email@institution.edu" |
| Spanghero reference | Find actual venue and year — currently says "[Venue and year to be confirmed.]" |
| Acknowledgements | Write acknowledgements — currently "[To be added.]" |

---

## Summary Table

| Comment | Task | Days | Status |
|---|---|---|---|
| 1a — ML novelty | Code 3-stage stacked architecture | 2–3 | ❌ Not started |
| 1b — Ad hoc params | Optuna hyperparameter tuning | 1 + compute | ❌ Not started |
| 1c — Feature justification | SHAP plot + heatmap + text | 1 | ⚠️ Heatmap only |
| 2 — Hybrid dataset | Write honest limitation text | 0.5 | ⚠️ Tried, 0% detection |
| 3a — Comparison plots | Generate 3 figures from existing data | 1 | ⚠️ 1 plot exists |
| 3b — Remove targets | Delete Target column from Table IV | 1 hr | ❌ Not done |
| 3c — Precision/F1/PR-AUC | Already in Table IV | — | ✅ Done |
| 3d — Ablation | Already in Table IV | — | ✅ Done |
| 3e — Hyperparameter tuning | Same as 1b (Optuna) | (shared) | ❌ Not started |
| 4 — Why clean-only OC-SVM | Add text to paper + run experiment | 1 | ❌ Not done |
| 5 — Fig. 1 icons | draw.io redesign | 2–4 hrs | ❌ Not done |
| — | Journal format | 1 | ❌ Not done |

**Start with Quick 1, 2, 3 — these address Comments 3b, 2, and 5 immediately with no coding required.**

---

*All results simulated. No bench or flight data. Hardware phase blocked pending institutional approval.*
