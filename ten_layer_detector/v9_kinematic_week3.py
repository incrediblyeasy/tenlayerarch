"""KINEMATIC_CONSISTENCY_PLAN.md Week 3 (configs/kinematic_week3_plan.json): Spearman cleanup, kinematic estimator and clock features, A/B/C ablation.

    python -m ten_layer_detector.v9_kinematic_week3 val    # steps 1-5 on validation data; writes configs/locked_kinematic_week3.json
    python -m ten_layer_detector.v9_kinematic_week3 test   # sealed test sets, once, after the lock
"""
from __future__ import annotations

import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .splits import session_type, split_three_way
from .kinematic_features import CLOCK_FEATURES, KINEMATIC_FEATURES, kinematic_features
from .v4_a3a4 import build, rule_kw
from .v4_study import CACHE, Data, Rule, Scorer, Split, calibrate_rule, fa_ci, feature_sets, run, session_scores

PLAN = json.loads(Path("configs/kinematic_week3_plan.json").read_text())
CFG = ProjectConfig.load("configs/sim_v5.json").detector
LOCK = Path("configs/locked_kinematic_week3.json")
RULE = {"kind": "persistence", "k": 5}


def _tf(args):
    s, f = args
    return kinematic_features(s, CFG, f)


def load(name: str):
    """Data with the kinematic estimator and clock columns appended to every feature table (cached)."""
    d = Data(f"datasets/{name}", CFG, workers=20)
    cache = CACHE / f"{name}_t3.pkl"
    if cache.exists():
        extra = pickle.loads(cache.read_bytes())
    else:
        with ProcessPoolExecutor(20) as ex:
            extra = list(ex.map(_tf, list(zip(d.sessions, d.feats)), chunksize=16))
        cache.write_bytes(pickle.dumps(extra))
    d.feats = [pd.concat([f, e.drop(columns=[c for c in e.columns if c in f.columns])], axis=1) for f, e in zip(d.feats, extra)]
    return d


def splits_from(d):
    tr, ca, va = split_three_way(d.sessions, CFG.train_fraction, CFG.calibration_fraction, seed=CFG.split_seed)
    pick = lambda ss: Split([(s, d.feats[d.by_id[id(s)]]) for s in ss], CFG)
    return pick(tr), pick(ca), pick(va)


def whole(d):
    return Split(list(zip(d.sessions, d.feats)), CFG)


def spearman_cleanup(tr: Split, cols: list[str]):
    rows = [f[cols].to_numpy(dtype=float)[a] for (s, f), a in zip(tr.items, tr.active)]
    X = np.vstack(rows)
    rng = np.random.default_rng(0)
    if len(X) > 200_000:
        X = X[rng.choice(len(X), 200_000, replace=False)]
    corr = pd.DataFrame(X, columns=cols).corr(method="spearman")
    gain = dict(zip(cols, Scorer("lightgbm", cols, CFG).fit(tr).model.booster_.feature_importance("gain")))
    pairs = sorted(((abs(corr.loc[a, b]), a, b) for i, a in enumerate(cols) for b in cols[i + 1:] if abs(corr.loc[a, b]) > 0.85), reverse=True)
    dropped, log = set(), []
    for r, a, b in pairs:
        if a in dropped or b in dropped:
            continue
        lose = a if gain[a] < gain[b] else b
        dropped.add(lose)
        log.append({"pair": [a, b], "abs_spearman": float(r), "dropped": lose, "gain": {a: float(gain[a]), b: float(gain[b])}})
    return [c for c in cols if c not in dropped], log, corr, gain


def sets_for(keep: list[str]):
    A = list(keep)
    B = A + list(KINEMATIC_FEATURES)
    C = B + ["clock_bias_rate_mps"] + ([] if "allan_dev_nsps" in B else ["allan_dev_nsps"])
    return {"A": A, "B": B, "C": C}


