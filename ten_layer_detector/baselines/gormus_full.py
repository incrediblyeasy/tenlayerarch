"""GF: the Gormus et al. (2026) method as the paper describes it (configs/gormus_v7_plan.json).

Receiver-only features (position, satellite count, DOPs, speeds, heading, C/N0) plus position-change
rate and rolling-std signal-consistency features, StandardScaler, XGBoost(100 trees, depth 6, rate 0.3).
Two classes (clean / spoofed). Rows, split, calibration and alarm rule are the ones of our own models;
only the features and the classifier differ. Unlike G1 (gormus_xgb.py) it does not use our 20 features
and trains on every active train row.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from ..features import _dt
from ..v4_study import Split

FEATURES = [
    "lat", "lon", "alt", "satellite_count", "hdop", "vdop", "ground_speed", "vertical_speed", "heading",
    "cn0", "cn0_std", "pos_change_rate", "hdop_rollstd", "vdop_rollstd", "cn0_rollstd", "cn0_delta",
]
POSITION = ("lat", "lon", "alt")
FEATURES_NOPOS = [c for c in FEATURES if c not in POSITION]
ROLL_S = 1.0
EARTH_R_M = 6371000.0


def _haversine_m(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_R_M * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def _rolling_std(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n, min_periods=1).std(ddof=0).to_numpy()


def gormus_features(session: pd.DataFrame) -> pd.DataFrame:
    """The 16 Gormus features of one session, causal, one row per input row."""
    col = lambda name: session[name].to_numpy(dtype=float)
    t, lat, lon = col("t_gnss_s"), col("lat_deg"), col("lon_deg")
    vn, ve = col("vel_n_mps"), col("vel_e_mps")
    cn0, hdop, vdop = col("cn0_dbhz"), col("hdop"), col("vdop")
    n = max(1, int(round(ROLL_S / _dt(session))))
    rate = np.zeros(len(session))
    rate[1:] = _haversine_m(lat[:-1], lon[:-1], lat[1:], lon[1:]) / np.maximum(np.diff(t), 1e-6)
    cn0_delta = np.zeros(len(session))
    cn0_delta[1:] = np.abs(np.diff(cn0))
    out = pd.DataFrame({
        "lat": lat, "lon": lon, "alt": col("alt_m"), "satellite_count": col("num_sv"), "hdop": hdop, "vdop": vdop,
        "ground_speed": np.hypot(vn, ve), "vertical_speed": col("vel_d_mps"), "heading": np.arctan2(ve, vn),
        "cn0": cn0, "cn0_std": col("cn0_std_dbhz"), "pos_change_rate": rate,
        "hdop_rollstd": _rolling_std(hdop, n), "vdop_rollstd": _rolling_std(vdop, n),
        "cn0_rollstd": _rolling_std(cn0, n), "cn0_delta": cn0_delta,
    })
    if not np.isfinite(out.to_numpy()).all():
        raise ValueError(f"non-finite Gormus feature in session {session['session_id'].iloc[0]}")
    return out[FEATURES]


def gormus_split(split: Split) -> Split:
    """The same sessions and warm-up masks as `split`, with the Gormus feature tables."""
    return Split([(s, gormus_features(s)) for s, _ in split.items], split.cfg)


def make_model(seed: int = 0):
    return Pipeline([
        ("scale", StandardScaler()),
        ("model", XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.3, tree_method="hist",
                                random_state=seed, n_jobs=-1, verbosity=0)),
    ])


class GormusScorer:
    """Scorer interface of v4_study (cols, fit, score) so rules, calibration and metrics are shared."""

    def __init__(self, cols, cfg, model_seed=None):
        self.name = "gormus_xgboost"
        self.cols = list(cols)
        self.cfg = cfg if model_seed is None else replace(cfg, model_seed=model_seed)

    def fit(self, tr: Split):
        X, y = tr.train_xy(self.cols)
        self.model = make_model(self.cfg.model_seed).fit(X, y)
        return self

    def score(self, X):
        """XGBoost margin (log-odds of class 1); higher = more likely spoofed."""
        return self.model.named_steps["model"].predict(self.model.named_steps["scale"].transform(X), output_margin=True)
