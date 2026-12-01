# Implementation Plan: Removing "Digital Twin" Terminology from Codebase & Clean Git Commit

## 1. Objective & Invariants
* **Goal:** Eliminate all occurrences of `"digital twin"` and `"twin"` (case-insensitive) across Python source modules, test suites, configuration files, documentation, and root markdown artifacts, standardizing on `"kinematic"` / `"kinematic_consistency"`.
* **Result Preservation Guarantee:** Zero algorithmic logic, random seeds, model weights, or numeric outputs change. Every locked configuration and test suite (`pytest tests/`) must produce identical results before and after refactoring.
* **Historical Artifact Policy:** Frozen JSON result dumps under `results/` (e.g., `results/twin_week*.json`) may either be renamed with a backward-compatible loader or left untouched if cited as historical experimental logs, while all active code, configs, docs, and manuscript files are completely sanitized.

---

## 2. File & Directory Renaming Map (`git mv`)

Execute these renames using `git mv` so Git preserves full file history:

### A. Core Package (`ten_layer_detector/`)
| Current Path | New Path |
| :--- | :--- |
| `ten_layer_detector/twin.py` | `ten_layer_detector/kinematic.py` |
| `ten_layer_detector/twin_features.py` | `ten_layer_detector/kinematic_features.py` |
| `ten_layer_detector/v9_twin_week1.py` | `ten_layer_detector/v9_kinematic_week1.py` |
| `ten_layer_detector/v9_twin_week2.py` | `ten_layer_detector/v9_kinematic_week2.py` |
| `ten_layer_detector/v9_twin_week3.py` | `ten_layer_detector/v9_kinematic_week3.py` |
| `ten_layer_detector/v9_twin_followup.py` | `ten_layer_detector/v9_kinematic_followup.py` |

### B. Configuration Files (`configs/`)
| Current Path | New Path |
| :--- | :--- |
| `configs/twin_week1_plan.json` | `configs/kinematic_week1_plan.json` |
| `configs/twin_week1_amend1.json` | `configs/kinematic_week1_amend1.json` |
| `configs/twin_week1_amend2.json` | `configs/kinematic_week1_amend2.json` |
| `configs/twin_week2_plan.json` | `configs/kinematic_week2_plan.json` |
| `configs/twin_week3_plan.json` | `configs/kinematic_week3_plan.json` |
| `configs/twin_week3_followup_plan.json` | `configs/kinematic_week3_followup_plan.json` |
| `configs/locked_twin_week3.json` | `configs/locked_kinematic_week3.json` |
| `configs/twin_robust_lag05.json` | `configs/kinematic_robust_lag05.json` |
| `configs/twin_robust_lag15.json` | `configs/kinematic_robust_lag15.json` |
| `configs/twin_robust_wind06.json` | `configs/kinematic_robust_wind06.json` |
| `configs/twin_robust_wind10.json` | `configs/kinematic_robust_wind10.json` |

### C. Documentation & Internal Plans (`docs/` & Root)
| Current Path | New Path |
| :--- | :--- |
| `docs/plans/TWIN_PLAN.md` | `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` |
| `reports_v7/twin_week2.md` | `reports_v7/kinematic_week2.md` |
| `reports_v7/twin_week3_test.md` | `reports_v7/kinematic_week3_test.md` |
| `reports_v7/px4_hybrid_twin_stats.md` | `reports_v7/px4_hybrid_kinematic_stats.md` |

---

## 3. Symbol, Feature, & Text Sanitization Rules

### A. Python Modules, Functions, Classes, & Variables (`ten_layer_detector/` & `tests/`)
1. **Imports:** Update all `from ten_layer_detector.twin import ...` and `from ten_layer_detector.twin_features import ...` statements across `ten_layer_detector/`, `tests/`, and `paper/*.py` to import from `kinematic` and `kinematic_features`.
2. **Identifiers & Docstrings:**
   * `DigitalTwin` / `EKFTwin` $\rightarrow$ `KinematicEstimator` / `EKFKinematicEstimator`
   * `compute_twin_features` / `extract_twin_features` $\rightarrow$ `compute_kinematic_features` / `extract_kinematic_features`
   * `twin_residual` / `twin_pos` / `twin_vel` $\rightarrow$ `kinematic_residual` / `kinematic_pos` / `kinematic_vel`
   * Update all comments, docstrings, CLI `--help` strings, and log messages replacing `"digital twin"` / `"twin"` with `"kinematic consistency estimator"` / `"kinematic"`.
3. **Backward-Compatible Feature/JSON Key Handling:**
   * If any pre-trained serialized model artifact (`configs/locked_model_v4.json`, `configs/locked_stack.json`, or `.joblib`/`.pkl` files) expects legacy column names (`twin_*`), add a lightweight alias mapper in `ten_layer_detector/features.py` / `kinematic_features.py` so serialized models load cleanly without retraining while public feature names and plots display `kinematic_*`.

### B. Root & Markdown Cleanup (`README.md`, `DATASETS.md`, `PAPER_NUMBERS.md`, `STATUS.md`)
1. Replace all occurrences of `"Digital Twin"` and `"twin"` with `"Kinematic Consistency Estimator"` or `"kinematic consistency"` across `README.md`, `DATASETS.md`, `PAPER_NUMBERS.md`, `STATUS.md`, `REMAINING_WORK.md`, `TODO_GAPS.md`, and `docs/`.
2. Remove temporary planning scratch files from the repository root before committing:
   * `ml_paper_1_rescope_event_far_plan.md`
   * `journal_revision_implementation_plan.md`
   * `journal_revision_implementation_plan (1).md`
   * `STATUS_d2c4a355.md`
   * `codebase_kinematic_refactor_plan.md` (delete after execution is verified)

---

## 4. Verification Checklist (Must Pass Before Commit)

1. **Zero-Match Grep Audit:**
   Run case-insensitive search across all active source, test, config, doc, and paper files:
   ```bash
   grep -rnIi "twin" ten_layer_detector/ tests/ configs/ paper/ docs/ README.md DATASETS.md PAPER_NUMBERS.md STATUS.md
   ```
   * **Pass Criterion:** Zero matches in `paper/`, `ten_layer_detector/`, `tests/`, `configs/`, and root markdown files (excluding historical filenames inside `results/` if preserved).
2. **Full Test Suite & Determinism Check:**
   ```bash
   pytest tests/ -v
   ```
   * **Pass Criterion:** 100% of unit and integration tests pass with zero warnings or broken imports.
3. **Paper Asset Check:**
   * Confirm `paper/main.tex`, `paper/abstract.txt`, and `paper/figs/architecture.pdf` contain zero `"twin"` strings and render cleanly.

---

## 5. Git Staging & Commit Workflow

Once all checks in Section 4 pass, execute a clean, atomic Git commit:

```bash
# 1. Inspect repository status and verify .gitignore excludes data/*, __pycache__, .pytest_cache, and *.zip
git status

# 2. Remove temporary scratch files from tracking/working tree if untracked
rm -f "journal_revision_implementation_plan (1).md" ml_paper_1_rescope_event_far_plan.md codebase_kinematic_refactor_plan.md

# 3. Stage all renames, refactored code, updated configs, and paper updates
git add -A

# 4. Verify staged diff contains no unintended binary artifacts or large datasets
git diff --cached --stat

# 5. Commit with a clear, descriptive message
git commit -m "Refactor: standardize kinematic consistency terminology and add event-based FAR metric"
```