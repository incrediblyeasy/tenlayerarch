"""Week 3 follow-ups (configs/kinematic_week3_followup_plan.json, docs/plans/KINEMATIC_CONSISTENCY_PLAN.md).

    python -m ten_layer_detector.v9_kinematic_followup attr     # part 1, validation data only
    python -m ten_layer_detector.v9_kinematic_followup fa       # part 2, opens sim_t3_test2 once
    python -m ten_layer_detector.v9_kinematic_followup robust   # part 3
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from .layers.base import is_clean_session
from .metrics import wilson_interval
from .v4_a3a4 import build
from .v4_study import Rule, Split, calibrate_rule, run
from .v9_kinematic_week3 import CFG, LOCK, PLAN as _P3, RULE, _plat, extra_metrics, load, splits_from, whole

PLAN = json.loads(Path("configs/kinematic_week3_followup_plan.json").read_text())
PLATFORMS = ("multirotor_hover", "multirotor_maneuver", "fixed_wing", "large_slow")
KINEMATIC = ["residual_magnitude", "residual_rate", "residual_direction_n", "residual_direction_e", "cusum_score", "baro_vs_gps_alt", "imu_vs_gps_accel", "residual_variance_10s"]
G = PLAN["part1_attribution"]["arms"]["groups"]
OUT = Path("results/kinematic_week3_followup.json")


def _save(key, val):
    d = json.loads(OUT.read_text()) if OUT.exists() else {}
    d[key] = val
    OUT.write_text(json.dumps(d, indent=1, default=float))


def accel_map(d):
    return {str(m["session_id"]): m.get("accel_mps2", np.nan) for m in d.meta}


# ------------------------------------------------------------------ part 1
def attr():
    lock = json.loads(LOCK.read_text())
    A, B = lock["sets"]["A"], lock["sets"]["B"]
    dv, dw, dh = load("sim_t3_val"), load("sim_t3_weakval"), load("sim_t3_fahold")
    tr, ca, va = splits_from(dv)
    sp = (tr, ca, va, whole(dw), whole(dh))
    arms = {"A": A, "B": B}
    arms.update({f"A+{f}": A + [f] for f in KINEMATIC})
    arms.update({f"B-{f}": [c for c in B if c != f] for f in KINEMATIC})
    for g, fs in G.items():
        arms[f"A+{g}"] = A + fs
    arms["A+G1+G2"] = A + G["G1_residual_size"] + G["G2_residual_direction"]
    res = {}
    for name, cols in arms.items():
        _, rule, m = run("lightgbm", cols, CFG, RULE, sp)
        ci = lambda k, n: wilson_interval(int(round(m[k] * m[n])), int(m[n]))
        res[name] = {"n_features": len(cols), **{k: m[k] for k in ("dr_val", "ct_val", "n_ct_val", "dr_weak", "ct_weak", "n_ct_weak", "far_hold", "far_hold_upper95", "delay_p90_s")},
                     "ct_val_ci95": ci("ct_val", "n_ct_val"), "ct_weak_ci95": ci("ct_weak", "n_ct_weak")}
        print(name, {k: round(v, 3) for k, v in res[name].items() if isinstance(v, float)}, flush=True)
        _save("attribution", res)
    L = ["## Part 1: feature attribution (exploratory; validation sets; LightGBM, persistence 5)", "", "| arm | features | detection | CT val (95%) | weak CT (95%) | weak detection | hold-out FA/h |", "|---|---|---|---|---|---|---|"]
    for n, r in res.items():
        L.append(f"| {n} | {r['n_features']} | {r['dr_val']:.3f} | {r['ct_val']:.2f} ({r['ct_val_ci95'][0]:.2f}-{r['ct_val_ci95'][1]:.2f}) | {r['ct_weak']:.2f} ({r['ct_weak_ci95'][0]:.2f}-{r['ct_weak_ci95'][1]:.2f}) | {r['dr_weak']:.3f} | {r['far_hold']:.2f} |")
    _save("attribution_md", "\n".join(L))
    print("\n".join(L))


# ------------------------------------------------------------------ part 2
def fa():
    lock = json.loads(LOCK.read_text())
    B = lock["sets"]["B"]
    dv = load("sim_t3_val")
    tr, ca, va = splits_from(dv)
    scorer = build("M1_lightgbm", B, (tr, ca, None, None, None), CFG)
    cal = whole(load("sim_t3_cal"))
    t2 = load("sim_t3_test2")
    test = whole(t2)
    rules = {}
    rules["F0"] = calibrate_rule(scorer, Rule(cfg=CFG, **RULE), ca)
    rules["F1"] = calibrate_rule(scorer, Rule(cfg=CFG, **RULE), cal)
    per = {}
    for p in PLATFORMS:
        sub = Split([it for it in cal.items if _plat(it[0]) == p], CFG)
        per[p] = calibrate_rule(scorer, Rule(cfg=CFG, **RULE), sub)
    rules["F2"] = lambda s: per[_plat(s)]
    rules["F3"] = calibrate_rule(scorer, Rule(cfg=CFG, kind="persistence", k=10), cal)
    thr = {"F0": rules["F0"].thr, "F1": rules["F1"].thr, "F2": {p: r.thr for p, r in per.items()}, "F3": rules["F3"].thr}
    res = {"thresholds": thr, "cal_clean_hours": None, "arms": {}}
    for name, r in rules.items():
        m = extra_metrics(scorer, r, test, accel_map(t2))
        res["arms"][name] = m
        print(name, f"det {m['overall']['recall']:.3f} ct {m['by_type']['consistent_takeover']['recall']:.3f} FA {m['fa_per_hour']:.2f} (<= {m['fa_upper95']:.2f}) F1 {m['overall']['f1']:.3f}", flush=True)
    f0 = res["arms"]["F0"]
    acc = {}
    for n in ("F1", "F2", "F3"):
        m = res["arms"][n]
        ok = m["fa_per_hour"] <= 0.6 and m["overall"]["recall"] >= f0["overall"]["recall"] - 0.02 and m["by_type"]["consistent_takeover"]["recall"] >= f0["by_type"]["consistent_takeover"]["recall"] - 0.03
        acc[n] = bool(ok)
    q = [n for n, v in acc.items() if v]
    res["accepted_arm"] = min(q, key=lambda n: (res["arms"][n]["fa_per_hour"], -res["arms"][n]["overall"]["recall"])) if q else None
    res["rule_checks"] = acc
    _save("false_alarms", res)
    L = ["## Part 2: false-alarm fix (sim_t3_test2, fresh; set B, LightGBM)", "", f"Accepted arm by the pre-registered rule: **{res['accepted_arm']}**", "",
         "| arm | detection | CT | slow CT | precision | F1 | FA/h (upper 95%) | FA/h by airframe | p90 delay s | rule |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, m in res["arms"].items():
        o, ct, sl = m["overall"], m["by_type"]["consistent_takeover"], m["ct_slow_below_0.15"]
        fp = ", ".join(f"{p.split('_')[0][:5]}{p.split('_')[-1][:3]} {v['per_hour']:.2f}" for p, v in m["fa_by_platform"].items())
        L.append(f"| {n} | {o['recall']:.3f} | {ct['recall']:.3f} | {sl['recall']:.3f} | {o['precision']:.3f} | {o['f1']:.3f} | {m['fa_per_hour']:.2f} ({m['fa_upper95']:.2f}) | {fp} | {o['delay_p90_s']:.1f} | {acc.get(n, '-')} |")
    _save("false_alarms_md", "\n".join(L))
    print("\n".join(L))


# ------------------------------------------------------------------ part 3
def robust():
    lock = json.loads(LOCK.read_text())
    A, B = lock["sets"]["A"], lock["sets"]["B"]
    dv = load("sim_t3_val")
    tr, ca, va = splits_from(dv)
    sa = build("M1_lightgbm", A, (tr, ca, None, None, None), CFG)
    sb = build("M1_lightgbm", B, (tr, ca, None, None, None), CFG)
    ra, rb = (calibrate_rule(s, Rule(cfg=CFG, **RULE), ca) for s in (sa, sb))
    scen = {"nominal": "sim_t3_test2", **{k: f"sim_t3_r_{k}" for k in ("lag05", "lag15", "wind06", "wind10")}}
    res = {}
    for name, ds in scen.items():
        d = load(ds)
        sp, acc = whole(d), accel_map(d)
        r = {"A": extra_metrics(sa, ra, sp, acc), "B": extra_metrics(sb, rb, sp, acc)}
        rng = np.random.default_rng(0)
        clean_idx = [i for i, (s, _) in enumerate(sp.items) if is_clean_session(s)]
        half = set(rng.permutation(clean_idx)[: len(clean_idx) // 2].tolist())
        cal_half = Split([it for i, it in enumerate(sp.items) if i in half], CFG)
        rest = Split([it for i, it in enumerate(sp.items) if i not in half], CFG)
        rr = calibrate_rule(sb, Rule(cfg=CFG, **RULE), cal_half)
        r["B_recal"] = extra_metrics(sb, rr, rest, acc)
        res[name] = r
        for k, m in r.items():
            print(name, k, f"det {m['overall']['recall']:.3f} ct {m['by_type']['consistent_takeover']['recall']:.3f} FA {m['fa_per_hour']:.2f} (<= {m['fa_upper95']:.2f})", flush=True)
        _save("robustness", res)
    nom = res["nominal"]["B"]["fa_per_hour"]
    rule = {}
    for name, r in res.items():
        g = r["B"]["by_type"]["consistent_takeover"]["recall"] - r["A"]["by_type"]["consistent_takeover"]["recall"]
        rule[name] = {"ct_gain_B_over_A": g, "B_fa": r["B"]["fa_per_hour"], "fa_limit_2x_nominal": 2 * nom, "robust": bool(g >= 0.15 and r["B"]["fa_per_hour"] <= 2 * nom)}
    _save("robustness_rule", rule)
    L = ["## Part 3: robustness to a wrong command model (kinematic estimator assumes lag 1.0 s, wind 0.3 m/s)", "", "| scenario | arm | detection | CT | slow CT | FA/h (upper 95%) | rule |", "|---|---|---|---|---|---|---|"]
    for name, r in res.items():
        for k, m in r.items():
            o, ct, sl = m["overall"], m["by_type"]["consistent_takeover"], m["ct_slow_below_0.15"]
            L.append(f"| {name} | {k} | {o['recall']:.3f} | {ct['recall']:.3f} (n={ct['n']}) | {('%.3f' % sl['recall']) if sl else 'n/a'} | {m['fa_per_hour']:.2f} ({m['fa_upper95']:.2f}) | {('robust' if rule[name]['robust'] else 'NOT robust') if k == 'B' else ''} |")
    _save("robustness_md", "\n".join(L))
    print("\n".join(L))


def report():
    d = json.loads(OUT.read_text())
    parts = ["# Kinematic estimator Week 3 follow-ups (simulated)", "", "Plan: `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` (Week 3 follow-ups), `configs/kinematic_week3_followup_plan.json`.", ""]
    for k in ("attribution_md", "false_alarms_md", "robustness_md"):
        if k in d:
            parts += [d[k], ""]
    Path("reports_v7/kinematic_week3_followup.md").write_text("\n".join(parts))


if __name__ == "__main__":
    {"attr": attr, "fa": fa, "robust": robust}[sys.argv[1]]()
    report()
