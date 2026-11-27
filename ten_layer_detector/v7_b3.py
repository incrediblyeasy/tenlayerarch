"""CODE_FIX_PLAN step 2: bounded position error (configs/b3_mitigation.json).

    python -m ten_layer_detector.v7_b3
Calibrates (L, T, R) per IMU grade on clean calibration sessions only, then measures the maximum position error with
and without the cap on the attacked evaluation sessions, against the session's unspoofed paired session."""
from __future__ import annotations

import itertools
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from .baselines.common import metric_xy
from .config import ProjectConfig
from .dataset import load_sessions
from .layers.base import is_clean_session
from .mitigation import CapParams, run_cap
from .sim import generate_session
from .splits import session_type, split_three_way
from .v4_test import platform

PLAN = json.loads(Path("configs/b3_mitigation.json").read_text())
GRID = [CapParams(L, T, R) for L, T, R in itertools.product(PLAN["grids"]["L_m"], PLAN["grids"]["T_s"], PLAN["grids"]["R_s"])]
QUIET = json.loads(Path("configs/sim_v5.json").read_text())["quiet"]
WARM = 10.0


def _hours(n, dt=0.1):
    return max(0.0, (n * dt - WARM)) / 3600.0


def _cal_job(frame):
    return [run_cap(frame, p)["hold_events"] for p in GRID], _hours(len(frame))


def _paired(frame, meta, grade):
    sid = str(meta["session_id"])
    realism = {"imu": "realistic", "ionosphere": True, "multipath": True, "platform": platform(sid), "quiet": QUIET, "imu_grade": grade}
    return generate_session(60.0, 10.0, "clean", None, sid, int(meta["seed"]), realism=realism)


def _eval_job(args):
    frame, meta, grade, params, attacked = args
    r = run_cap(frame, params)
    n = len(frame)
    out = {"sid": str(meta["session_id"]), "platform": platform(str(meta["session_id"])), "type": session_type(frame), "events": r["hold_events"], "hours": _hours(n)}
    if attacked:
        tw = _paired(frame, meta, grade)
        tn, te = metric_xy(tw)
        gn, ge = metric_xy(frame)
        t = frame["t_gnss_s"].to_numpy(float)
        post = t >= float(frame["attack_onset_s"].iloc[0])
        out["max_err_uncapped"] = float(np.hypot(gn - tn, ge - te)[post].max())
        out["max_err_capped"] = float(np.hypot(r["north"] - tn, r["east"] - te)[post].max())
        out["hold_frac_post"] = float(r["hold"][post].mean())
        out["held"] = bool(r["hold"][post].any())
    return out


def upper95(k, h):
    return float(chi2.ppf(0.975, 2 * (k + 1)) / 2 / h) if h else float("nan")


