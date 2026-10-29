"""Borrowed-methods plan (configs/borrowed_v6_plan.json): variants B0-B3, G1, N1 and the paper baselines X1, X2, X3.

    python -m ten_layer_detector.v6_run val
Validation only. Fits use sim_b6_val train, thresholds its calibration split, false alarms are
checked per aircraft type on sim_b6_fahold."""
from __future__ import annotations

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .baselines import nayfeh_gnss_only
from .baselines.xie_layer2 import hold, run_cascade
from .config import ProjectConfig
from .layers.base import is_clean_session, persistent_alarm
from .metrics import fa_target_threshold, session_outcome, summarize_outcomes
from .r2_run import PLATFORMS, fit_arm, hold_mask, load_split, reset_ids_of, three_way
from .splits import session_type
from .v4_a2 import load_splits as load_v4_splits
from .v4_a3a4 import build, chosen_cols, rule_kw
from .v4_study import Rule, calibrate_rule, fa_ci, session_scores
from .v4_test import platform

B1_COLS, B2_COLS, B3_COLS = ["mad_dd", "rho_va", "slope_p"], ["drift_corr_resid"], ["dr_pos_m", "dr_head_rad"]
QUANTILES = (90.0, 95.0, 98.0, 99.0, 99.5, 99.9)


def evaluate_alarms(alarms, split, reset_ids):
    """Metrics from one boolean alarm array per session (same fields as r2_run.evaluate)."""
    clean, attacked, per_plat = [], {}, {p: {"events": 0, "hours": 0.0, "det": []} for p in PLATFORMS}
    ct, matched, ordinary = [], [], []
    detected = {}
    for alarm, (s, _), act in zip(alarms, split.items, split.active):
        sid = str(s["session_id"].iloc[0])
        p = platform(sid)
        t = s["t_gnss_s"].to_numpy(float)
        if is_clean_session(s):
            o = session_outcome(alarm, t, None, act)
            clean.append(o)
            per_plat[p]["events"] += o["fa_events"]
            per_plat[p]["hours"] += o["clean_s"] / 3600.0
        else:
            o = session_outcome(alarm, t, float(s["attack_onset_s"].iloc[0]), act)
            attacked.setdefault(session_type(s), []).append(o)
            per_plat[p]["det"].append(o["detected"])
            detected[sid] = bool(o["detected"])
            (matched if "_m_" in sid else ordinary).append(o["detected"])
            if session_type(s) == "consistent_takeover":
                ct.append(o["detected"])
    out = {"fa_per_platform": {p: {"events": v["events"], "hours": v["hours"], "rate": v["events"] / v["hours"] if v["hours"] else float("nan"),
                                    "upper95": fa_ci(v["events"], v["hours"]) if v["hours"] else float("nan")} for p, v in per_plat.items()}}
    if clean:
        ev, hrs = sum(o["fa_events"] for o in clean), sum(o["clean_s"] for o in clean) / 3600.0
        out.update(fa_events=ev, clean_hours=hrs, fa_per_hour=ev / hrs, fa_upper95=fa_ci(ev, hrs))
    if attacked:
        m = summarize_outcomes(clean or [{"fa_events": 0, "clean_s": 1.0, "alarmed": False}], attacked)
        out.update(detection=m["all_attacks"]["rate"], detection_ci95=m["all_attacks"]["ci95"], delay_median_s=m["delay_median_s"], delay_p90_s=m["delay_p90_s"],
                   consistent_takeover=float(np.mean(ct)) if ct else float("nan"), n_consistent_takeover=len(ct),
                   per_type={a: r["rate"] for a, r in m["per_type"].items()},
                   delay_median_by_type={a: (float(np.median([o["delay_s"] for o in outs if o["detected"]])) if any(o["detected"] for o in outs) else float("nan")) for a, outs in attacked.items()},
                   delay_p90_by_type={a: (float(np.percentile([o["delay_s"] for o in outs if o["detected"]], 90)) if any(o["detected"] for o in outs) else float("nan")) for a, outs in attacked.items()},
                   detected=detected,
                   detection_matched=float(np.mean(matched)) if matched else float("nan"), detection_ordinary=float(np.mean(ordinary)) if ordinary else float("nan"))
    return out


def alarms_from_scores(scores, thr, k, split):
    return [persistent_alarm(sc, thr, k) for sc in scores]


def _cascade_job(args):
    frame, thr, oracle = args
    r = run_cascade(frame, thr=thr, oracle=oracle)
    return {"rows": r["rows"], "s_pos": r["s_pos"], "s_vel": r["s_vel"], "res": r["res"], "alarm": r["alarm"]}


def cascade_stats(sessions, workers=20):
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_cascade_job, [(s, None, True) for s in sessions], chunksize=8))


