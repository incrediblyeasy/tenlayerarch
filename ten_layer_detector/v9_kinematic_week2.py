"""KINEMATIC_CONSISTENCY_PLAN.md Week 2: CUSUM gate on the kinematic estimator residual (configs/kinematic_week2_plan.json).

    python -m ten_layer_detector.v9_kinematic_week2
Writes results/kinematic_week2.json and reports_v7/kinematic_week2.md."""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .config import DEFAULT_DETECTOR_CONFIG
from .features import local_ne
from .sim import generate_session
from .sim.realism import PLATFORMS
from .kinematic import kinematic_residual
from .v4_study import fa_ci

P2 = json.loads(Path("configs/kinematic_week2_plan.json").read_text())
P1 = json.loads(Path(P2["base"]).read_text())
QUIET = json.loads(Path("configs/sim_v5.json").read_text())["quiet"]
SIGMA, TREF, DT = P2["wind_sigma_mps"], P2["T_ref_s"], 0.1
START, HOLD = P2["gate"]["start_s"], P2["gate"]["hold_s"]


def realism(plat):
    cm = P1["command_model"]
    return {"imu": "realistic", "ionosphere": True, "multipath": True, "platform": plat, "quiet": QUIET, "imu_grade": P2["grade"],
            "commands": {"wind_sigma_mps": SIGMA, "wind_tau_s": cm["wind_tau_s"], "lag_s": cm["lag_s"]}}


def statistic(f):
    t = f["t_gnss_s"].to_numpy()
    r = kinematic_residual(f, DEFAULT_DETECTOR_CONFIG, SIGMA, TREF, P1["init_s"], **{k: P1["kinematic"][k] for k in ("sigma_acc", "sigma_bias_walk", "cmd_var_floor", "lag_comp_s")})
    b0, b1 = P1["stat"]["baseline_s"]
    r = r - r[(t >= b0) & (t < b1)].mean()
    n = int(round(P1["stat"]["smooth_s"] / DT))
    return t, np.convolve(np.r_[np.full(n - 1, r[0]), r], np.ones(n) / n, mode="valid")


def _job(args):
    pi, plat, kind, atype, n, seed0 = args
    out = []
    for i, sd in enumerate(np.random.SeedSequence(seed0 + 1000 * pi + {"clean": 0, "consistent_takeover": 100, "ramp": 200}[atype]).generate_state(n)):
        f, meta = generate_session(60.0, 10.0, atype, None, f"{plat}_{atype}_{i:04d}", int(sd), realism=realism(plat), return_metadata=True)
        t, s = statistic(f)
        row = {"platform": plat, "type": atype, "stat": s.astype(np.float32), "t": t}
        if atype != "clean":
            c = generate_session(60.0, 10.0, "clean", None, "c", int(sd), realism=realism(plat))
            (an, ae), (cn, ce) = local_ne(f), local_ne(c)
            row.update(onset=float(meta["attack_onset_s"]), offset=np.hypot(an - cn, ae - ce), rate=float(meta.get("rate_mps", np.nan)), accel=float(meta.get("accel_mps2", np.nan)))
        out.append(row)
    return out


def gate_events(s, t, k, h):
    """Alarm times of S = max(0, S + (r - k) dt) from START, restarting at 0 after each alarm."""
    S, ev = 0.0, []
    for x, ti in zip(s, t):
        if ti < START:
            continue
        S = max(0.0, S + (x - k) * DT)
        if S >= h:
            ev.append(float(ti))
            S = 0.0
    return ev


