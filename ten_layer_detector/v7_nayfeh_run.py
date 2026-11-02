"""Nayfeh-method comparison on validation data (configs/nayfeh_v7_plan.json).

    python -m ten_layer_detector.v7_nayfeh_run OUT_DIR

Uses sim_v4_val (train / calibration / validation by session), sim_v4_weakval and sim_v4_fahold only.
Never reads sim_v4_test or sim_v4_weaktest. Writes OUT_DIR/nayfeh_val.json (updated after every arm).
The report is built from that file by make_nayfeh_report.py.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from .baselines.nayfeh_full import CLASSIFIERS, D1_FEATURES, D2_FEATURES, MISSING, NayfehScorer, nayfeh_split
from .config import ProjectConfig
from .v4_a2 import load_splits
from .v4_a3a4 import rule_kw
from .v4_study import Rule, calibrate_rule
from .v7_run import evaluate_arm


def row_level(scorer, split):
    """The classifier's own 0.5 decision on the active rows of a split (paper's DR / FAR / MDR, Eqs. 1-6)."""
    tp = fp = tn = fn = 0
    for (s, f), act in zip(split.items, split.active):
        y = s["label"].to_numpy()[act]
        p = scorer.predict(f[scorer.cols].to_numpy(dtype=float)[act])
        tp += int(np.sum((p == 1) & (y == 1))); fn += int(np.sum((p == 0) & (y == 1)))
        fp += int(np.sum((p == 1) & (y == 0))); tn += int(np.sum((p == 0) & (y == 0)))
    n = tp + fp + tn + fn
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "accuracy": (tp + tn) / n, "detection_rate": tp / (tp + fn) if tp + fn else float("nan"),
            "far": fp / (fp + tn) if fp + tn else float("nan"), "mdr": fn / (tp + fn) if tp + fn else float("nan")}


def main():
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "nayfeh_val.json"
    cfg = ProjectConfig.load("configs/sim_v4.json").detector
    _, splits, _ = load_splits(cfg)
    nsplits = tuple(nayfeh_split(s) for s in splits)
    tr, ca = nsplits[0], nsplits[1]
    print("sessions: train", len(tr.items), "cal", len(ca.items), "val", len(nsplits[2].items), "weak", len(nsplits[3].items), "fahold", len(nsplits[4].items), flush=True)
    kw = rule_kw("persistence_k5")
    res = {"arms": {}, "meta": {"d1_features": D1_FEATURES, "d2_features": D2_FEATURES, "missing": MISSING, "train_rows": 26000}}
    arms = [(f"N1_{c}", c, 1, False) for c in CLASSIFIERS] + [(f"N2_{c}", c, 2, False) for c in CLASSIFIERS] + [("N2_DT_code", "DT", 2, True)]
    for label, clf, ds, code in arms:
        t0 = time.perf_counter()
        scorer = NayfehScorer(clf, ds, cfg, 0, code).fit(tr)
        t_fit = time.perf_counter() - t0
        rule = calibrate_rule(scorer, Rule(cfg=cfg, **kw), ca)
        r = evaluate_arm(scorer, rule, nsplits)
        r["row_level_val"] = row_level(scorer, nsplits[2])
        r["fit_seconds"], r["total_seconds"] = t_fit, time.perf_counter() - t0
        res["arms"][label] = r
        print(label, f"det {r['val']['detection']['rate']:.3f} ct {r['val']['consistent_takeover']['rate']:.2f} p90 {r['val']['delay_p90_s']:.1f} weak {r['weak']['detection']['rate']:.3f} "
              f"FA {r['fahold']['fa_per_hour']:.2f} (upper {r['fahold']['upper95']:.2f}) row-acc {r['row_level_val']['accuracy']:.3f} [{r['total_seconds']:.0f}s]", flush=True)
        out_json.write_text(json.dumps(res, indent=2, default=float))


if __name__ == "__main__":
    main()
