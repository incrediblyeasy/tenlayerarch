"""CODE_FIX_PLAN step 1: IMU grade experiment (configs/b1_imu_grade.json).

    python -m ten_layer_detector.v7_b1
For each grade, B0-B3 are fitted and calibrated on b1_<grade>_val and measured on b1_<grade>_eval
(attacked sessions) and b1_<grade>_fahold (clean). The finding rule is applied at the end."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .config import ProjectConfig
from .layers.base import persistent_alarm
from .metrics import wilson_interval
from .r2_run import fit_arm, load_split, reset_ids_of, three_way
from .v4_study import feature_sets, session_scores
from .v6_match import kmax, thr_for_events
from .v6_run import B1_COLS, B2_COLS, B3_COLS, evaluate_alarms

VARIANTS = {"B0": [], "B1": B1_COLS, "B2": B2_COLS, "B3": B3_COLS}
GRADES = ("consumer", "tactical")


def run_grade(grade, cfg, out):
    d, tr, ca, _ = three_way(f"datasets/b1_{grade}_val", cfg)
    de, ev = load_split(f"datasets/b1_{grade}_eval", cfg)
    dh, fh = load_split(f"datasets/b1_{grade}_fahold", cfg)
    cols = feature_sets(list(tr.items[0][1].columns))["S_v3"]
    h = sum(a.sum() * 0.1 / 3600.0 for (s, _), a in zip(fh.items, fh.active))
    cap = kmax(h)
    res = {}
    for name, extra in VARIANTS.items():
        scorer, rule = fit_arm(cols + extra, tr, ca, cfg)
        sc_e, sc_h = session_scores(scorer, ev), session_scores(scorer, fh)
        row = {"standard": {}, "matched": {}}
        row["standard"]["eval"] = evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc_e], ev, reset_ids_of(de))
        row["standard"]["fahold"] = evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc_h], fh, set())
        clean_h = [x for x, (s, _) in zip(sc_h, fh.items) if "label" in s and not s["label"].any()]
        thr = thr_for_events(clean_h, h, cap, 5)  # in-sample on the hold-out: the false-alarm figure is by construction
        row["matched"]["eval"] = evaluate_alarms([persistent_alarm(x, thr, 5) for x in sc_e], ev, reset_ids_of(de))
        row["matched"]["fahold"] = evaluate_alarms([persistent_alarm(x, thr, 5) for x in sc_h], fh, set())
        row["threshold_standard"], row["threshold_matched"] = rule.thr, thr
        res[name] = row
        e = row["standard"]["eval"]
        print(grade, name, f"ct {e['consistent_takeover']:.3f} (n {e['n_consistent_takeover']}) det {e['detection']:.3f} p90 {e['delay_p90_s']:.1f} FA/type", {p[-5:]: (v["events"], round(v["upper95"], 2)) for p, v in row["standard"]["fahold"]["fa_per_platform"].items()}, flush=True)
    out[grade] = res
    Path("results/b1_imu_grade.json").write_text(json.dumps(out, indent=2, default=float))


def main():
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    out = {}
    for g in GRADES:
        run_grade(g, cfg, out)
    verdict = {}
    for name in VARIANTS:
        for mode in ("standard", "matched"):
            c, t = out["consumer"][name][mode]["eval"], out["tactical"][name][mode]["eval"]
            n = c["n_consistent_takeover"]
            k = round(c["consistent_takeover"] * n)
            lo, hi = wilson_interval(k, n)
            rise = t["consistent_takeover"] - c["consistent_takeover"]
            both = [sid for sid in c["detected"] if "consistent_takeover" in sid and sid in t["detected"]]
            only_t = sum(1 for sid in both if t["detected"][sid] and not c["detected"][sid])
            only_c = sum(1 for sid in both if c["detected"][sid] and not t["detected"][sid])
            verdict[f"{name}/{mode}"] = {"ct_consumer": c["consistent_takeover"], "ct_tactical": t["consistent_takeover"], "rise": rise, "consumer_interval_full_width": hi - lo,
                                         "meets_rule": bool(rise >= 0.10 and rise > (hi - lo)), "detected_only_tactical": only_t, "detected_only_consumer": only_c}
    out["verdict"] = verdict
    out["finding"] = bool(any(v["meets_rule"] for k, v in verdict.items() if k.endswith("/standard")))
    Path("results/b1_imu_grade.json").write_text(json.dumps(out, indent=2, default=float))
    for k, v in verdict.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})
    print("FINDING (pre-registered rule, standard calibration):", out["finding"])


if __name__ == "__main__":
    main()