def run_grade(grade, cfg, pool):
    sessions, meta = load_sessions(f"datasets/b1_{grade}_val")
    mmap = {str(m["session_id"]): m for m in meta}
    _, ca, _ = split_three_way(sessions, cfg.train_fraction, cfg.calibration_fraction, seed=cfg.split_seed)
    cal = [s for s in ca if is_clean_session(s)]
    rows = list(pool.map(_cal_job, cal, chunksize=8))
    ev = np.sum([r[0] for r in rows], axis=0)
    hrs = sum(r[1] for r in rows)
    rate = ev / hrs
    table = [{"L": p.L_m, "T": p.T_s, "R": p.R_s, "events": int(e), "per_hour": float(r)} for p, e, r in zip(GRID, ev, rate)]
    best = {}
    for T, R in itertools.product(PLAN["grids"]["T_s"], PLAN["grids"]["R_s"]):
        ok = [x for x in table if x["T"] == T and x["R"] == R and x["per_hour"] <= 0.5]
        if ok:
            best[(T, R)] = min(ok, key=lambda x: x["L"])
    if not best:
        raise SystemExit(f"{grade}: no (L, T, R) meets 0.5 per hour on the calibration sessions")
    (T, R), pick = min(best.items(), key=lambda kv: (kv[1]["L"], kv[0][0], -kv[0][1]))
    params = CapParams(pick["L"], T, R)
    print(grade, "calibrated", params, f"({pick['events']} events in {hrs:.1f} clean calibration hours)", flush=True)
    # evaluation
    sev, mev = load_sessions(f"datasets/b1_{grade}_eval")
    mev = {str(m["session_id"]): m for m in mev}
    jobs = [(s, mev[str(s["session_id"].iloc[0])], grade, params, not is_clean_session(s)) for s in sev]
    res = list(pool.map(_eval_job, jobs, chunksize=4))
    sfa, mfa = load_sessions(f"datasets/b1_{grade}_fahold")
    mfa = {str(m["session_id"]): m for m in mfa}
    fa = list(pool.map(_eval_job, [(s, mfa[str(s["session_id"].iloc[0])], grade, params, False) for s in sfa], chunksize=8))
    by_type = defaultdict(list)
    for r in res:
        if "max_err_capped" in r:
            by_type[r["type"]].append(r)
    summary = {}
    q = lambda v, p: float(np.percentile(v, p))
    for t, rs in by_type.items():
        u, c = [r["max_err_uncapped"] for r in rs], [r["max_err_capped"] for r in rs]
        summary[t] = {"n": len(rs), "uncapped_median": q(u, 50), "uncapped_p95": q(u, 95), "capped_median": q(c, 50), "capped_p95": q(c, 95),
                      "hold_frac_mean": float(np.mean([r["hold_frac_post"] for r in rs])), "hold_frac_median": float(np.median([r["hold_frac_post"] for r in rs])),
                      "never_held": int(sum(not r["held"] for r in rs))}
    per_plat = defaultdict(lambda: [0, 0.0])
    for r in fa:
        per_plat[r["platform"]][0] += r["events"]
        per_plat[r["platform"]][1] += r["hours"]
    clean_eval = [r for r in res if "max_err_capped" not in r]
    fa_summary = {p: {"events": e, "hours": h, "per_hour": e / h, "upper95": upper95(e, h)} for p, (e, h) in per_plat.items()}
    tot_e, tot_h = sum(v[0] for v in per_plat.values()), sum(v[1] for v in per_plat.values())
    ct = summary.get("consistent_takeover")
    accept = {"p95_error_reduction": 1.0 - ct["capped_p95"] / ct["uncapped_p95"] if ct else float("nan"),
              "max_hold_per_hour_by_airframe": max(v["per_hour"] for v in fa_summary.values())}
    accept["accepted"] = bool(ct and accept["p95_error_reduction"] >= 0.5 and accept["max_hold_per_hour_by_airframe"] <= 1.0)
    return {"params": {"L_m": params.L_m, "T_s": params.T_s, "R_s": params.R_s}, "calibration_table": table, "calibration_hours": hrs, "per_attack_type": summary,
            "clean_holds": {"fahold_per_airframe": fa_summary, "fahold_total_per_hour": tot_e / tot_h, "fahold_total_upper95": upper95(tot_e, tot_h), "eval_clean_events": int(sum(r["events"] for r in clean_eval))},
            "acceptance": accept}


def main():
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    out = {}
    with ProcessPoolExecutor(22) as pool:
        for g in ("consumer", "tactical"):
            out[g] = run_grade(g, cfg, pool)
            Path("results/b3_mitigation.json").write_text(json.dumps(out, indent=2, default=float))
            a = out[g]["acceptance"]
            print(g, "params", out[g]["params"], "| consistent takeover p95 max error uncapped/capped:",
                  round(out[g]["per_attack_type"]["consistent_takeover"]["uncapped_p95"], 1), "/", round(out[g]["per_attack_type"]["consistent_takeover"]["capped_p95"], 1),
                  "| holds/h fahold", round(out[g]["clean_holds"]["fahold_total_per_hour"], 2), "| accepted:", a["accepted"], flush=True)


if __name__ == "__main__":
    main()