def val():
    dv, dw, dh = load("sim_t3_val"), load("sim_t3_weakval"), load("sim_t3_fahold")
    tr, ca, va = splits_from(dv)
    weak, fah = whole(dw), whole(dh)
    sp = (tr, ca, va, weak, fah)
    new = set(KINEMATIC_FEATURES) | set(CLOCK_FEATURES) | {"clock_bias_rate_mps"}
    s_v3 = feature_sets([c for c in tr.items[0][1].columns if c not in new - {"allan_dev_nsps"}])["S_v3"]
    assert len(s_v3) == 20, s_v3
    keep, log, corr, gain = spearman_cleanup(tr, s_v3)
    sets = sets_for(keep)
    res = {"step1": {"start": s_v3, "kept": keep, "dropped_pairs": log, "n_before": len(s_v3), "n_after": len(keep)}, "sets": {}}
    # new-feature duplicates, reported
    allc = keep + list(KINEMATIC_FEATURES) + ["clock_bias_rate_mps"]
    X = np.vstack([f[allc].to_numpy(dtype=float)[a] for (s, f), a in zip(tr.items, tr.active)])
    c2 = pd.DataFrame(X[np.random.default_rng(0).choice(len(X), min(len(X), 200_000), replace=False)], columns=allc).corr(method="spearman")
    res["step2_pairs_above_0.85"] = [[a, b, float(c2.loc[a, b])] for i, a in enumerate(allc) for b in allc[i + 1:] if abs(c2.loc[a, b]) > 0.85]
    for name, cols in {"S_v3_reference": s_v3, **sets}.items():
        _, rule, m = run("lightgbm", cols, CFG, RULE, sp)
        res["sets"][name] = {"n_features": len(cols), **m, "threshold": rule.thr}
        print(name, len(cols), {k: round(v, 3) for k, v in m.items() if not isinstance(v, dict)}, flush=True)

    def gate(new, old):
        a, b = res["sets"][new], res["sets"][old]
        g1, g2 = a["ct_val"] - b["ct_val"], a["ct_weak"] - b["ct_weak"]
        ok = g1 >= 0.03 and g2 >= 0.03 and a["dr_weak"] >= b["dr_weak"] and a["far_hold"] <= 1.0
        return {"gain_ct_val": g1, "gain_ct_weak": g2, "weak_detection_not_lower": a["dr_weak"] >= b["dr_weak"], "far_hold_ok": a["far_hold"] <= 1.0, "accepted": bool(ok)}

    res["rule"] = {"B_vs_A": gate("B", "A")}
    accepted = "B" if res["rule"]["B_vs_A"]["accepted"] else "A"
    res["rule"]["C_vs_" + accepted] = gate("C", accepted)
    if res["rule"]["C_vs_" + accepted]["accepted"]:
        accepted = "C"
    res["accepted_full_system"] = accepted
    Path("results/kinematic_week3_val.json").write_text(json.dumps(res, indent=2, default=float))
    LOCK.write_text(json.dumps({"locked": "after the validation run, before sim_t3_test and sim_t3_weaktest were generated", "accepted": accepted, "sets": sets,
                                "recipes": {"lightgbm": "LightGBM, persistence 5", "primary": "0.25 LightGBM + 0.75 one-class SVM, persistence 5 (M2_ensemble_0.25)"}, "validation": res["sets"]}, indent=2, default=float))
    write_val_report(res)


