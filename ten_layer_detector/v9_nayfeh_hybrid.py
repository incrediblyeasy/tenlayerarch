"""Phase 2 option A (configs/nayfeh_hybrid_plan.json): real Nayfeh clean GNSS streams with injected attacks.

    python -m ten_layer_detector.v9_nayfeh_hybrid CSV_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .features import EARTH_R, compute_features
from .metrics import wilson_interval
from .sim.attacks import attack_offset
from .v4_study import Rule, Split, calibrate_rule, fa_ci, measure, session_scores
from .v9_kinematic_week3 import CFG, RULE, load, splits_from
from .v4_study import Scorer
from .v4_a3a4 import rule_kw

PLAN = json.loads(Path("configs/nayfeh_hybrid_plan.json").read_text())
COLS = ["posvel_mps", "implied_accel_mps2", "hdop_change", "hdop_rise", "sv_change", "sv_drop"]
ONSET, MIN_LEN, SEED = 30.0, 60.0, 131000
ACCELS = (0.05, 0.10, 0.15, 0.20, 0.30)


def frame_from(csv: Path, sid: str) -> pd.DataFrame:
    d = pd.read_csv(csv)
    return pd.DataFrame({"session_id": sid, "t_gnss_s": d["t"].to_numpy(float), "lat_deg": d["lat"].to_numpy(float), "lon_deg": d["lon"].to_numpy(float),
                         "vel_n_mps": d["vn"].to_numpy(float), "vel_e_mps": d["ve"].to_numpy(float), "hdop": d["hdop"].to_numpy(float), "num_sv": d["sats"].to_numpy(float), "label": 0})


def inject(base: pd.DataFrame, kind: str, rng, accel=None, sid="") -> tuple[pd.DataFrame, dict]:
    f = base.copy()
    t = f["t_gnss_s"].to_numpy()
    lat0 = np.deg2rad(f["lat_deg"].iloc[0])
    n = np.deg2rad(f["lat_deg"].to_numpy()) * EARTH_R
    e = np.deg2rad(f["lon_deg"].to_numpy()) * EARTH_R * np.cos(lat0)
    pos = np.c_[n, e, np.zeros(len(f))]
    vel = np.c_[f["vel_n_mps"].to_numpy(), f["vel_e_mps"].to_numpy(), np.zeros(len(f))]
    o, od, par = attack_offset(rng, kind, t, ONSET, pos, vel, {"accel_mps2": accel} if accel else None)
    f["lat_deg"] = np.rad2deg((n + o[:, 0]) / EARTH_R)
    f["lon_deg"] = np.rad2deg((e + o[:, 1]) / (EARTH_R * np.cos(lat0)))
    f["vel_n_mps"] += od[:, 0]
    f["vel_e_mps"] += od[:, 1]
    f["label"] = (t >= ONSET).astype(int)
    f["attack_type"] = kind
    f["attack_onset_s"] = ONSET
    f["session_id"] = sid
    return f, par


def feats(f):
    return compute_features(f, COLS, CFG)


def main():
    csvs = sorted(Path(sys.argv[1]).glob("*.csv"))
    d = load("sim_t3_val")
    tr, ca, va = splits_from(d)
    sc = Scorer("lightgbm", COLS, CFG).fit(tr)
    rule = calibrate_rule(sc, Rule(cfg=CFG, **rule_kw("persistence_k5")), ca)
    out = {"threshold": rule.thr}
    # simulated reference, same six features
    sv = session_scores(sc, va)
    m_sim, p_sim = measure(sv, va, rule)
    out["sim_val_reference"] = {"detection": m_sim["all_attacks"]["rate"], "fa_per_hour_val": m_sim["false_alarms_per_hour"],
                                "per_type": {a: r["rate"] for a, r in m_sim["per_type"].items()}}
    clean, att, meta = [], [], {}
    rng_i = 0
    for c in csvs:
        base = frame_from(c, c.stem)
        if len(base) < 20:
            continue
        clean.append(base)
        if base["t_gnss_s"].iloc[-1] < MIN_LEN:
            continue
        for kind, reps in (("consistent_takeover", len(ACCELS) * 4), ("step", 4), ("ramp", 4)):
            for r in range(reps):
                rng = np.random.default_rng(SEED + rng_i); rng_i += 1
                acc = ACCELS[r % len(ACCELS)] if kind == "consistent_takeover" else None
                sid = f"{c.stem}_{kind}_{r}"
                f, par = inject(base, kind, rng, acc, sid)
                att.append(f); meta[sid] = acc
    mk = lambda frames: Split([(f, feats(f)) for f in frames], CFG)
    sc_clean, sc_att = mk(clean), mk(att)
    mc, _ = measure(session_scores(sc, sc_clean), sc_clean, rule)
    ev, hrs = mc["fa_events"], mc["clean_hours"]
    out["real_clean"] = {"pieces": len(clean), "hours": hrs, "fa_events": ev, "fa_per_hour": mc["false_alarms_per_hour"], "fa_upper95": fa_ci(ev, hrs)}
    # attacked: measure() needs clean sessions too; use the attacked split only for outcomes
    ma, pa = measure(session_scores(sc, sc_att), sc_att, rule)
    det = lambda sel: [o["detected"] for k, o in pa.items() if sel(k, o)]
    def blk(ds):
        tp, n = int(sum(ds)), len(ds)
        return {"n": n, "rate": tp / n if n else None, "ci95": wilson_interval(tp, n) if n else None}
    typ = lambda k, o: True
    out["hybrid"] = {"overall": blk(det(typ)), "by_type": {a: blk(det(lambda k, o, a=a: o["type"] == a)) for a in ("consistent_takeover", "step", "ramp")},
                     "ct_by_accel": {str(a): blk(det(lambda k, o, a=a: o["type"] == "consistent_takeover" and abs(meta.get(k, -1) - a) < 1e-9)) for a in ACCELS}}
    Path("results/nayfeh_hybrid.json").write_text(json.dumps(out, indent=1, default=float))
    h = out["hybrid"]; rc = out["real_clean"]
    L = ["# Phase 2A: real Nayfeh clean streams with injected attacks (receiver-level features only)", "", "Plan `configs/nayfeh_hybrid_plan.json`. Six receiver-available features; LightGBM trained and calibrated on simulated sessions, frozen.", "",
         f"Real clean: {rc['pieces']} pieces, {rc['hours']:.2f} h, {rc['fa_events']} false-alarm events, {rc['fa_per_hour']:.2f}/h (95% upper bound {rc['fa_upper95']:.2f}).", "",
         f"Same model on the simulated validation split: detection {out['sim_val_reference']['detection']:.3f}, false alarms {out['sim_val_reference']['fa_per_hour_val']:.2f}/h.", "",
         "| hybrid sessions | n | detection (95% Wilson) |", "|---|---|---|"]
    for k, v in {"all": h["overall"], **h["by_type"], **{f"consistent takeover {a} m/s^2": v for a, v in h["ct_by_accel"].items()}}.items():
        L.append(f"| {k} | {v['n']} | {v['rate']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f}) |")
    Path("reports_v7/nayfeh_hybrid.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
