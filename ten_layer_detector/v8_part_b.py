"""CODE_IMPROVEMENT_TODO part B, items B3 (per-airframe normalisation), B4 (no signal-strength features) and B5 (no second constellation).

    python -m ten_layer_detector.v8_part_b
Pre-registered in configs/part_b_plan.json. Fitted and calibrated on b1_consumer_val, measured on b1_consumer_eval and
b1_consumer_fahold. Writes results/part_b.json."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .config import ProjectConfig
from .layers.base import is_clean_session, persistent_alarm
from .metrics import wilson_interval
from .r2_run import PLATFORMS, fit_arm, load_split, reset_ids_of, three_way
from .v4_study import Split, feature_sets, session_scores
from .v4_test import platform
from .v6_run import evaluate_alarms

STRENGTH = ("cn0_shift_db", "cn0_std_drop_db", "cn0_rise_db", "cn0_fall_db")


def norm_stats(tr: Split, cols):
    """Per-airframe median and robust scale of each feature, from clean active training rows."""
    rows = {p: [] for p in PLATFORMS}
    for (s, f), a in zip(tr.items, tr.active):
        if is_clean_session(s):
            rows[platform(str(s["session_id"].iloc[0]))].append(f[list(cols)].to_numpy(float)[a])
    stats = {}
    for p, r in rows.items():
        x = np.vstack(r)
        med = np.nanmedian(x, axis=0)
        scale = 1.4826 * np.nanmedian(np.abs(x - med), axis=0)
        sd = np.nanstd(x, axis=0)
        scale = np.where(scale > 0, scale, np.where(sd > 0, sd, 1.0))
        stats[p] = (med, scale)
    return stats


def normalise(split: Split, cols, stats):
    items = []
    for s, f in split.items:
        med, scale = stats[platform(str(s["session_id"].iloc[0]))]
        g = f.copy()
        g[list(cols)] = (f[list(cols)].to_numpy(float) - med) / scale
        items.append((s, g))
    return Split(items, split.cfg)


def measure(name, cols, tr, ca, ev, fh, de, cfg, out):
    scorer, rule = fit_arm(cols, tr, ca, cfg)
    sc_e, sc_h = session_scores(scorer, ev), session_scores(scorer, fh)
    r = {"eval": evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc_e], ev, reset_ids_of(de)),
         "fahold": evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc_h], fh, set()), "threshold": rule.thr, "n_features": len(cols)}
    e = r["eval"]
    n = e["n_consistent_takeover"]
    e["ct_wilson95"] = wilson_interval(round(e["consistent_takeover"] * n), n)
    out[name] = r
    print(name, f"ct {e['consistent_takeover']:.3f} det {e['detection']:.3f} matched {e['detection_matched']:.3f} ordinary {e['detection_ordinary']:.3f} p90 {e['delay_p90_s']:.1f} "
          f"FA", {p[-5:]: (v["events"], round(v["upper95"], 2)) for p, v in r["fahold"]["fa_per_platform"].items()}, flush=True)
    Path("results/part_b.json").write_text(json.dumps(out, indent=2, default=float))


def main():
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    d, tr, ca, _ = three_way("datasets/b1_consumer_val", cfg)
    de, ev = load_split("datasets/b1_consumer_eval", cfg)
    dh, fh = load_split("datasets/b1_consumer_fahold", cfg)
    cols = feature_sets(list(tr.items[0][1].columns))["S_v3"]
    out = {}
    measure("A0", cols, tr, ca, ev, fh, de, cfg, out)
    st = norm_stats(tr, cols)
    measure("B3_norm", cols, normalise(tr, cols, st), normalise(ca, cols, st), normalise(ev, cols, st), normalise(fh, cols, st), de, cfg, out)
    measure("B4_nostrength", [c for c in cols if c not in STRENGTH], tr, ca, ev, fh, de, cfg, out)
    measure("B5_noconst", [c for c in cols if c != "const_diff_m"], tr, ca, ev, fh, de, cfg, out)
    measure("B4B5", [c for c in cols if c not in STRENGTH and c != "const_diff_m"], tr, ca, ev, fh, de, cfg, out)

    a = out["A0"]
    ok_fa = lambda r: all(v["upper95"] <= 1.0 for v in r["fahold"]["fa_per_platform"].values())
    ok_fa_or_no_worse = lambda r: ok_fa(r) or all(r["fahold"]["fa_per_platform"][p]["upper95"] <= a["fahold"]["fa_per_platform"][p]["upper95"] for p in PLATFORMS)
    d_ = lambda r, k: r["eval"][k] - a["eval"][k]
    verdict = {
        "B3_norm": bool(ok_fa(out["B3_norm"]) and d_(out["B3_norm"], "detection") >= -0.02 and d_(out["B3_norm"], "consistent_takeover") >= -0.03
                        and out["B3_norm"]["eval"]["delay_p90_s"] - a["eval"]["delay_p90_s"] <= 1.0),
        "B4_nostrength": bool(d_(out["B4_nostrength"], "detection_matched") >= 0.03 and d_(out["B4_nostrength"], "detection_ordinary") >= -0.03 and ok_fa_or_no_worse(out["B4_nostrength"])),
        "deltas_vs_A0": {k: {m: d_(r, m) for m in ("consistent_takeover", "detection", "detection_matched", "detection_ordinary", "delay_p90_s")} for k, r in out.items() if k != "A0"},
    }
    out["verdict"] = verdict
    Path("results/part_b.json").write_text(json.dumps(out, indent=2, default=float))
    print("VERDICT", json.dumps(verdict, default=float))


if __name__ == "__main__":
    main()
