"""Borrowed-methods amendment 1: every method at the same false-alarm level (configs/borrowed_v6_amend1.json).

    python -m ten_layer_detector.v6_match
Thresholds are set on sim_b6_match (clean, 83.3 h) so the 95% upper Poisson bound of the false-alarm rate is
at most 1 per hour, checked on sim_b6_verify (clean, 41.7 h); detection and delay are measured on the attacked
validation sessions (sim_b6_val validation split and sim_b6_weakval). 12-point curves for every method."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from .baselines import nayfeh_gnss_only
from .baselines.xie_layer2 import hold
from .config import ProjectConfig
from .layers.base import is_clean_session, persistent_alarm
from .metrics import fa_target_threshold, rising_edges
from .r2_run import fit_arm, load_split, reset_ids_of, three_way
from .v4_a2 import load_splits as load_v4_splits
from .v4_a3a4 import build, chosen_cols, rule_kw
from .v4_study import Rule, calibrate_rule, session_scores
from .v6_run import B1_COLS, B2_COLS, B3_COLS, _cascade_job, cascade_alarms, cascade_stats, evaluate_alarms, grid_thresholds

RATES = (0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)  # clean events per hour on the matching set


def kmax(hours: float, bound: float = 1.0) -> int:
    """Largest event count whose 95% upper Poisson bound over `hours` is at most `bound` per hour."""
    k = 0
    while chi2.ppf(0.975, 2 * (k + 2)) / 2 / hours <= bound:
        k += 1
    return k


def clean_hours(split) -> float:
    return sum(a.sum() * 0.1 / 3600.0 for (s, _), a in zip(split.items, split.active) if is_clean_session(s))


def thr_for_events(scores_clean, hours, events, k):
    pooled = np.concatenate([v[np.isfinite(v)] for v in scores_clean])
    start = float(np.percentile(pooled, 90.0))
    return fa_target_threshold(scores_clean, hours, start, events / hours, k)


def run():
    cfg4 = ProjectConfig.load("configs/sim_v4.json").detector
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    _, v4splits, _ = load_v4_splits(cfg4)
    cols = chosen_cols(v4splits)
    d, tr, ca, va = three_way("datasets/sim_b6_val", cfg)
    dw, weak = load_split("datasets/sim_b6_weakval", cfg)
    dm, match = load_split("datasets/sim_b6_match", cfg)
    dv, verify = load_split("datasets/sim_b6_verify", cfg)
    att = {"val": (va, reset_ids_of(d)), "weak": (weak, reset_ids_of(dw))}
    h_match, h_verify = clean_hours(match), clean_hours(verify)
    ev_cap = kmax(h_match)
    out = {"matched_events_cap": ev_cap, "match_hours": h_match, "verify_hours": h_verify, "methods": {}}
    print("matched cap: at most", ev_cap, "events in", round(h_match, 1), "h (95% upper bound <= 1/h)", flush=True)

    def score_method(name, group, scores_by_set, k):
        """scores_by_set: dict set -> list of per-session score arrays (warm-up rows -inf)."""
        mscores = [sc for sc, (s, _) in zip(scores_by_set["match"], match.items) if is_clean_session(s)]
        res = {"group": group, "k": k, "matched": None, "curve": []}
        thr_m = thr_for_events(mscores, h_match, ev_cap, k)
        points = [("matched", thr_m)] + [(f"rate_{r}", thr_for_events(mscores, h_match, max(0, int(round(r * h_match))), k)) for r in RATES]
        for label, thr in points:
            row = {"label": label, "threshold": thr}
            for sname, (sp, rid) in att.items():
                row[sname] = evaluate_alarms([persistent_alarm(sc, thr, k) for sc in scores_by_set[sname]], sp, rid)
            for sname, sp in (("match", match), ("verify", verify)):
                row[sname] = evaluate_alarms([persistent_alarm(sc, thr, k) for sc in scores_by_set[sname]], sp, set())
            (res.__setitem__("matched", row) if label == "matched" else res["curve"].append(row))
        out["methods"][name] = res
        m = res["matched"]
        print(f"{name:7} [{group}] matched: det {m['val']['detection']:.3f} ct {m['val']['consistent_takeover']:.2f} med {m['val']['delay_median_s']:.1f} p90 {m['val']['delay_p90_s']:.1f} weak {m['weak']['detection']:.3f} | FA match {m['match']['fa_per_hour']:.2f} verify {m['verify']['fa_per_hour']:.2f} (<= {m['verify']['fa_upper95']:.2f})", flush=True)
        Path("results/v6_match.json").write_text(json.dumps(out, indent=2, default=float))

    sets = {"val": va, "weak": weak, "match": match, "verify": verify}
    r0 = build("M2_ensemble_0.25", cols, v4splits, cfg4)
    sc = {k: session_scores(r0, v) for k, v in sets.items()}
    score_method("R0", "full_inputs", sc, 5)
    variants = {"B0": (cols, "M2"), "B1": (cols + B1_COLS, "M2"), "B2": (cols + B2_COLS, "M2"), "B3": (cols + B3_COLS, "M2")}
    for name, (cc, _) in variants.items():
        scorer, _ = fit_arm(cc, tr, ca, cfg)
        score_method(name, "full_inputs", {k: session_scores(scorer, v) for k, v in sets.items()}, 5)
    g1 = build("M1_xgboost", cols, (tr, ca), cfg)
    score_method("G1", "full_inputs", {k: session_scores(g1, v) for k, v in sets.items()}, 5)
    n1c = nayfeh_gnss_only.columns(cols)
    n1 = build("M1_lightgbm", n1c, (tr, ca), cfg)
    score_method("N1", "gnss_only", {k: session_scores(n1, v) for k, v in sets.items()}, 5)
    g1g = build("M1_xgboost", n1c, (tr, ca), cfg)
    score_method("G1g", "gnss_only", {k: session_scores(g1g, v) for k, v in sets.items()}, 5)
    for name, col in (("X1", "dr_pos_m"), ("X2", "x2_nis_window")):
        stream = {}
        for k, v in sets.items():
            arrs = []
            for (s, f), a in zip(v.items, v.active):
                x = f[col].to_numpy(float).copy()
                x[~a] = -np.inf
                arrs.append(x)
            stream[k] = arrs
        score_method(name, "full_inputs", stream, 1)
    # X3: the cascade. Clean sets use the training-time (oracle-gated) statistics, attacked sets the run-time cascade.
    from .v6_run import cascade_stats as _stats

    tr_s, ca_s = [s for s, _ in tr.items], [s for s, _ in ca.items]
    tr_stats, ca_stats = _stats(tr_s), _stats(ca_s)
    _, b_best, _, _ = grid_thresholds(tr_s, tr_stats, ca_s, ca_stats, cfg.fa_per_hour_target)
    base = np.array(b_best["thr"])
    m_stats, v_stats = _stats([s for s, _ in match.items]), _stats([s for s, _ in verify.items])

    def events(stats, sessions, alpha):
        thr = base * alpha
        n = 0
        for st, s in zip(stats, sessions):
            if is_clean_session(s):
                al = (st["s_pos"] > thr[0]) | (st["s_vel"] > thr[1]) | (st["res"] > thr[2])
                n += rising_edges(al)
        return n

    ms = [s for s, _ in match.items]
    alphas = np.geomspace(0.3, 30.0, 140)  # widened from 3.0 after the validation run showed X3 could not reach the budget on the quantile grid
    ev = {float(a): events(m_stats, ms, a) for a in alphas}
    ok = [a for a, e in ev.items() if e <= ev_cap]
    a_star = min(ok) if ok else float(alphas[-1])
    curve_alphas = []
    for r in RATES:
        cand = [a for a, e in ev.items() if e <= r * h_match]
        curve_alphas.append(min(cand) if cand else float(alphas[-1]))
    res = {"group": "full_inputs", "k": "native", "alpha_star": a_star, "base_thr": list(base), "curve": [], "matched": None}
    for label, a in [("matched", a_star)] + [(f"rate_{r}", ca_) for r, ca_ in zip(RATES, curve_alphas)]:
        thr = tuple(float(x) for x in base * a)
        row = {"label": label, "alpha": a, "threshold": thr}
        for sname, (sp, rid) in att.items():
            al, _, _ = cascade_alarms([s for s, _ in sp.items], thr)
            row[sname] = evaluate_alarms(al, sp, rid)
        for sname, sp, stats in (("match", match, m_stats), ("verify", verify, v_stats)):
            sessions = [s for s, _ in sp.items]
            al = []
            for st, s in zip(stats, sessions):
                a_ = (st["s_pos"] > thr[0]) | (st["s_vel"] > thr[1]) | (st["res"] > thr[2])
                al.append(hold(st["rows"], a_.astype(float), len(s)).astype(bool))
            row[sname] = evaluate_alarms(al, sp, set())
        (res.__setitem__("matched", row) if label == "matched" else res["curve"].append(row))
    out["methods"]["X3"] = res
    m = res["matched"]
    print(f"X3      [full_inputs] matched: det {m['val']['detection']:.3f} ct {m['val']['consistent_takeover']:.2f} med {m['val']['delay_median_s']:.1f} p90 {m['val']['delay_p90_s']:.1f} weak {m['weak']['detection']:.3f} | FA match {m['match']['fa_per_hour']:.2f} verify {m['verify']['fa_per_hour']:.2f}", flush=True)
    Path("results/v6_match.json").write_text(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    run()
