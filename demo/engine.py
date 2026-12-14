"""Detector engine for the interactive demo. Trains the locked recipe once (LightGBM on feature set B,
persistence k=5, threshold calibrated at 0.5 false alarms/h), caches it, then scores any simulated flight.

Run from the project root:  python -m demo.engine --selftest
"""
from __future__ import annotations

import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ten_layer_detector.features import OPT_IN, available_features, compute_features, warmup_mask
from ten_layer_detector.kinematic_features import kinematic_features
from ten_layer_detector.sim import generate_session
from ten_layer_detector.v4_study import Rule, Scorer, calibrate_rule
from ten_layer_detector.v9_kinematic_week3 import CFG, load, splits_from
from ten_layer_detector.world_v4 import REALISM

ROOT = Path(__file__).resolve().parent.parent
MODEL = Path(__file__).parent / "model.pkl"
QUIET = json.loads((ROOT / "configs/sim_v5.json").read_text())["quiet"]
COMMANDS = json.loads((ROOT / "configs/kinematic_week3_plan.json").read_text())["commands"]
BCOLS = json.loads((ROOT / "configs/locked_kinematic_week3.json").read_text())["sets"]["B"]
DURATION_S = 120.0
ATTACKS = ["clean", "step", "ramp", "static", "step_then_ramp", "ramp_then_step", "consistent_takeover", "dynamic_takeover"]


def train(force: bool = False):
    os.chdir(ROOT)  # the pipeline reads configs/ and datasets/ relative to the project root
    if MODEL.exists() and not force:
        return pickle.loads(MODEL.read_bytes())
    name = "sim_t3_val"
    if not (ROOT / "datasets" / name / "sessions.csv.gz").exists():
        # Shared copies do not ship the large datasets, so build a smaller training set from the simulator.
        name = "demo_train"
        if not (ROOT / "datasets" / name / "sessions.csv.gz").exists():
            from ten_layer_detector.world_v4 import build
            print("No datasets/ folder found: simulating a training set (a few minutes, once)...", flush=True)
            build(str(ROOT / "datasets" / name), 52000, 250, 15, False, os.cpu_count() or 4, QUIET, False, None, False, COMMANDS)
    d = load(name)
    tr, ca, _ = splits_from(d)
    scorer = Scorer("lightgbm", BCOLS, CFG).fit(tr)
    rule = Rule("persistence", CFG, k=5)
    calibrate_rule(scorer, rule, ca)
    obj = {"scorer": scorer, "rule": rule}
    MODEL.write_bytes(pickle.dumps(obj))
    return obj


def _ne(df: pd.DataFrame):
    lat0, lon0 = df["lat_deg"].iloc[0], df["lon_deg"].iloc[0]
    n = (df["lat_deg"] - lat0) * 111_320.0
    e = (df["lon_deg"] - lon0) * 111_320.0 * np.cos(np.deg2rad(lat0))
    return n.to_numpy(), e.to_numpy()


def make_session(platform: str, attack: str, onset_s: float, seed: int, strength: float | None = None):
    realism = {**REALISM, "platform": platform, "quiet": QUIET, "commands": COMMANDS}
    attacker = None
    if attack != "clean" and strength is not None:
        if attack == "ramp":
            attacker = {"rate_mps": float(strength)}
        elif attack == "consistent_takeover":
            attacker = {"accel_mps2": float(strength)}
    s, meta = generate_session(DURATION_S, 10.0, attack, onset_s if attack != "clean" else None, f"demo_{attack}", seed,
                               attacker=attacker, realism=realism, return_metadata=True)
    return s, meta


def _features(s: pd.DataFrame) -> pd.DataFrame:
    f = compute_features(s, list(available_features(s)) + list(OPT_IN), CFG)
    s2 = s.copy()
    for _c in ("cmd_vn_mps", "cmd_ve_mps", "cmd_vd_mps"):  # hardware/public data has no ground-station commands
        if _c not in s2.columns:
            s2[_c] = 0.0
    try:
        e = kinematic_features(s2, CFG, f)
        return pd.concat([f, e.drop(columns=[c for c in e.columns if c in f.columns])], axis=1)
    except Exception:
        return f