def main():
    n = P2["n"]
    jobs = [(i, p, "cal", "clean", n["cal_clean"], P2["seeds"]["calibration_clean"]) for i, p in enumerate(PLATFORMS)]
    jobs += [(i, p, "eval", a, n[f"eval_{a}"], P2["seeds"]["eval"]) for i, p in enumerate(PLATFORMS) for a in ("clean", "consistent_takeover", "ramp")]
    with ProcessPoolExecutor(8) as ex:
        parts = list(ex.map(_job, jobs))
    cal = [r for j, p in zip(jobs, parts) if j[2] == "cal" for r in p]
    ev = [r for j, p in zip(jobs, parts) if j[2] == "eval" for r in p]
    after = [r["stat"][r["t"] >= START] for r in cal]
    k = float(np.percentile(np.concatenate(after), 95))
    e99 = float(np.percentile(np.concatenate(after), 99))
    hours = sum(len(a) for a in after) * DT / 3600.0
    grid = np.geomspace(0.5, 2000.0, 160)
    events = [sum(len(gate_events(r["stat"], r["t"], k, h)) for r in cal) for h in grid]
    ok = [e / hours <= P2["gate"]["fa_margin_per_h"] for e in events]
    idx = max([i for i, v in enumerate(ok) if not v], default=-1) + 1
    h = float(grid[idx])
    res = {"k": k, "e99": e99, "h": h, "cal_hours": hours, "cal_fa_per_h": events[idx] / hours}
    # evaluation
    clean = [r for r in ev if r["type"] == "clean"]
    ch = sum(((r["t"] >= START).sum()) for r in clean) * DT / 3600.0
    evs = [gate_events(r["stat"], r["t"], k, h) for r in clean]
    n_ev = sum(map(len, evs))
    hold_rows = 0
    for r, e in zip(clean, evs):
        m = np.zeros(len(r["t"]), bool)
        for a in e:
            m |= (r["t"] >= a) & (r["t"] < a + HOLD)
        hold_rows += int(m[r["t"] >= START].sum())
    tot_rows = sum(int((r["t"] >= START).sum()) for r in clean)
    res["check2"] = {"events": n_ev, "hours": ch, "fa_per_h": n_ev / ch, "upper95": fa_ci(n_ev, ch), "pass": n_ev / ch < 1.0,
                     "per_platform": {p: (sum(len(e) for r, e in zip(clean, evs) if r["platform"] == p), sum(int((r["t"] >= START).sum()) for r in clean if r["platform"] == p) * DT / 3600.0) for p in PLATFORMS}}
    res["check4"] = {"hold_fraction": hold_rows / tot_rows, "pass": hold_rows / tot_rows < 0.05}
    viol, rows = [], []
    for r in ev:
        if r["type"] == "clean":
            continue
        a = [x for x in gate_events(r["stat"], r["t"], k, h) if x >= r["onset"]]
        i = int(np.searchsorted(r["t"], a[0])) if a else len(r["t"]) - 1
        und = float(r["offset"][i])
        row = {"platform": r["platform"], "type": r["type"], "detected": bool(a), "delay_s": (a[0] - r["onset"]) if a else None, "undetected_offset_m": und, "accel": r["accel"], "rate": r["rate"]}
        if r["type"] == "ramp":
            row["bound_m"] = k + e99 + float(np.sqrt(2 * r["rate"] * h))
            row["violates"] = und > row["bound_m"]
            viol.append(row["violates"])
        rows.append(row)
    res["check1"] = {"ramp_sessions": len(viol), "violations": int(sum(viol)), "pass": not any(viol), "max_excess_m": max((r["undetected_offset_m"] - r["bound_m"] for r in rows if "bound_m" in r), default=None)}
    res["gate_only"] = {}
    for ty in ("consistent_takeover", "ramp"):
        rs = [r for r in rows if r["type"] == ty]
        res["gate_only"][ty] = {"detected": float(np.mean([r["detected"] for r in rs])), "median_delay_s": float(np.median([r["delay_s"] for r in rs if r["detected"]])) if any(r["detected"] for r in rs) else None,
                                "by_platform": {p: float(np.mean([r["detected"] for r in rs if r["platform"] == p])) for p in PLATFORMS}}
    ct = [r for r in rows if r["type"] == "consistent_takeover"]
    res["gate_only"]["ct_by_accel"] = {"below_0.15": float(np.mean([r["detected"] for r in ct if r["accel"] < 0.15])), "at_least_0.15": float(np.mean([r["detected"] for r in ct if r["accel"] >= 0.15]))}
    Path("results/kinematic_week2.json").write_text(json.dumps({**res, "sessions": rows}, indent=1, default=float))
    c1, c2, c4, g = res["check1"], res["check2"], res["check4"], res["gate_only"]
    md = ["# Kinematic estimator Week 2: CUSUM gate (simulated)", "", "Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` (Week 2), config `configs/kinematic_week2_plan.json`. One global gate.", "",
          f"Gate: k = {k:.2f} m, h = {h:.1f} m s (calibration: {res['cal_fa_per_h']:.2f} FA/h over {hours:.1f} h); e99 = {e99:.1f} m.", "",
          f"- Check 1 (corridor): {c1['violations']} of {c1['ramp_sessions']} ramp sessions exceed B(rho); largest excess {c1['max_excess_m']:.1f} m. **{'PASS' if c1['pass'] else 'FAIL'}**",
          f"- Check 2 (clean FA): {c2['events']} events in {c2['hours']:.1f} h = {c2['fa_per_h']:.2f}/h (upper 95% {c2['upper95']:.2f}); by platform {c2['per_platform']}. **{'PASS' if c2['pass'] else 'FAIL'}**",
          f"- Check 4 (gate load, clean rows in 10 s hold): {c4['hold_fraction']:.4f}. **{'PASS' if c4['pass'] else 'FAIL'}**", "",
          f"Gate-only detection (not a rule): consistent takeover {g['consistent_takeover']['detected']:.2f} (median delay {g['consistent_takeover']['median_delay_s']}), by platform {g['consistent_takeover']['by_platform']}; accel < 0.15: {g['ct_by_accel']['below_0.15']:.2f}, >= 0.15: {g['ct_by_accel']['at_least_0.15']:.2f}; ramp {g['ramp']['detected']:.2f} (median delay {g['ramp']['median_delay_s']}), by platform {g['ramp']['by_platform']}."]
    Path("reports_v7/kinematic_week2.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
