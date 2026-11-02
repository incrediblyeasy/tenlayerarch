"""Xie-method comparison on validation data (configs/xie_v7_plan.json).

    python -m ten_layer_detector.v7_xie_run

Uses sim_v4_val (train / calibration / validation by session), sim_v4_weakval and sim_v4_fahold only.
Never reads sim_v4_test or sim_v4_weaktest. Writes results/v7_xie_val.json and reports_v7/xie_validation.md.
"""
from __future__ import annotations

import itertools
import json
import zlib
from pathlib import Path

import numpy as np

from .baselines.xie_layer2 import hold
from .config import ProjectConfig
from .dataset import load_sessions
from .layers.base import is_clean_session
from .metrics import rate
from .splits import split_three_way
from .v4_study import Split
from .v6_run import QUANTILES, cascade_alarms, cascade_stats, evaluate_alarms

OUT_JSON, OUT_MD = Path("results/v7_xie_val.json"), Path("reports_v7/xie_validation.md")
INF = float("inf")
MAX_FA_UPPER, DETECTION_MARGIN = 1.0, 0.02
PAPER_ONSET_S, PAPER_RAMP_S = 30.0, 10.0
PAPER_CASES = {"9m": (0.45, 4.5), "27m": (1.35, 13.5)}  # ramp rate m/s for 10 s, then step m (plan: paper_test)


def load(path, cfg):
    sessions, _ = load_sessions(path)
    return sessions


def make_split(sessions, cfg):
    return Split([(s, None) for s in sessions], cfg)


def window_arrays(sessions, stats):
    """Pools of decision-window statistics: clean, pre-onset (attacked) and post-onset (attacked) rows, as (3, n)."""
    clean, post = [], []
    for s, st in zip(sessions, stats):
        arr = np.stack((st["s_pos"], st["s_vel"], st["res"]))
        if is_clean_session(s):
            clean.append(arr)
        else:
            t = s["t_gnss_s"].to_numpy(float)[st["rows"]]
            post.append(arr[:, t >= float(s["attack_onset_s"].iloc[0])])
    cat = lambda xs: np.concatenate(xs, axis=1) if xs else np.zeros((3, 0))
    return cat(clean), cat(post)


def cal_events_per_hour(stats_clean, g):
    ev, n = 0, 0
    for st in stats_clean:
        al = (st["s_pos"] > g[0]) | (st["s_vel"] > g[1]) | (st["res"] > g[2])
        ev += int(np.sum(al[1:] & ~al[:-1]) + (1 if al[0] else 0))
        n += len(al)
    return ev / (n / 3600.0)  # one decision per second


def grid(tr_s, tr_stats, ca_s, ca_stats, target, layers):
    """Threshold grid for one arm. layers = (use_l1, use_l2). Returns the Eq. 20 choice, the budgeted choice and all rows."""
    ca_clean_stats = [st for s, st in zip(ca_s, ca_stats) if is_clean_session(s)]
    clean_cal, _ = window_arrays([s for s in ca_s if is_clean_session(s)], ca_clean_stats)
    _, post_tr = window_arrays(tr_s, tr_stats)
    cand = [[float(np.percentile(clean_cal[i], q)) for q in QUANTILES] for i in range(3)]
    use1, use2 = layers
    gp_c, gv_c, gr_c = (cand[0] if use1 else [INF]), (cand[1] if use1 else [INF]), (cand[2] if use2 else [INF])
    rows = []
    for g in itertools.product(gp_c, gv_c, gr_c):
        a_clean = (clean_cal[0] > g[0]) | (clean_cal[1] > g[1]) | (clean_cal[2] > g[2])
        a_post = (post_tr[0] > g[0]) | (post_tr[1] > g[1]) | (post_tr[2] > g[2])
        rows.append({"thr": g, "p_fa": float(a_clean.mean()), "p_md": float(1.0 - a_post.mean()), "cal_events_per_hour": cal_events_per_hour(ca_clean_stats, g)})
    eq20 = min(rows, key=lambda r: r["p_fa"] + r["p_md"])
    ok = [r for r in rows if r["cal_events_per_hour"] <= target]
    budget = min(ok, key=lambda r: (r["p_md"], r["cal_events_per_hour"])) if ok else None
    return eq20, budget, rows


def fmt_thr(g):
    return "(" + ", ".join("off" if x == INF else f"{x:.3g}" for x in g) + ")"


