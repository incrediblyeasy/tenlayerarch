"""Spanghero local-oscillator check on validation data (configs/spanghero_v7_plan.json).

    python -m ten_layer_detector.v7_spanghero_run

Uses sim_v4_val (train / calibration / validation by session), sim_v4_weakval and sim_v4_fahold only.
Never reads sim_v4_test or sim_v4_weaktest. Writes results/v7_spanghero_val.json and reports_v7/spanghero_validation.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .config import ProjectConfig
from .v4_a2 import load_splits
from .v4_a3a4 import rule_kw
from .v4_study import Rule, calibrate_rule
from .v7_run import DETECTION_MARGIN, MAX_FA_UPPER, evaluate_arm, fmt_rate

OUT_JSON, OUT_MD = Path("results/v7_spanghero_val.json"), Path("reports_v7/spanghero_validation.md")
STATS = {"SP_innov": ["clk_innov_ns"], "SP_drift": ["clk_drift_step_nsps"], "SP_allan": ["allan_dev_nsps"]}
LOCAL = ["clk_innov_ns", "clk_drift_step_nsps", "allan_dev_nsps"]


class ClockScorer:
    """Score = max over the given clock statistics, each divided by its 99th percentile on clean active train rows."""

    def __init__(self, cols):
        self.cols = list(cols)

    def fit(self, tr):
        X, y = tr.train_xy(self.cols, clean_only=True)
        self.scale = np.maximum(np.percentile(X, 99, axis=0), 1e-12)
        return self

    def score(self, X):
        return np.max(X / self.scale, axis=1)


def decision(res):
    sp, r0 = res["SP_local"], res["R0"]
    fa_ok = sp["fahold"]["upper95"] <= MAX_FA_UPPER
    det_ok = sp["val"]["detection"]["rate"] >= r0["val"]["detection"]["rate"] - DETECTION_MARGIN
    ct_ok = sp["val"]["consistent_takeover"]["rate"] >= r0["val"]["consistent_takeover"]["rate"]
    return {"false_alarm_upper95_le_1": bool(fa_ok), "detection_within_0.02_of_R0": bool(det_ok),
            "consistent_takeover_ge_R0": bool(ct_ok), "run_fresh_test": bool(fa_ok and (det_ok or ct_ok))}


def write_report(res, dec):
    arms = list(res)
    L = ["# Spanghero-method comparison on validation data (simulated)", "",
         "Plan: `configs/spanghero_v7_plan.json` (committed before any run, commit e1b6cc3). Datasets: `sim_v4_val` (train / calibration / validation split by session), "
         "`sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.", "",
         "Only the **local-oscillator check** could be run, on our **simulated** receiver clock. The simulated clock is a two-state bias/drift random walk with assumed (TCXO-like) noise "
         "(`sim/clock_model.py`), not a measured precision oscillator, so the local check is an approximation. The paper's field results on real hardware are not compared.", "",
         "## External time cross-check: NOT APPLICABLE", "",
         "The paper cross-checks GNSS time against authenticated external sources (NTS, NTP, Roughtime). Our data has no external time source, so this check was not run. "
         "It is reported as not applicable, not as zero.", "",
         "## Local-oscillator check, every arm", "",
         "| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        r = res[a]
        L.append(f"| {a} | {fmt_rate(r['val']['detection'])} | {fmt_rate(r['val']['consistent_takeover'])} | "
                 f"{r['val']['delay_median_s']:.1f} / {r['val']['delay_p90_s']:.1f} | "
                 f"{r['fahold']['fa_per_hour']:.2f} ({r['fahold']['fa_events']} events, {r['fahold']['clean_hours']:.1f} h; upper {r['fahold']['upper95']:.2f}) | "
                 f"{r['weak']['detection']['rate']:.3f} | {r['weak']['consistent_takeover']['rate']:.2f} (n={r['weak']['consistent_takeover']['n']}) |")
    L += ["| SP_external | not applicable | not applicable | not applicable | not applicable | not applicable | not applicable |", "",
          "Arms: SP_innov = clock bias innovation (`clk_innov_ns`); SP_drift = drift step (`clk_drift_step_nsps`); SP_allan = Allan deviation of the drift (`allan_dev_nsps`); "
          "SP_local = max of the three, each scaled by its 99th percentile on clean train rows (the only arm that feeds the decision rule). R0 = our locked v4 primary, "
          "copied from `results/v7_gormus_val.json`.", "",
          "## Ordinary vs matched-power attackers (validation)", "", "| Arm | Ordinary | Matched |", "|---|---|---|"]
    for a in arms:
        L.append(f"| {a} | {fmt_rate(res[a]['val']['ordinary'])} | {fmt_rate(res[a]['val']['matched'])} |")
    types = sorted(res["R0"]["val"]["per_type"])
    L += ["", "## Detection by attack type (validation)", "", "| Arm | " + " | ".join(types) + " |", "|---|" + "---|" * len(types)]
    for a in arms:
        L.append(f"| {a} | " + " | ".join(f"{res[a]['val']['per_type'][t]['rate']:.2f}" for t in types) + " |")
    L += ["", "## Decision rule (written in the plan before the run)", "",
          "Run a fresh-data comparison only if SP_local has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND (detection >= R0 - 0.02 OR consistent-takeover detection >= R0).", "",
          f"- False-alarm upper 95% bound <= 1.0/h: **{dec['false_alarm_upper95_le_1']}** (SP_local upper {res['SP_local']['fahold']['upper95']:.2f})",
          f"- Detection within 0.02 of R0: **{dec['detection_within_0.02_of_R0']}** (SP_local {res['SP_local']['val']['detection']['rate']:.3f}, R0 {res['R0']['val']['detection']['rate']:.3f})",
          f"- Consistent takeover >= R0: **{dec['consistent_takeover_ge_R0']}** (SP_local {res['SP_local']['val']['consistent_takeover']['rate']:.2f}, R0 {res['R0']['val']['consistent_takeover']['rate']:.2f})",
          f"- **Fresh test comparison warranted: {dec['run_fresh_test']}**", ""]
    L.append("The rule is not met, so no fresh test set was generated. The validation numbers above are the result." if not dec["run_fresh_test"]
             else "The rule is met. A fresh test set with new seeds would be generated, the config locked and run once; that step was not done here.")
    L += ["", "## What was and was not used", "",
          "- Method needs an external time source or a precision oscillator. We have neither; the simulator gives only an approximate clock model.",
          "- Alarm rule for every arm: persistence k=5, threshold set on clean calibration sessions for 0.5 FA/h, first 10 s inactive.",
          "- The paper targets time manipulation (150 us takeovers, smooth 30 ns/s). Attacks in our simulator are position/velocity spoofs whose effect on the reported clock is a simulator assumption; "
          "a low detection by type is a statement about our simulated clock, not about the paper's field results."]
    OUT_MD.parent.mkdir(exist_ok=True)
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    cfg = ProjectConfig.load("configs/sim_v4.json").detector
    _, splits, _ = load_splits(cfg)
    tr, ca = splits[0], splits[1]
    kw = rule_kw("persistence_k5")
    res = {}
    for name, cols in {**STATS, "SP_local": LOCAL}.items():
        scorer = ClockScorer(cols).fit(tr)
        res[name] = evaluate_arm(scorer, calibrate_rule(scorer, Rule(cfg=cfg, **kw), ca), splits)
        r = res[name]
        print(name, f"det {r['val']['detection']['rate']:.3f} ct {r['val']['consistent_takeover']['rate']:.2f} weak {r['weak']['detection']['rate']:.3f} "
              f"FA {r['fahold']['fa_per_hour']:.2f} (upper {r['fahold']['upper95']:.2f})", flush=True)
    res["R0"] = json.loads(Path("results/v7_gormus_val.json").read_text())["arms"]["R0"]
    dec = decision(res)
    OUT_JSON.write_text(json.dumps({"arms": res, "external_check": "not applicable", "decision": dec}, indent=2, default=float))
    write_report(res, dec)
    print("decision:", dec, flush=True)


if __name__ == "__main__":
    main()
