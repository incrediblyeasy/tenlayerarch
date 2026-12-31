"""Reduced paired comparison (memory-safe): B0 (our full detector), N1 (receiver-only LightGBM),
X2 (Kalman innovation). Scores the validation and weak-spoofer sessions only, saves each attacked
session's detection, then runs a paired bootstrap and an exact McNemar test on the same sessions.

    python -m ten_layer_detector.v6_paired
Writes results/v6_paired.json. Validation only; no sealed set is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from .baselines import nayfeh_gnss_only
from .config import ProjectConfig
from .layers.base import is_clean_session, persistent_alarm
from .metrics import fa_target_threshold
from .r2_run import fit_arm, load_split, reset_ids_of, three_way
from .splits import session_type
from .v4_a3a4 import build, chosen_cols
from .v4_a2 import load_splits as load_v4_splits
from .v4_study import Rule, calibrate_rule, session_scores
from .v6_run import evaluate_alarms, alarms_from_scores


def detected_map(alarms, split, reset_ids):
    """session id -> (detected, session type) for attacked sessions."""
    res = evaluate_alarms(alarms, split, reset_ids)
    types = {str(s["session_id"].iloc[0]): session_type(s) for s, _ in split.items if not is_clean_session(s)}
    return {sid: (bool(d), types[sid]) for sid, d in res["detected"].items()}


def paired(a: dict, b: dict, label: str, n_boot=5000, seed=0):
    sids = sorted(set(a) & set(b))
    x = np.array([a[s][0] for s in sids], dtype=float)
    y = np.array([b[s][0] for s in sids], dtype=float)
    diff = x - y
    rng = np.random.default_rng(seed)
    boots = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(n_boot)])
    n_ab = int(((x == 1) & (y == 0)).sum())
    n_ba = int(((x == 0) & (y == 1)).sum())
    p = binomtest(n_ab, n_ab + n_ba, 0.5).pvalue if n_ab + n_ba else 1.0
    return {"comparison": label, "n_sessions": len(sids), "detect_a": float(x.mean()), "detect_b": float(y.mean()),
            "diff": float(diff.mean()), "diff_ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
            "a_only": n_ab, "b_only": n_ba, "mcnemar_exact_p": float(p)}


def main():
    cfg4 = ProjectConfig.load("configs/sim_v4.json").detector
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    _, v4splits, _ = load_v4_splits(cfg4)
    cols = chosen_cols(v4splits)
    d, tr, ca, va = three_way("datasets/sim_b6_val", cfg)
    dw, weak = load_split("datasets/sim_b6_weakval", cfg)
    sets = {"val": (va, reset_ids_of(d)), "weak": (weak, reset_ids_of(dw))}
    out = {"sets": {}}

    # B0: our full detector (same as v6 B0)
    scorer, rule = fit_arm(cols, tr, ca, cfg)
    b0 = {}
    for name, (sp, rid) in sets.items():
        sc = session_scores(scorer, sp)
        b0[name] = detected_map(alarms_from_scores(sc, rule.thr, 5, sp), sp, rid)
    del scorer

    # N1: receiver-only LightGBM (same split and calibration)
    n1cols = nayfeh_gnss_only.columns(cols)
    n1 = build("M1_lightgbm", n1cols, (tr, ca), cfg)
    n1_thr = calibrate_rule(n1, Rule(cfg=cfg, kind="persistence", k=5), ca).thr
    n1m = {}
    for name, (sp, rid) in sets.items():
        sc = session_scores(n1, sp)
        n1m[name] = detected_map(alarms_from_scores(sc, n1_thr, 5, sp), sp, rid)
    del n1

    # X2: Kalman innovation, single statistic, native decision, same clean-event budget
    col = "x2_nis_window"
    cal_sc, hours = [], 0.0
    for (s, f), a in zip(ca.items, ca.active):
        if is_clean_session(s):
            v = f[col].to_numpy(float).copy()
            v[~a] = -np.inf
            cal_sc.append(v)
            hours += a.sum() * 0.1 / 3600.0
    start = float(np.percentile(np.concatenate([v[np.isfinite(v)] for v in cal_sc]), 99.9))
    x2_thr = fa_target_threshold(cal_sc, hours, start, cfg.fa_per_hour_target, 1)
    x2m = {}
    for name, (sp, rid) in sets.items():
        al = []
        for (s, f), a in zip(sp.items, sp.active):
            v = f[col].to_numpy(float).copy()
            v[~a] = -np.inf
            al.append(persistent_alarm(v, x2_thr, 1))
        x2m[name] = detected_map(al, sp, rid)

    results = []
    for name in sets:
        out["sets"][name] = {"B0_sessions": len(b0[name]), "N1_sessions": len(n1m[name]), "X2_sessions": len(x2m[name])}
        for label, other in (("B0 vs N1", n1m[name]), ("B0 vs X2", x2m[name])):
            r = paired(b0[name], other, f"{name}: {label}")
            ct = {k: v for k, v in b0[name].items() if v[1] == "consistent_takeover"}
            r_ct = paired({k: b0[name][k] for k in ct}, {k: other[k] for k in ct if k in other},
                          f"{name}: {label} (consistent takeover only)")
            results += [r, r_ct]
    out["results"] = results
    out["thresholds"] = {"B0": float(rule.thr), "N1": float(n1_thr), "X2": float(x2_thr)}
    Path("results/v6_paired.json").write_text(json.dumps(out, indent=2))
    for r in results:
        print(f"{r['comparison']:42s} n={r['n_sessions']:4d}  B0 {r['detect_a']:.3f}  other {r['detect_b']:.3f}  "
              f"diff {r['diff']:+.3f} CI [{r['diff_ci95'][0]:+.3f}, {r['diff_ci95'][1]:+.3f}]  "
              f"B0-only {r['a_only']} other-only {r['b_only']}  McNemar p={r['mcnemar_exact_p']:.3g}", flush=True)
    print("wrote results/v6_paired.json", flush=True)


if __name__ == "__main__":
    main()