def write_val_report(res):
    L = ["# Kinematic estimator Week 3: validation (simulated)", "", "Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` Week 3, config `configs/kinematic_week3_plan.json`. LightGBM, persistence 5, calibrated at 0.5 FA/h on the calibration split of sim_t3_val.", ""]
    s1 = res["step1"]
    L += [f"Step 1: {s1['n_before']} features -> {s1['n_after']} (Spearman |rho| > 0.85, lower LightGBM gain dropped).", ""]
    L += [f"- {d['pair'][0]} vs {d['pair'][1]}: |rho| {d['abs_spearman']:.2f}, dropped {d['dropped']}" for d in s1["dropped_pairs"]]
    L += ["", f"Kept: {', '.join(s1['kept'])}", "", "Pairs above 0.85 among kept + new features: " + ("; ".join(f"{a}~{b} ({r:.2f})" for a, b, r in res["step2_pairs_above_0.85"]) or "none"), "",
          "| set | features | detection | consistent takeover | weak detection | weak CT | FA/h hold-out (upper 95%) | p90 delay s |", "|---|---|---|---|---|---|---|---|"]
    for n, m in res["sets"].items():
        L.append(f"| {n} | {m['n_features']} | {m['dr_val']:.3f} | {m['ct_val']:.3f} | {m['dr_weak']:.3f} | {m['ct_weak']:.3f} | {m['far_hold']:.2f} ({m['far_hold_upper95']:.2f}) | {m['delay_p90_s']:.1f} |")
    L += ["", "Acceptance rule (consistent takeover +0.03 on both sets, weak detection not lower, hold-out FA <= 1.0):", ""]
    L += [f"- {k}: {v}" for k, v in res["rule"].items()]
    L += ["", f"Accepted full system: **{res['accepted_full_system']}**. Sample sizes are small (about 60 and 28 consistent-takeover sessions); a 0.03 margin is inside sampling noise."]
    Path("reports_v7/kinematic_week3_val.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


# ------------------------------------------------------------------ sealed test
def _plat(s):
    from .v4_test import platform

    return platform(str(s["session_id"].iloc[0]))


def extra_metrics(scorer, rule, split: Split, meta_accel: dict):
    from sklearn.metrics import average_precision_score

    from .metrics import far_event_pct, rising_edges, wilson_interval
    from .v4_study import measure

    scores = session_scores(scorer, split)
    if callable(rule):  # per-session rule (follow-up: one threshold per airframe class)
        from .layers.base import is_clean_session
        from .metrics import session_outcome, summarize_outcomes

        clean, attacked, per, fa_plat = [], {}, {}, {}
        for sc, (s, _), act in zip(scores, split.items, split.active):
            alarm, t = rule(s).alarm(sc), s["t_gnss_s"].to_numpy(dtype=float)
            if is_clean_session(s):
                o = session_outcome(alarm, t, None, act)
                clean.append(o)
                e = fa_plat.setdefault(_plat(s), [0, 0.0])
                e[0] += o["fa_events"]
                e[1] += o["clean_s"] / 3600.0
            else:
                o = session_outcome(alarm, t, float(s["attack_onset_s"].iloc[0]), act)
                attacked.setdefault(session_type(s), []).append(o)
                per[str(s["session_id"].iloc[0])] = {**o, "type": session_type(s)}
        summ = summarize_outcomes(clean, attacked)
    else:
        summ, per = measure(scores, split, rule)
        fa_plat = {}
        for sc, (s, _), act in zip(scores, split.items, split.active):
            if "label" in s and not s["label"].any():
                e = fa_plat.setdefault(_plat(s), [0, 0.0])
                e[0] += rising_edges(rule.alarm(sc))
                e[1] += act.sum() * 0.1 / 3600.0
    fp = summ["fa_events"]
    out = {"fa_by_platform": {p: {"events": int(v[0]), "hours": float(v[1]), "per_hour": float(v[0] / v[1]) if v[1] else None} for p, v in fa_plat.items()}, "fa_events": fp, "clean_hours": summ["clean_hours"], "fa_per_hour": summ["false_alarms_per_hour"], "fa_upper95": fa_ci(fp, summ["clean_hours"])}
    ys, ss = [], []
    for sc, (s, _), act in zip(scores, split.items, split.active):
        ys.append(s["label"].to_numpy()[act])
        ss.append(sc[act])
    out["pr_auc_rows"] = float(average_precision_score(np.concatenate(ys), np.concatenate(ss)))

    def block(sel):
        d = [o["detected"] for k, o in per.items() if sel(k, o)]
        if not d:
            return None
        tp, n = int(sum(d)), len(d)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / n
        return {"n": n, "tp": tp, "fp": int(fp), "far_event_pct": far_event_pct(tp, fp), "recall": rec, "recall_ci95": wilson_interval(tp, n), "precision": prec, "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
                "delay_median_s": float(np.nanmedian([o["delay_s"] for k, o in per.items() if sel(k, o) and o["detected"]])) if tp else None,
                "delay_p90_s": float(np.nanpercentile([o["delay_s"] for k, o in per.items() if sel(k, o) and o["detected"]], 90)) if tp else None}

    out["overall"] = block(lambda k, o: True)
    out["by_type"] = {a: block(lambda k, o, a=a: o["type"] == a) for a in sorted({o["type"] for o in per.values()})}
    ct = lambda k, o: o["type"] == "consistent_takeover"
    out["ct_slow_below_0.15"] = block(lambda k, o: ct(k, o) and meta_accel.get(k, np.nan) < 0.15)
    out["ct_fast_at_least_0.15"] = block(lambda k, o: ct(k, o) and meta_accel.get(k, np.nan) >= 0.15)
    return out


def test():
    lock = json.loads(LOCK.read_text())
    dv = load("sim_t3_val")
    tr, ca, va = splits_from(dv)
    sp5 = (tr, ca)
    dt, dwk = load("sim_t3_test"), load("sim_t3_weaktest")
    acc = lambda d: {str(m["session_id"]): m.get("accel_mps2", np.nan) for m in d.meta}
    out = {"accepted": lock["accepted"], "sets": {}}
    for name, cols in lock["sets"].items():
        for recipe, builder in (("lightgbm", "M1_lightgbm"), ("primary", "M2_ensemble_0.25")):
            sc = build(builder, cols, (tr, ca, None, None, None), CFG)
            rule = calibrate_rule(sc, Rule(cfg=CFG, **RULE), ca)
            r = {"main": extra_metrics(sc, rule, whole(dt), acc(dt)), "weak": extra_metrics(sc, rule, whole(dwk), acc(dwk))}
            out["sets"][f"{name}/{recipe}"] = r
            m = r["main"]
            print(name, recipe, f"det {m['overall']['recall']:.3f} ct {m['by_type']['consistent_takeover']['recall']:.3f} FA {m['fa_per_hour']:.2f} (<= {m['fa_upper95']:.2f}) F1 {m['overall']['f1']:.3f} PR-AUC {m['pr_auc_rows']:.3f}", flush=True)
            Path("results/kinematic_week3_test.json").write_text(json.dumps(out, indent=2, default=float))
    write_test_report(out)


def write_test_report(out):
    L = ["# Kinematic estimator Week 3: sealed test (simulated)", "", f"Sets A, B, C scored once on sim_t3_test and sim_t3_weaktest. Rule-accepted full system: **{out['accepted']}**. Precision and F1 count false-alarm events on clean sessions against detected attacked sessions, so they depend on the clean-to-attacked ratio of the test set.", ""]
    for part in ("main", "weak"):
        L += [f"## {part}", "", "| set / recipe | detection (CI) | consistent takeover | slow CT (<0.15) | precision | F1 | PR-AUC | FA/h (upper 95%) | delay median / p90 s |", "|---|---|---|---|---|---|---|---|---|"]
        for k, r in out["sets"].items():
            m = r[part]
            o, ct, sl = m["overall"], m["by_type"].get("consistent_takeover"), m["ct_slow_below_0.15"]
            L.append(f"| {k} | {o['recall']:.3f} ({o['recall_ci95'][0]:.2f}-{o['recall_ci95'][1]:.2f}) | {ct['recall']:.3f} (n={ct['n']}) | {('%.3f (n=%d)' % (sl['recall'], sl['n'])) if sl else 'n/a'} | {o['precision']:.3f} | {o['f1']:.3f} | {m['pr_auc_rows']:.3f} | {m['fa_per_hour']:.2f} ({m['fa_upper95']:.2f}) | {o['delay_median_s']:.1f} / {o['delay_p90_s']:.1f} |")
        L.append("")
    Path("reports_v7/kinematic_week3_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"val": val, "test": test}[sys.argv[1]]()
