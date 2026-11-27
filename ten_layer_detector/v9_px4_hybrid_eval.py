"""Frozen-model evaluation on data/px4_hybrid/ (configs/px4_hybrid_eval_plan.json).

    python -m ten_layer_detector.v9_px4_hybrid_eval
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import load_sessions
from .features import compute_features
from .v4_study import Rule, Split, calibrate_rule
from .v9_stack import B, LOCKF, Stack
from .v9_kinematic_week3 import CFG, extra_metrics, load, splits_from
from .kinematic_features import CLOCK_FEATURES, KINEMATIC_FEATURES, kinematic_features

PLAN = json.loads(Path("configs/px4_hybrid_eval_plan.json").read_text())
DIVERGENT = ("834bb031", "bb622592", "d146fd4e", "ec6f3963")
ZERO_FILL = ["cn0_shift_db", "cn0_std_drop_db", "clk_innov_ns", "clk_drift_step_nsps", "allan_dev_nsps", "lock_reset", "code_carrier_m", "cn0_rise_db", "const_diff_m", "clock_bias_rate_mps"]
A_NAMES = [c for c in B if c not in KINEMATIC_FEATURES and c not in ZERO_FILL] + ["imu_att_resid_mps2"]


def features_for(f: pd.DataFrame) -> pd.DataFrame:
    base = compute_features(f, [c for c in A_NAMES if c != "const_diff_m"], CFG)
    tw = kinematic_features(f, CFG, base)
    out = pd.concat([base, tw], axis=1)
    for c in ZERO_FILL:
        out[c] = 0.0
    out = out[B]
    nan = int(out.isna().sum().sum())
    return out.fillna(0.0), nan


def main():
    d = load("sim_t3_val")
    tr, ca, _ = splits_from(d)
    lock = json.loads(LOCKF.read_text())
    model = Stack(lock["params"]).fit(tr)
    rule = calibrate_rule(model, Rule(cfg=CFG, kind="persistence", k=lock["k"]), ca)
    sess, meta = load_sessions("data/px4_hybrid")
    info = {m["session_id"]: m for m in meta}
    items, nan_total = [], 0
    for s in sess:
        ft, nan = features_for(s)
        nan_total += nan
        items.append((s, ft))
    acc = {k: (v.get("accel_mps2") if v.get("accel_mps2") is not None else np.nan) for k, v in info.items()}
    log8 = lambda s: info[str(s["session_id"].iloc[0])]["source_log"][:8]
    prov = lambda s: info[str(s["session_id"].iloc[0])]["gps_provenance"]
    sel = {"real_gps": lambda s: prov(s) == "real_gps",
           "simulated_gps_all": lambda s: prov(s) == "simulated_gps",
           "simulated_gps_convergent": lambda s: prov(s) == "simulated_gps" and log8(s) not in DIVERGENT}
    out = {"threshold": rule.thr, "k": rule.k, "nan_filled_cells": nan_total, "zero_filled_features": ZERO_FILL, "slices": {}}
    for name, fn in sel.items():
        sp = Split([(s, f) for s, f in items if fn(s)], CFG)
        n_clean = sum(1 for s, _ in sp.items if "attack_type" in s and s["attack_type"].iloc[0] == "clean")
        out["slices"][name] = {"n_sessions": len(sp.items), "n_clean_segments": n_clean, **extra_metrics(model, rule, sp, acc)}
        o = out["slices"][name]["overall"]
        print(name, len(sp.items), "det %.3f f1 %.3f fa/h %.2f" % (o["recall"], o["f1"], out["slices"][name]["fa_per_hour"]), flush=True)
    Path("results/px4_hybrid_eval.json").write_text(json.dumps(out, indent=1, default=float))
    write_report(out)


def _row(lab, b):
    if not b:
        return f"| {lab} | 0 | | | | | | |"
    ci = b["recall_ci95"]
    dm, dp = b["delay_median_s"], b["delay_p90_s"]
    return f"| {lab} | {b['n']} | {b['recall']:.2f} ({ci[0]:.2f}-{ci[1]:.2f}) | {b['precision']:.2f} | {b['f1']:.2f} | {'' if dm is None else f'{dm:.1f}'} | {'' if dp is None else f'{dp:.1f}'} |"


def write_report(out):
    L = ["# PX4 ULog hybrid sessions: frozen-model evaluation (simulation-derived model, synthetic attacks)", "",
         "Plan `configs/px4_hybrid_eval_plan.json`. Model: tuned stack (`configs/locked_stack.json`), trained and calibrated on simulated sessions only; no refit or recalibration on PX4 data.", "",
         "**Provenance caveats.** Only one segment (`2eb639d6`, 77 s) has real GPS, so the real-flight slice is a proof of concept, not a statistical benchmark. The other segments come from autopilot simulation (SITL and HITL/SIH), so their IMU, barometer and commands are simulated too. Attacks are injected. Ten of 26 features have no input in PX4 logs and are set to 0. Multi-hour real-hardware evaluation is scoped to Cube Orange DataFlash recordings.", "",
         f"Threshold {out['threshold']:.3f}, persistence k = {out['k']}; cells filled for NaN in the remaining features: {out['nan_filled_cells']}.", ""]
    for name, s in out["slices"].items():
        fa = s["fa_per_hour"]
        L += [f"## {name} ({s['n_sessions']} sessions, {s['n_clean_segments']} clean segments, {s['clean_hours']:.2f} clean h)", "",
              f"False alarms: {s['fa_events']} events, {fa:.2f}/h, 95% Poisson upper bound {s['fa_upper95']:.2f}/h. Row PR-AUC {s['pr_auc_rows']:.3f}.", "",
              "| attacks | n | detection (95% Wilson) | precision | F1 | delay median (s) | delay p90 (s) |", "|---|---|---|---|---|---|---|", _row("all", s["overall"])]
        for k, v in s["by_type"].items():
            L.append(_row(k, v))
        L.append(_row("consistent takeover < 0.15 m/s^2", s["ct_slow_below_0.15"]))
        L.append(_row("consistent takeover >= 0.15 m/s^2", s["ct_fast_at_least_0.15"]))
        L.append("")
    Path("reports_v7/px4_hybrid_eval.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