def inject_paper_attack(session, rate_mps, step_m, seed):
    """Hybrid ramp-and-step on lat/lon only (velocity untouched); in memory. Returns a copy labelled as attacked."""
    s = session.copy()
    t = s["t_gnss_s"].to_numpy(float)
    sid = zlib.crc32(str(session["session_id"].iloc[0]).encode()) % (2**31)  # stable across processes (hash() is not)
    rng = np.random.default_rng([seed, sid])
    h = rng.uniform(0, 2 * np.pi)
    tau = np.clip(t - PAPER_ONSET_S, 0.0, None)
    mag = rate_mps * np.minimum(tau, PAPER_RAMP_S) + step_m * (tau > PAPER_RAMP_S)
    lat0 = np.deg2rad(s["lat_deg"].iloc[0])
    r = 6378137.0
    s["lat_deg"] = s["lat_deg"] + np.rad2deg(mag * np.cos(h) / r)
    s["lon_deg"] = s["lon_deg"] + np.rad2deg(mag * np.sin(h) / (r * np.cos(lat0)))
    s["label"] = (t >= PAPER_ONSET_S).astype(int)
    s["attack_onset_s"] = PAPER_ONSET_S
    s["attack_type"] = "paper_ramp_step"
    s["session_id"] = str(session["session_id"].iloc[0]) + "_paper"
    return s


def paper_test(thr_by_arm, clean_val, cfg):
    out = {}
    for case, (rate_mps, step_m) in PAPER_CASES.items():
        sess = [inject_paper_attack(s, rate_mps, step_m, 0) for s in clean_val]
        split = make_split(sess, cfg)
        out[case] = {}
        for arm, thr in thr_by_arm.items():
            al, _, _ = cascade_alarms(sess, tuple(thr))
            r = evaluate_alarms(al, split, set())
            out[case][arm] = {"detection": r["detection"], "ci95": r["detection_ci95"], "delay_median_s": r["delay_median_s"], "delay_p90_s": r["delay_p90_s"], "n": len(sess)}
    return out


def fmt_rate(r):
    return f"{r['rate']:.3f} [{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}] (n={r['n']})"


def rate_dict(v, n):
    r = rate(int(round(v * n)), n)
    return {"rate": r["rate"], "ci95": r["ci95"], "k": r["k"], "n": r["n"]}


def main():
    cfg = ProjectConfig.load("configs/sim_v4.json").detector
    sessions = load("datasets/sim_v4_val", cfg)
    tr_s, ca_s, va_s = split_three_way(sessions, cfg.train_fraction, cfg.calibration_fraction, seed=cfg.split_seed)
    weak_s, fah_s = load("datasets/sim_v4_weakval", cfg), load("datasets/sim_v4_fahold", cfg)
    print("sessions: train", len(tr_s), "cal", len(ca_s), "val", len(va_s), "weak", len(weak_s), "fahold", len(fah_s), flush=True)
    sets = {"val": make_split(va_s, cfg), "weak": make_split(weak_s, cfg), "fahold": make_split(fah_s, cfg)}
    raw = {"val": va_s, "weak": weak_s, "fahold": fah_s}

    tr_stats, ca_stats = cascade_stats(tr_s), cascade_stats(ca_s)
    print("threshold-selection statistics done", flush=True)

    layers = {"XL1": (True, False), "XL2": (False, True), "XC": (True, True)}
    chosen, res, notes, grids = {}, {}, [], {}
    for arm, lay in layers.items():
        eq20, budget, rows = grid(tr_s, tr_stats, ca_s, ca_stats, cfg.fa_per_hour_target, lay)
        grids[arm] = len(rows)
        if arm == "XC":
            chosen["XC"] = eq20
            chosen["XC_budget"] = budget
        elif arm == "XL1":
            chosen["XL1"], chosen["XL1_budget"] = eq20, budget
        else:
            chosen["XL2"], chosen["XL2_budget"] = eq20, budget
    for name, c in chosen.items():
        if c is None:
            notes.append(f"{name}: no grid combination keeps clean calibration events <= {cfg.fa_per_hour_target}/h; arm not run (reported as unreachable, not as zero).")
    order = ["XC", "XL1", "XL2", "XC_budget", "XL1_budget", "XL2_budget"]
    for name in order:
        c = chosen[name]
        if c is None:
            continue
        al = {s: cascade_alarms(raw[s], tuple(c["thr"]))[0] for s in sets}
        r = {s: evaluate_alarms(al[s], sets[s], set()) for s in sets}
        res[name] = {"thr": list(c["thr"]), "p_fa": c["p_fa"], "p_md": c["p_md"], "cal_events_per_hour": c["cal_events_per_hour"], **r}
        n_ct_v, n_ct_w = r["val"]["n_consistent_takeover"], r["weak"]["n_consistent_takeover"]
        res[name]["val"]["consistent_takeover_ci"] = rate_dict(r["val"]["consistent_takeover"], n_ct_v) if n_ct_v else None
        print(name, fmt_thr(c["thr"]), f"det {r['val']['detection']:.3f} ct {r['val']['consistent_takeover']:.2f} p90 {r['val']['delay_p90_s']:.1f} "
              f"weak {r['weak']['detection']:.3f} FA {sum(p['events'] for p in r['fahold']['fa_per_platform'].values())} ev upper {r['fahold']['fa_upper95']:.2f}", flush=True)

    clean_val = [s for s in va_s if is_clean_session(s)]
    paper = paper_test({n: res[n]["thr"] for n in ("XC", "XL1", "XL2")}, clean_val, cfg)

    g = json.loads(Path("results/v7_gormus_val.json").read_text())["arms"]["R0"]
    r0 = {"detection": g["val"]["detection"], "consistent_takeover": g["val"]["consistent_takeover"], "delay_median_s": g["val"]["delay_median_s"],
          "delay_p90_s": g["val"]["delay_p90_s"], "weak": g["weak"]["detection"]["rate"], "fa_per_hour": g["fahold"]["fa_per_hour"], "fa_events": g["fahold"]["fa_events"],
          "clean_hours": g["fahold"]["clean_hours"], "fa_upper95": g["fahold"]["upper95"]}
    xc = res["XC"]
    fa_ok = xc["fahold"]["fa_upper95"] <= MAX_FA_UPPER
    det_ok = xc["val"]["detection"] >= r0["detection"]["rate"] - DETECTION_MARGIN
    ct_ok = xc["val"]["consistent_takeover"] >= r0["consistent_takeover"]["rate"]
    dec = {"false_alarm_upper95_le_1": bool(fa_ok), "detection_within_0.02_of_R0": bool(det_ok), "consistent_takeover_ge_R0": bool(ct_ok), "run_fresh_test": bool(fa_ok and (det_ok or ct_ok))}
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps({"arms": res, "R0": r0, "paper_test": paper, "decision": dec, "notes": notes, "grid_sizes": grids}, indent=2, default=float))
    write_report(res, r0, paper, dec, notes, len(clean_val))
    print("decision:", dec, flush=True)


