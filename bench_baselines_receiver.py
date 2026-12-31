"""Memory and computation cost of the receiver-only baselines on the same 14 features.

Methods: Nayfeh LR, Nayfeh DT, Gormus-style XGBoost (defaults), our receiver-only LightGBM (defaults).
Timing and size only; accuracy is in compare_receiver.py.

Usage (run from any folder; pass the Nayfeh 'Collected dataset' folder):
  python3 bench_baselines_receiver.py --data "/path/to/gps_spoofing_detection/Collected dataset" --out cost_baselines.json

Measures per method:
  model_size_kb        pickled model size
  fit_seconds          time to fit on the full training split (one run)
  predict_ms_per_row   median over 5 repeats, batch of the Testing folder
  peak_mb              peak resident memory of a FRESH process that loads the model and scores one row
                       (includes the libraries the model needs; a 'libraries only' baseline is also reported)
"""
from __future__ import annotations

import argparse
import json
import pickle
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

FEATURES = ["s_variance_m_s", "c_variance_rad", "epv", "hdop", "vdop", "noise_per_ms", "jamming_indicator",
       "vel_m_s", "vel_n_m_s", "vel_e_m_s", "vel_d_m_s", "cog_rad", "satellites_used"]


def make(name):
    import lightgbm as lgb
    import xgboost as xgb
    if name == "Nayfeh LR":
        return LogisticRegression(penalty=None, solver="newton-cg", max_iter=904)
    if name == "Nayfeh DT":
        return DecisionTreeClassifier(criterion="entropy", max_depth=394, min_samples_split=489,
                                      min_samples_leaf=39, ccp_alpha=0.00114064, random_state=0)
    if name == "Gormus XGB":
        return xgb.XGBClassifier(eval_metric="logloss", random_state=0, n_jobs=2)
    if name == "Ours LGBM":
        return lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=31, random_state=0,
                                  n_jobs=2, verbose=-1)
    raise ValueError(name)


CHILD = r"""
import pickle, sys, json
from pathlib import Path
mp = sys.argv[1]
n = int(sys.argv[2])
def hwm():
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith('VmHWM:'):
            return float(line.split()[1]) / 1024.0
    return -1.0
if mp == 'none':
    import lightgbm, xgboost, sklearn  # libraries only, no model
else:
    model = pickle.loads(Path(mp).read_bytes())
    import numpy as np
    x = np.zeros((1, n))
    model.predict(x)
print(json.dumps({'peak_mb': round(hwm(), 1)}))
"""


def peak_mb(model_path: str) -> float:
    out = subprocess.run([sys.executable, "-c", CHILD, model_path, str(len(FEATURES))], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError("child process failed:\n" + out.stderr[-2000:])
    return json.loads(out.stdout.strip().splitlines()[-1])["peak_mb"]


def load(base: Path, folder: str) -> pd.DataFrame:
    c = pd.read_excel(base / folder / "Clean.xlsx")
    a = pd.read_excel(base / folder / "Attack.xlsx")
    c["label"] = 0
    a["label"] = 1
    return pd.concat([c, a], ignore_index=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="cost_baselines.json")
    args = ap.parse_args()
    base = Path(args.data)

    tr = load(base, "Training & Validation")
    te = load(base, "Testing")
    sc = StandardScaler().fit(tr[FEATURES].values.astype(float))
    Xtr = sc.transform(tr[FEATURES].values.astype(float))
    ytr = tr["label"].values
    Xte = sc.transform(te[FEATURES].values.astype(float))
    n_te = len(Xte)

    results = {"libraries_only": {"peak_mb": peak_mb("none")}}
    print(f"libraries only peak {results['libraries_only']['peak_mb']} MB", flush=True)

    with tempfile.TemporaryDirectory() as d:
        for name in ["Nayfeh LR", "Nayfeh DT", "Gormus XGB", "Ours LGBM"]:
            clf = make(name)
            t0 = time.perf_counter()
            clf.fit(Xtr, ytr)
            fit_s = time.perf_counter() - t0

            times = []
            for _ in range(5):
                t0 = time.perf_counter()
                clf.predict(Xte)
                times.append((time.perf_counter() - t0) / n_te * 1000.0)

            mp = str(Path(d) / (name.replace(" ", "_") + ".pkl"))
            Path(mp).write_bytes(pickle.dumps(clf))
            size_kb = Path(mp).stat().st_size / 1024.0
            pk = peak_mb(mp)

            results[name] = {
                "model_size_kb": round(size_kb, 1),
                "fit_seconds": round(fit_s, 2),
                "predict_ms_per_row_median": round(float(np.median(times)), 5),
                "peak_mb_fresh_process": pk,
            }
            print(f"{name:12s} size {size_kb:8.1f} KB  fit {fit_s:6.2f} s  "
                  f"predict {np.median(times):.5f} ms/row  peak {pk} MB", flush=True)

    results["test_rows"] = n_te
    results["features"] = FEATURES
    Path(args.out).write_text(json.dumps(results, indent=2))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