def _score(s: pd.DataFrame):
    m = train()
    scorer, rule = m["scorer"], m["rule"]
    f = _features(s)
    missing = [c for c in scorer.cols if c not in f.columns]
    for c in missing:
        f[c] = 0.0
    sc = np.asarray(scorer.score(f[scorer.cols].to_numpy(dtype=float)), dtype=float)
    sc[warmup_mask(s, CFG)] = -np.inf
    return scorer, rule, f, sc, np.asarray(rule.alarm(sc), dtype=bool), missing


def _pack(s, clean, meta, attack, platform, seed, uploaded=False):
    scorer, rule, f, sc, alarm, missing = _score(s)
    t = np.arange(len(s)) / 10.0
    on = meta.get("attack_start_t_gnss_s")
    first = float(t[np.argmax(alarm)]) if alarm.any() else None
    n_rep, e_rep = _ne(s)
    fin = lambda a: [None if not np.isfinite(v) else round(float(v), 4) for v in a]
    out = dict(
        t=[round(float(v), 1) for v in t], score=fin(sc), threshold=float(rule.thr), k=int(rule.k), alarm=[bool(a) for a in alarm],
        onset=on, first_alarm=first, delay=(None if (first is None or on is None) else round(first - on, 1)),
        false_alarm=(on is None and first is not None), attack=attack, platform=platform, seed=seed, uploaded=uploaded,
        missing_features=missing, rep_n=[round(float(v), 2) for v in n_rep], rep_e=[round(float(v), 2) for v in e_rep],
        feature_series={c: fin(f[c].to_numpy(dtype=float)) for c in ("posvel_mps", "imu_resid_mps2", "baro_resid_m", "cn0_shift_db", "residual_magnitude") if c in f.columns},
        shape={k: (round(v, 2) if isinstance(v, float) else v) for k, v in meta.items() if k in ("power_db", "clock_coupled", "geometry_changed", "lock_reset", "spoofs_galileo", "step_m", "rate_mps", "accel_mps2", "distance_m")},
    )
    if clean is not None:
        n_tru, e_tru = _ne(clean)
        out.update(true_n=[round(float(v), 2) for v in n_tru], true_e=[round(float(v), 2) for v in e_tru],
                   offset_m=[round(float(v), 1) for v in np.hypot(n_rep - n_tru, e_rep - e_tru)])
    return out


def analyse(platform: str, attack: str, onset_s: float, seed: int, strength: float | None = None) -> dict:
    s, meta = make_session(platform, attack, onset_s, seed, strength)
    clean, _ = make_session(platform, "clean", onset_s, seed)  # same seed: the true, unspoofed flight
    return _pack(s, clean, meta, attack, platform, seed)


def analyse_csv(text: str) -> dict:
    import io
    s = pd.read_csv(io.StringIO(text))
    need = ["t_gnss_s", "lat_deg", "lon_deg", "vel_n_mps", "vel_e_mps"]
    bad = [c for c in need if c not in s.columns]
    if bad:
        raise ValueError("CSV is missing required columns: " + ", ".join(bad) + ". Use the canonical session schema (see the sample file).")
    s = s.copy()
    for _c in ("lock_ms", "pr_m", "cp_cycles", "cn0_dbhz", "cn0_std_dbhz",
               "clk_bias_ns", "clk_drift_nsps",
               "gal_lat_deg", "gal_lon_deg", "gal_alt_m"):
        if _c not in s.columns:
            s[_c] = float("nan")
    for c in ("session_id", "source", "attack_type"):
        if c not in s.columns:
            s[c] = "upload"
    if "label" not in s.columns:
        s["label"] = 0
    onset = None
    if "attack_onset_s" in s.columns and s["attack_onset_s"].notna().any():
        onset = float(s["attack_onset_s"].dropna().iloc[0])
    return _pack(s, None, {"attack_start_t_gnss_s": onset}, "uploaded", "uploaded", 0, uploaded=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        for atk in ("clean", "step", "consistent_takeover"):
            r = analyse("multirotor_hover", atk, 40.0, 7001)
            print(atk, "onset", r["onset"], "first_alarm", r["first_alarm"], "delay", r["delay"], "thr", round(r["threshold"], 3), "max score", max(v for v in r["score"] if v is not None))