def write_report(res, r0, paper, dec, notes, n_clean):
    f_ = lambda r: f"{r['val']['detection']:.3f}"
    L = ["# Xie-method comparison on validation data (simulated)", "",
         "Plan: `configs/xie_v7_plan.json` (committed before any run). Datasets: `sim_v4_val` (train / calibration / validation split by session), "
         "`sim_v4_weakval`, `sim_v4_fahold`. `sim_v4_test` and `sim_v4_weaktest` were not used.", "",
         "Xie's two-layer method (`baselines/xie_layer1.py`, `xie_layer2.py`) was run on our **simulated** sessions, not on its own data. Alarm: its native decision every 1 s, no persistence. "
         "Thresholds from the grid in the plan, set on clean calibration sessions (plus the train-split attacked windows for the P_MD term of Eq. 20). "
         "All IMU columns the method needs (accelerometer, gyroscope, attitude) exist, so no arm is marked not applicable.", "",
         "## Every arm, same sessions", "",
         "| Arm | Detection (val) | Consistent takeover (val) | Median / p90 delay (s) | FA/h on fahold (upper 95%) | Detection (weak) | Consistent takeover (weak) |", "|---|---|---|---|---|---|---|"]
    L.append(f"| R0 (ours, from the Gormus run) | {fmt_rate(r0['detection'])} | {fmt_rate(r0['consistent_takeover'])} | {r0['delay_median_s']:.1f} / {r0['delay_p90_s']:.1f} | "
             f"{r0['fa_per_hour']:.2f} ({r0['fa_events']} events, {r0['clean_hours']:.1f} h; upper {r0['fa_upper95']:.2f}) | {r0['weak']:.3f} | n/a here |")
    for name, r in res.items():
        v, w, fh = r["val"], r["weak"], r["fahold"]
        ev = sum(p["events"] for p in fh["fa_per_platform"].values())
        ct = fmt_rate(v["consistent_takeover_ci"]) if v.get("consistent_takeover_ci") else "n/a"
        L.append(f"| {name} | {v['detection']:.3f} [{v['detection_ci95'][0]:.3f}, {v['detection_ci95'][1]:.3f}] | {ct} | {v['delay_median_s']:.1f} / {v['delay_p90_s']:.1f} | "
                 f"{fh['fa_per_hour']:.2f} ({ev} events, {fh['clean_hours']:.1f} h; upper {fh['fa_upper95']:.2f}) | {w['detection']:.3f} | {w['consistent_takeover']:.2f} (n={w['n_consistent_takeover']}) |")
    L += ["", "Arms: XC = full cascade, thresholds by the paper's Eq. 20 (primary). XL1 = Layer 1 alone. XL2 = Layer 2 alone. *_budget = the same with thresholds chosen for the lowest "
          "missed detection under 0.5 clean events/h on calibration (our common alarm budget). R0 = our locked v4 primary, copied from `results/v7_gormus_val.json`.", "",
          "## Thresholds chosen", "", "| Arm | (gamma_pos, gamma_vel, gamma_res) | P_FA (cal windows) | P_MD (train windows) | Cal events/h |", "|---|---|---|---|---|"]
    for name, r in res.items():
        L.append(f"| {name} | {fmt_thr(r['thr'])} | {r['p_fa']:.4f} | {r['p_md']:.3f} | {r['cal_events_per_hour']:.2f} |")
    types = sorted(res["XC"]["val"]["per_type"])
    L += ["", "## Detection by attack type (validation)", "", "| Arm | " + " | ".join(types) + " |", "|---|" + "---|" * len(types)]
    for name, r in res.items():
        L.append(f"| {name} | " + " | ".join(f"{r['val']['per_type'][t]:.2f}" for t in types) + " |")
    L += ["", "## Ordinary vs matched-power attackers (validation)", "", "| Arm | Ordinary | Matched |", "|---|---|---|"]
    for name, r in res.items():
        L.append(f"| {name} | {r['val']['detection_ordinary']:.3f} | {r['val']['detection_matched']:.3f} |")
    L += ["", f"## Xie's own test on our sessions ({n_clean} clean validation sessions, attack injected in memory)", "",
          "Hybrid ramp-and-step on the reported position, velocity untouched, onset 30 s: 9 m = ramp 0.45 m/s for 10 s then a 4.5 m step; 27 m = ramp 1.35 m/s then a 13.5 m step. "
          "The ramp/step split is our construction (plan: `paper_test`). Thresholds are those above, unchanged.", "",
          "| Case | Arm | Detection | Median / p90 delay (s) |", "|---|---|---|---|"]
    for case, arms in paper.items():
        for name, r in arms.items():
            L.append(f"| {case} | {name} | {r['detection']:.3f} [{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}] (n={r['n']}) | {r['delay_median_s']:.1f} / {r['delay_p90_s']:.1f} |")
    L += ["", "Compare with the table above: the simulator's attacks differ from the paper's in type (consistent and dynamic takeovers move velocity with position; steps are 5-100 m), not in sensor.", "",
          "## Decision rule (written in the plan before the run)", "",
          "Run a fresh-data comparison only if XC has false-alarm upper 95% <= 1.0/h on `sim_v4_fahold` AND (detection >= R0 - 0.02 OR consistent-takeover detection >= R0).", "",
          f"- False-alarm upper 95% bound <= 1.0/h: **{dec['false_alarm_upper95_le_1']}** (XC upper {res['XC']['fahold']['fa_upper95']:.2f})",
          f"- Detection within 0.02 of R0: **{dec['detection_within_0.02_of_R0']}** (XC {f_(res['XC'])}, R0 {r0['detection']['rate']:.3f})",
          f"- Consistent takeover >= R0: **{dec['consistent_takeover_ge_R0']}** (XC {res['XC']['val']['consistent_takeover']:.2f}, R0 {r0['consistent_takeover']['rate']:.2f})",
          f"- **Fresh test comparison warranted: {dec['run_fresh_test']}**", ""]
    L.append("The rule is not met, so no fresh test set was generated. The validation numbers above are the result: the Xie method as described does not reach our detector on these sessions."
             if not dec["run_fresh_test"] else "The rule is met. A fresh test set with new seeds would be generated, the config locked and run once; that step was not done here.")
    L += ["", "## What was and was not done", "",
          "- Earth-rotation and transport-rate terms of Eq. (27) are omitted (the simulated IMU has none); v_thre = 1.0 m/s (not given in the paper).",
          "- The paper's Table II lists sensor noise, durations and update periods only, so the earlier claim that Xie's sensor is \"far more precise\" is not supported and is not made. "
          "The fair difference is the attack type: Xie tested ramp-and-step offsets of 9-27 m, not consistent takeovers.",
          "- Eq. 20 needs attacked windows for P_MD; the train-split attacked windows were used for that term only (no model fitted, no validation data).",
          "- Sample sizes are small for consistent takeovers (see n); read the intervals, not just the points."]
    if notes:
        L += ["", "## Notes from the run", ""] + [f"- {n}" for n in notes]
    OUT_MD.parent.mkdir(exist_ok=True)
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