def cascade_alarms(sessions, thr, workers=20):
    t0 = time.perf_counter()
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_cascade_job, [(s, thr, False) for s in sessions], chunksize=8))
    elapsed = time.perf_counter() - t0
    n_dec = sum(len(r["rows"]) for r in res)
    return [hold(r["rows"], r["alarm"].astype(float), len(s)).astype(bool) for r, s in zip(res, sessions)], elapsed, n_dec


def grid_thresholds(tr_sessions, tr_stats, ca_sessions, ca_stats, target_per_hour):
    """X3a (Eq. 20: minimise P_FA + P_MD) and X3b (minimise P_MD within the clean-event budget) over the quantile grid."""
    clean = [(s, st) for s, st in zip(tr_sessions, tr_stats) if is_clean_session(s)]
    pool = lambda key: np.concatenate([st[key] for _, st in clean])
    cand = {k: [float(np.percentile(pool(k), q)) for q in QUANTILES] for k in ("s_pos", "s_vel", "res")}
    fa_w, miss_w = {}, {}
    # window-level arrays on the training sessions
    pre, post = [], []
    for s, st in zip(tr_sessions, tr_stats):
        t = s["t_gnss_s"].to_numpy(float)[st["rows"]]
        if is_clean_session(s):
            pre.append(np.stack((st["s_pos"], st["s_vel"], st["res"])))
        else:
            on = float(s["attack_onset_s"].iloc[0])
            m = t >= on
            pre.append(np.stack((st["s_pos"][~m], st["s_vel"][~m], st["res"][~m])))
            post.append(np.stack((st["s_pos"][m], st["s_vel"][m], st["res"][m])))
    pre, post = np.concatenate(pre, axis=1), np.concatenate(post, axis=1)
    cal_clean = [st for s, st in zip(ca_sessions, ca_stats) if is_clean_session(s)]
    cal_hours = sum(len(st["rows"]) for st in cal_clean) * 1.0 / 3600.0  # one decision per second
    best_a, best_b, rows = None, None, []
    for gp, gv, gr in itertools.product(cand["s_pos"], cand["s_vel"], cand["res"]):
        a_pre = (pre[0] > gp) | (pre[1] > gv) | (pre[2] > gr)
        a_post = (post[0] > gp) | (post[1] > gv) | (post[2] > gr)
        p_fa, p_md = float(a_pre.mean()), float(1.0 - a_post.mean())
        events = 0
        for st in cal_clean:
            al = (st["s_pos"] > gp) | (st["s_vel"] > gv) | (st["res"] > gr)
            events += int(np.sum(al[1:] & ~al[:-1]) + (1 if al[0] else 0))
        rate = events / cal_hours
        rows.append({"thr": (gp, gv, gr), "p_fa": p_fa, "p_md": p_md, "cal_events_per_hour": rate})
    best_a = min(rows, key=lambda r: r["p_fa"] + r["p_md"])
    ok = [r for r in rows if r["cal_events_per_hour"] <= target_per_hour]
    best_b = min(ok, key=lambda r: (r["p_md"], r["cal_events_per_hour"])) if ok else max(rows, key=lambda r: min(r["thr"]))
    return best_a, best_b, rows, bool(ok)


