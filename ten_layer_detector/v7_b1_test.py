"""CODE_FIX_PLAN step 1, locked test (configs/b1_imu_grade.json, rule met on b1_g_eval).

    python -m ten_layer_detector.v7_b1_test
Each grade's B0 and B2 (the only variant for which the rule was met is B2; B0 is the reference) are fitted and
calibrated on b1_<grade>_val exactly as in v7_b1, then scored once on b1_<grade>_test (seed 93000)."""
from __future__ import annotations

import json
from pathlib import Path

from .config import ProjectConfig
from .layers.base import persistent_alarm
from .metrics import wilson_interval
from .r2_run import fit_arm, load_split, reset_ids_of, three_way
from .v4_study import feature_sets, session_scores
from .v6_run import B2_COLS, evaluate_alarms

VARIANTS = {"B0": [], "B2": B2_COLS}


def main():
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    out = {}
    for grade in ("consumer", "tactical"):
        d, tr, ca, _ = three_way(f"datasets/b1_{grade}_val", cfg)
        dt, te = load_split(f"datasets/b1_{grade}_test", cfg)
        cols = feature_sets(list(tr.items[0][1].columns))["S_v3"]
        out[grade] = {}
        for name, extra in VARIANTS.items():
            scorer, rule = fit_arm(cols + extra, tr, ca, cfg)
            sc = session_scores(scorer, te)
            r = evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc], te, reset_ids_of(dt))
            n = r["n_consistent_takeover"]
            r["ct_wilson95"] = wilson_interval(round(r["consistent_takeover"] * n), n)
            out[grade][name] = r
            print(grade, name, f"ct {r['consistent_takeover']:.3f} {tuple(round(x, 3) for x in r['ct_wilson95'])} (n {n}) det {r['detection']:.3f} "
                  f"FA/h {r['fa_per_hour']:.2f} upper {r['fa_upper95']:.2f} p90 {r['delay_p90_s']:.1f}",
                  {p[-5:]: (v["events"], round(v["upper95"], 2)) for p, v in r["fa_per_platform"].items()}, flush=True)
        Path("results/b1_imu_grade_test.json").write_text(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
