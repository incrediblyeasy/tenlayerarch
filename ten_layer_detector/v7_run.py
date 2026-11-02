"""Gormus-method comparison on validation data (configs/gormus_v7_plan.json).

    python -m ten_layer_detector.v7_run

Uses sim_v4_val (train / calibration / validation by session), sim_v4_weakval and sim_v4_fahold only.
Never reads sim_v4_test or sim_v4_weaktest. Writes results/v7_gormus_val.json and reports_v7/gormus_validation.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .baselines.gormus_full import FEATURES, FEATURES_NOPOS, GormusScorer, gormus_split
from .config import ProjectConfig
from .metrics import rate
from .v4_a2 import load_splits
from .v4_a3a4 import build, chosen_cols, rule_kw
from .v4_study import Rule, calibrate_rule, fa_ci, measure, session_scores

OUT_JSON, OUT_MD = Path("results/v7_gormus_val.json"), Path("reports_v7/gormus_validation.md")
MAX_FA_UPPER = 1.0  # model_selection.MAX_FA_PER_HOUR, as written in the plan's decision rule
DETECTION_MARGIN = 0.02


def _rate(sess, pred):
    v = [o["detected"] for k, o in sess.items() if pred(k, o)]
    r = rate(int(sum(v)), len(v))
    return {"rate": r["rate"], "ci95": r["ci95"], "k": r["k"], "n": r["n"]}


def _delays(sess, q):
    d = [o["delay_s"] for o in sess.values() if o["detected"]]
    return float(np.percentile(d, q)) if d else float("nan")


def evaluate_arm(scorer, rule, splits):
    """All metrics of the plan for one fitted scorer and one calibrated rule."""
    _, _, va, weak, fah = splits
    mv, pv = measure(session_scores(scorer, va), va, rule)
    mw, pw = measure(session_scores(scorer, weak), weak, rule)
    mf, _ = measure(session_scores(scorer, fah), fah, rule)
    ct = lambda k, o: o["type"] == "consistent_takeover"
    return {
        "threshold": rule.thr,
        "val": {"detection": mv["all_attacks"], "consistent_takeover": _rate(pv, ct),
                "ordinary": _rate(pv, lambda k, o: "_o_" in k), "matched": _rate(pv, lambda k, o: "_m_" in k),
                "delay_median_s": mv["delay_median_s"], "delay_p90_s": mv["delay_p90_s"],
                "fa_per_hour": mv["false_alarms_per_hour"], "fa_events": mv["fa_events"], "clean_hours": mv["clean_hours"],
                "per_type": {a: r for a, r in mv["per_type"].items()}},
        "weak": {"detection": mw["all_attacks"], "consistent_takeover": _rate(pw, ct),
                 "delay_median_s": mw["delay_median_s"], "delay_p90_s": mw["delay_p90_s"]},
        "fahold": {"fa_events": mf["fa_events"], "clean_hours": mf["clean_hours"], "fa_per_hour": mf["false_alarms_per_hour"],
                   "upper95": fa_ci(mf["fa_events"], mf["clean_hours"])},
    }


def fmt_rate(r):
    return f"{r['rate']:.3f} [{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}] (n={r['n']})"


def decision(res):
    gf, r0 = res["GF"], res["R0"]
    fa_ok = gf["fahold"]["upper95"] <= MAX_FA_UPPER
    det_ok = gf["val"]["detection"]["rate"] >= r0["val"]["detection"]["rate"] - DETECTION_MARGIN
    ct_ok = gf["val"]["consistent_takeover"]["rate"] >= r0["val"]["consistent_takeover"]["rate"]
    return {"false_alarm_upper95_le_1": bool(fa_ok), "detection_within_0.02_of_R0": bool(det_ok),
            "consistent_takeover_ge_R0": bool(ct_ok), "run_fresh_test": bool(fa_ok and (det_ok or ct_ok))}


def write_report(res, dec, notes):
    arms = list(res)
    L = ["# Gormus-method comparison on validation data (simulated)", "",
         "Plan: `configs/gormus_v7_plan.json` (committed before any run). Datasets: `sim_v4_val` (train / calibration / validation split by session), "
         "`sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.", "",
         "The Gormus method was run on our **simulated** sessions, not on its own data. Two classes (clean / spoofed; no jamming in our data). "
         "Split by session; the paper splits by random row. The paper's 96.4 % accuracy is a different measurement and is not compared here.", "",
         "## Same sessions, every arm", "",
         "| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        r = res[a]
        L.append(f"| {a} | {fmt_rate(r['val']['detection'])} | {fmt_rate(r['val']['consistent_takeover'])} | "
                 f"{r['val']['delay_median_s']:.1f} / {r['val']['delay_p90_s']:.1f} | "
                 f"{r['fahold']['fa_per_hour']:.2f} ({r['fahold']['fa_events']} events, {r['fahold']['clean_hours']:.1f} h; upper {r['fahold']['upper95']:.2f}) | "
                 f"{r['weak']['detection']['rate']:.3f} | {r['weak']['consistent_takeover']['rate']:.2f} (n={r['weak']['consistent_takeover']['n']}) |")
    L += ["", "Arms: R0 = our locked v4 primary (M2 ensemble, S_v3 features), scored unchanged. G1 = XGBoost on our 20 features (existing `gormus_xgb`, 20,000-row subsample; not the Gormus method). "
          "GF = Gormus full (16 receiver features, XGBoost 100/6/0.3, all train rows). The XGBoost settings have no randomness, so the model is deterministic and there are no seed arms. GF_nopos = GF without lat, lon, alt.", "",
          "## Ordinary vs matched-power attackers (validation)", "", "| Arm | Ordinary | Matched |", "|---|---|---|"]
    for a in arms:
        L.append(f"| {a} | {fmt_rate(res[a]['val']['ordinary'])} | {fmt_rate(res[a]['val']['matched'])} |")
    types = sorted(res["R0"]["val"]["per_type"])
    L += ["", "## Detection by attack type (validation)", "", "| Arm | " + " | ".join(types) + " |", "|---|" + "---|" * len(types)]
    for a in arms:
        L.append(f"| {a} | " + " | ".join(f"{res[a]['val']['per_type'][t]['rate']:.2f}" for t in types) + " |")
    L += ["", "## Decision rule (written in the plan before the run)", "",
          "Run a fresh-data comparison only if GF (seed 0) has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND "
          "(detection >= R0 - 0.02 OR consistent-takeover detection >= R0).", "",
          f"- False-alarm upper 95% bound <= 1.0/h: **{dec['false_alarm_upper95_le_1']}** (GF upper {res['GF']['fahold']['upper95']:.2f})",
          f"- Detection within 0.02 of R0: **{dec['detection_within_0.02_of_R0']}** (GF {res['GF']['val']['detection']['rate']:.3f}, R0 {res['R0']['val']['detection']['rate']:.3f})",
          f"- Consistent takeover >= R0: **{dec['consistent_takeover_ge_R0']}** (GF {res['GF']['val']['consistent_takeover']['rate']:.2f}, R0 {res['R0']['val']['consistent_takeover']['rate']:.2f})",
          f"- **Fresh test comparison warranted: {dec['run_fresh_test']}**", ""]
    if not dec["run_fresh_test"]:
        L.append("The rule is not met, so no fresh test set was generated. The validation numbers above are the result: the Gormus method as described does not reach our detector on these sessions.")
    else:
        L.append("The rule is met. A fresh test set with new seeds would be generated, the config locked and run once; that step was not done here.")
    L += ["", "## What was and was not used", "",
          "- Features: " + ", ".join(FEATURES) + ".",
          "- Missing raw inputs: none. The paper does not define its signal-consistency metrics; hdop/vdop/cn0 1 s rolling std and cn0 delta are a reconstruction. "
          "`heading` is derived from the velocity (course over ground) because there is no raw heading column; `yaw_rad` is IMU attitude and was not used. "
          "No speed-residual or other feature outside the paper's list was added.",
          f"- GF_nopos features: {', '.join(FEATURES_NOPOS)}.",
          "- Alarm rule for every arm: persistence k=5, threshold set on clean calibration sessions for 0.5 FA/h, warm-up (first 10 s) inactive.",
          "- GF trains on every active train row with no class weighting and no tuning; the score is the XGBoost log-odds margin.",
          "- Sample sizes are small: the validation split holds the number of consistent-takeover sessions shown in the table (n); read the intervals, not just the points."]
    L += ["", "## Notes from the run", ""] + [f"- {n}" for n in notes]
    OUT_MD.parent.mkdir(exist_ok=True)
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    cfg = ProjectConfig.load("configs/sim_v4.json").detector
    _, splits, _ = load_splits(cfg)
    tr, ca, va, weak, fah = splits
    print("sessions: train", len(tr.items), "cal", len(ca.items), "val", len(va.items), "weak", len(weak.items), "fahold", len(fah.items), flush=True)
    cols = chosen_cols(splits)
    kw = rule_kw("persistence_k5")
    res, notes = {}, []

    def ours(label, scorer):
        res[label] = evaluate_arm(scorer, calibrate_rule(scorer, Rule(cfg=cfg, **kw), ca), splits)
        r = res[label]
        print(label, f"det {r['val']['detection']['rate']:.3f} ct {r['val']['consistent_takeover']['rate']:.2f} p90 {r['val']['delay_p90_s']:.1f} "
              f"weak {r['weak']['detection']['rate']:.3f} FA {r['fahold']['fa_per_hour']:.2f} (upper {r['fahold']['upper95']:.2f})", flush=True)

    ours("R0", build("M2_ensemble_0.25", cols, splits, cfg))
    ours("G1", build("M1_xgboost", cols, splits, cfg))
    gsplits = tuple(gormus_split(s) for s in splits)
    gtr, gca = gsplits[0], gsplits[1]

    def gormus(label, fcols, seed):
        scorer = GormusScorer(fcols, cfg, seed).fit(gtr)
        res[label] = evaluate_arm(scorer, calibrate_rule(scorer, Rule(cfg=cfg, **kw), gca), gsplits)
        r = res[label]
        print(label, f"det {r['val']['detection']['rate']:.3f} ct {r['val']['consistent_takeover']['rate']:.2f} p90 {r['val']['delay_p90_s']:.1f} "
              f"weak {r['weak']['detection']['rate']:.3f} FA {r['fahold']['fa_per_hour']:.2f} (upper {r['fahold']['upper95']:.2f})", flush=True)

    gormus("GF", FEATURES, 0)
    gormus("GF_nopos", FEATURES_NOPOS, 0)

    locked = json.loads(Path("configs/locked_model_v4.json").read_text())["primary"]["validation"]
    notes.append(f"R0 reproduces the locked validation record: detection {res['R0']['val']['detection']['rate']:.3f} (locked {locked['detection']}), "
                 f"consistent takeover {res['R0']['val']['consistent_takeover']['rate']:.2f} ({locked['consistent_takeover']}), "
                 f"weak {res['R0']['weak']['detection']['rate']:.3f} ({locked['weak_detection']}), hold-out FA {res['R0']['fahold']['fa_per_hour']:.2f} ({locked['hold_out_FA_per_hour']}).")
    dec = decision(res)
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps({"arms": res, "decision": dec, "notes": notes}, indent=2, default=float))
    write_report(res, dec, notes)
    print("decision:", dec, flush=True)


if __name__ == "__main__":
    main()