def main():
    stage = sys.argv[1]
    cfg4 = ProjectConfig.load("configs/sim_v4.json").detector
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    _, v4splits, _ = load_v4_splits(cfg4)
    cols = chosen_cols(v4splits)
    r0_scorer = build("M2_ensemble_0.25", cols, v4splits, cfg4)
    r0_thr = calibrate_rule(r0_scorer, Rule(cfg=cfg4, **rule_kw("persistence_k5")), v4splits[1]).thr
    d, tr, ca, va = three_way("datasets/sim_b6_val", cfg)
    dw, weak = load_split("datasets/sim_b6_weakval", cfg)
    dh, fah = load_split("datasets/sim_b6_fahold", cfg)
    sets = {"val": (va, reset_ids_of(d)), "weak": (weak, reset_ids_of(dw)), "fahold": (fah, set())}
    out = {"variants": {}, "notes": {}}

    def record(name, alarms_by_set, extra=None):
        res = {s: evaluate_alarms(alarms_by_set[s], sets[s][0], sets[s][1]) for s in sets}
        if extra:
            res["extra"] = extra
        out["variants"][name] = res
        f = res["fahold"]["fa_per_platform"]
        print(f"{name:12} det {res['val']['detection']:.3f} ct {res['val']['consistent_takeover']:.2f} p90 {res['val']['delay_p90_s']:.1f} weak {res['weak']['detection']:.3f} FA/type",
              {p[-6:]: (v["events"], round(v["upper95"], 2)) for p, v in f.items()}, flush=True)
        Path("results/v6_val.json").write_text(json.dumps(out, indent=2, default=float))

    def model_variant(name, scorer, thr, k=5):
        t0 = time.perf_counter()
        sc = {s: session_scores(scorer, sets[s][0]) for s in sets}
        n_rows = sum(len(x) for s in sets for x in sc[s])
        ms = 1000.0 * (time.perf_counter() - t0) / n_rows
        record(name, {s: alarms_from_scores(sc[s], thr, k, sets[s][0]) for s in sets}, {"ms_per_row_scoring": ms, "threshold": thr})
        return sc

    # reference models
    model_variant("R0_old", r0_scorer, r0_thr)
    scorer, rule = fit_arm(cols, tr, ca, cfg)
    model_variant("B0", scorer, rule.thr)
    for name, extra_cols in (("B1", B1_COLS), ("B2", B2_COLS), ("B3", B3_COLS)):
        sc_, ru_ = fit_arm(cols + extra_cols, tr, ca, cfg)
        model_variant(name, sc_, ru_.thr)
    # G1: XGBoost on the same features
    g = build("M1_xgboost", cols, (tr, ca), cfg)
    model_variant("G1", g, calibrate_rule(g, Rule(cfg=cfg, **rule_kw("persistence_k5")), ca).thr)
    # N1: receiver-only features
    n1cols = nayfeh_gnss_only.columns(cols)
    n1 = build("M1_lightgbm", n1cols, (tr, ca), cfg)
    out["notes"]["N1_columns"] = n1cols
    model_variant("N1", n1, calibrate_rule(n1, Rule(cfg=cfg, **rule_kw("persistence_k5")), ca).thr)
    # X1 and X2: single statistic, native decision (no persistence), same clean-event budget
    for name, col in (("X1", "dr_pos_m"), ("X2", "x2_nis_window")):
        cal_sc, hours = [], 0.0
        for (s, f), a in zip(ca.items, ca.active):
            if is_clean_session(s):
                v = f[col].to_numpy(float).copy()
                v[~a] = -np.inf
                cal_sc.append(v)
                hours += a.sum() * 0.1 / 3600.0
        start = float(np.percentile(np.concatenate([v[np.isfinite(v)] for v in cal_sc]), 99.9))
        thr = fa_target_threshold(cal_sc, hours, start, cfg.fa_per_hour_target, 1)
        al = {}
        for sname, (sp, _) in sets.items():
            al[sname] = []
            for (s, f), a in zip(sp.items, sp.active):
                v = f[col].to_numpy(float).copy()
                v[~a] = -np.inf
                al[sname].append(persistent_alarm(v, thr, 1))
        record(name, al, {"threshold": thr})
    # X3: Xie cascade
    tr_s = [s for s, _ in tr.items]
    ca_s = [s for s, _ in ca.items]
    t0 = time.perf_counter()
    tr_stats, ca_stats = cascade_stats(tr_s), cascade_stats(ca_s)
    a_best, b_best, grid_rows, ok = grid_thresholds(tr_s, tr_stats, ca_s, ca_stats, cfg.fa_per_hour_target)
    out["notes"]["X3_grid"] = {"X3a": a_best, "X3b": b_best, "budget_reachable": ok, "n_grid": len(grid_rows), "stats_seconds": time.perf_counter() - t0}
    for name, best in (("X3a", a_best), ("X3b", b_best)):
        al, ms_total, n_dec = {}, 0.0, 0
        for sname, (sp, _) in sets.items():
            a_, el, nd = cascade_alarms([s for s, _ in sp.items], tuple(best["thr"]))
            al[sname] = a_
            ms_total += el
            n_dec += nd
        record(name, al, {"thresholds": best["thr"], "p_fa_window": best["p_fa"], "p_md_window": best["p_md"], "cal_events_per_hour": best["cal_events_per_hour"], "seconds_per_decision_wall_20_procs": ms_total / n_dec})
    # improvement rule for B1-B3 against B0
    b0 = out["variants"]["B0"]
    out["rule"] = {}
    for name in ("B1", "B2", "B3"):
        v = out["variants"][name]
        ok_fa = all(x["upper95"] <= 1.0 for x in v["fahold"]["fa_per_platform"].values())
        checks = {"ct_gain_ge_0.05": v["val"]["consistent_takeover"] - b0["val"]["consistent_takeover"] >= 0.05,
                  "detection_not_down_0.02": v["val"]["detection"] >= b0["val"]["detection"] - 0.02, "every_type_upper95_le_1": ok_fa,
                  "p90_not_up_1s": v["val"]["delay_p90_s"] <= b0["val"]["delay_p90_s"] + 1.0}
        out["rule"][name] = {**checks, "passes": all(checks.values())}
    print("rule:", {k: v["passes"] for k, v in out["rule"].items()})
    Path("results/v6_val.json").write_text(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
