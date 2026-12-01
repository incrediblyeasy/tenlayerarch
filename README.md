# Ten-Layer GNSS Spoofing Detector for UAVs

Detects GPS/GNSS spoofing on drones from receiver signals, inertial and barometer data, and ground-station velocity
commands. A LightGBM model on 26 engineered features raises an alarm when its score stays above a calibrated
threshold for five samples in a row. The threshold is set to 0.5 false alarms per hour on clean calibration flights.

**Everything reported here comes from simulated flights, except one 77-second real-GPS PX4 log with injected
attacks.** Clock, sensor and spoofer parameters are assumptions until calibrated on hardware.

## Try it

```bash
python -m pip install -e .                 # or: pip install -r requirements.txt
python -m pytest tests -q                  # about 1 minute

python -m demo.server                      # interactive demo, then open http://127.0.0.1:8765
python dashboard/build_dashboard.py        # results dashboard -> dashboard/index.html (open in a browser)
```

**The demo** trains the locked recipe on first start (about 20 s with the project's `datasets/`; about 3 minutes on a shared copy without them, where it simulates a smaller training set first, so its threshold and scores differ slightly from the paper's), simulates a flight with an attack you choose, and
shows the true and GPS-reported path next to the detector score and alarm. You can also upload your own flight as CSV.

## Main results (sealed simulated test sets, 95% intervals in the paper)

| Method | Attacks detected | Slow takeovers detected | False alarms / h | Alarms that were false |
|---|---|---|---|---|
| Ours, default (test set 4) | 96.6% | 81% | 1.10 | 4.1% |
| Ours, tuned (test set 4) | 95.2% | 79% | 0.82 | 3.1% |
| Xie [12] features, tuned | 48.9% | 1% | 0.86 | 6.2% |
| Gormus [13] features, tuned | 31.6% | 23% | 2.16 | 20.3% |
| Kalman innovation [14] | 83.8% | 1% | 0.46 | 2.0% |

A two-stage stack with tuned hyperparameters gave no detection gain over the locked LightGBM and is reported as a
negative result. The share of false alarms depends on the clean/attacked session mix of each test set, so compare
false alarms per hour across sets. Full tables: `results/`, `docs/PAPER_NUMBERS.md`, `paper/main.tex`.

## Repository layout

| Path | Contents |
|---|---|
| `ten_layer_detector/` | The package. `sim/` simulator; `layers/` ten detector layers; `features.py`, `kinematic.py`, `kinematic_features.py` feature extraction; `io/` receiver, DataFlash and PX4 ULog readers; `baselines/` re-implementations of methods [12]-[14]; `metrics.py` rates and intervals; `v4_*` to `v9_*` experiment runners, one per pre-registered study |
| `demo/` | Interactive local demo (`engine.py`, `server.py`, `index.html`) |
| `dashboard/` | Results page built from `results/*.json` |
| `configs/` | Plans and locked settings, each committed before the data it produced. Do not edit after a run |
| `results/` | Machine-readable results for every reported number |
| `reports_v7/` and earlier `reports*/` | Human-readable report for each study |
| `paper/` | IEEE paper sources (`main.tex`), figure scripts and figures |
| `tests/` | Unit and behaviour tests |
| `docs/` | `PROVENANCE.md` (what was decided after seeing which result), `PAPER_NUMBERS.md`, `DATASETS.md`, `plans/`, `hardware/`, `notes/` (working notes) |
| `datasets/`, `data/` | Generated simulated data and real flight logs. Not in git |

## Reproducing the experiments

Every study has a plan in `configs/` and a runner in `ten_layer_detector/`, for example:

```bash
python -m ten_layer_detector.world_v4 --out datasets/sim_t3_val --seed <seed> --n-clean 1000 --n-per-attack 15 \
    --quiet-json configs/sim_v5.json --commands-json configs/kinematic_week3_plan.json
python -m ten_layer_detector.v9_kinematic_week3 val     # features, ablation, locks configs/locked_kinematic_week3.json
python -m ten_layer_detector.v9_kinematic_week3 test    # sealed test sets, run once
```

Seeds and the order of decisions are in `docs/PROVENANCE.md`. Sealed test sets were opened once and seeds were never
reused.

## Method in short

1. **Features.** 18 receiver, geometry and clock features (Spearman-pruned) plus 8 kinematic-consistency features.
   The consistency estimator is a Kalman filter driven by IMU acceleration, with the ground-station velocity command
   as its measurement. GNSS only sets the start position and a slow re-anchor.
2. **Model.** LightGBM, trained on simulated clean and attacked sessions.
3. **Decision.** An alarm needs the score above the threshold for `k` consecutive samples.

## Limitations

- Simulation results; one short real flight. A hardware campaign is the main open item.
- The kinematic estimator assumes a command lag and wind level and fails when real wind is about twice the assumed one.
- Baselines [12]-[14] are feature-set variants inside our pipeline, not full re-implementations.
- False-alarm rates vary by about 2x between fresh simulated test sets.

See `docs/notes/` for open items.
