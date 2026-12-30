"""Hold-out false-alarm check for the locked v4 detector on a fresh clean set.

    python -m ten_layer_detector.v4_fa_clean --clean datasets/sim_fa_clean_999000 \
        --out results/fa_clean_999000.json

What it does (no refitting on the new data):
  1. Rebuilds the locked primary, M2_ensemble_0.25 on S_v3 features, on the TRAIN split of
     datasets/sim_v4_val (same split_three_way call as the locked pipeline).
  2. Calibrates the persistence k=5 threshold on the CALIBRATION split of datasets/sim_v4_val.
  3. Scores the clean set with those frozen thresholds and counts false alarms per hour,
     with the exact 95% upper bound from fa_ci.

It never reads sim_v4_test, sim_v4_weaktest, or any other sealed set, and it does not
use the clean set for any choice.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import ProjectConfig
from .splits import split_three_way
from .v4_a3a4 import build
from .v4_study import Data, Rule, Split, calibrate_rule, fa_ci, feature_sets, measure, session_scores

LOCKED_PRIMARY = "M2_ensemble_0.25"
LOCKED_COLUMNS = "S_v3"
WORKERS = 2  # the default of 20 ran the Jetson out of memory during feature computation


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--clean", default="datasets/sim_fa_clean_999000")
    a.add_argument("--val", default="datasets/sim_v4_val")
    a.add_argument("--out", default="results/fa_clean_999000.json")
    args = a.parse_args()

    cfg = ProjectConfig.load("configs/sim_v4.json").detector

    # Step 1-2: fit and calibrate on sim_v4_val only.
    dv = Data(args.val, cfg, workers=WORKERS)
    pick = lambda ss: Split([(s, dv.feats[dv.by_id[id(s)]]) for s in ss], cfg)
    tr_s, ca_s, _ = split_three_way(dv.sessions, cfg.train_fraction, cfg.calibration_fraction, seed=cfg.split_seed)
    tr, ca = pick(tr_s), pick(ca_s)
    cols = feature_sets(list(tr.items[0][1].columns))[LOCKED_COLUMNS]
    splits = (tr, ca)
    scorer = build(LOCKED_PRIMARY, cols, splits, cfg)
    rule = calibrate_rule(scorer, Rule(cfg=cfg, kind="persistence", k=cfg.persistence_k), ca)

    # Step 3: score the fresh clean set with the frozen rule.
    d = Data(args.clean, cfg, workers=WORKERS)
    clean = Split(list(zip(d.sessions, d.feats)), cfg)
    summ, _ = measure(session_scores(scorer, clean), clean, rule)

    result = {
        "primary": LOCKED_PRIMARY,
        "columns": LOCKED_COLUMNS,
        "rule": rule.label,
        "threshold": float(rule.thr),
        "fit_data": args.val,
        "clean_data": args.clean,
        "n_sessions": len(d.sessions),
        "fa_events": int(summ["fa_events"]),
        "clean_hours": float(summ["clean_hours"]),
        "fa_per_hour": float(summ["false_alarms_per_hour"]),
        "fa_upper95": fa_ci(summ["fa_events"], summ["clean_hours"]),
        "target_per_hour": float(cfg.fa_per_hour_target),
        "accept_upper_bound_le_1": bool(fa_ci(summ["fa_events"], summ["clean_hours"]) <= 1.0),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2, default=float))
    print(json.dumps(result, indent=2, default=float), flush=True)


if __name__ == "__main__":
    main()
