"""N1/N2: the Nayfeh et al. (2023) classifiers as the paper describes them (configs/nayfeh_v7_plan.json).

Seven classifiers (RF, KNN, MLP, LR, DT, SVM, NB) with the settings of Table 4 on two feature sets,
location dependent (D1) and location independent (D2), mapped from the paper's receiver fields to our
columns. Two classes (clean / attacked). Fields the simulator cannot supply are listed in MISSING and
are not substituted. Rows, split, calibration and alarm rule are the ones of our own models; only the
features and the classifier differ. Unlike nayfeh_gnss_only.py (N1 of the borrowed-methods plan, our
own receiver features with LightGBM) this uses the paper's features and models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from ..v4_study import Split

D2_FEATURES = ["epv", "hdop", "vdop", "vel_m_s", "vel_n_m_s", "vel_e_m_s", "vel_d_m_s", "cog_rad", "satellites_used"]
D1_FEATURES = ["lat", "lon", "alt"] + D2_FEATURES
MISSING = ["s_variance_m_s", "c_variance_rad", "noise_per_ms", "jamming_indicator", "time_utc_usec"]
CLASSIFIERS = ["RF", "KNN", "MLP", "LR", "DT", "SVM", "NB"]
SCORE_CLIP = 30.0
TRAIN_ROWS = 26_000


def nayfeh_features(session: pd.DataFrame) -> pd.DataFrame:
    """The paper's fields that our columns can supply, one row per input row."""
    col = lambda name: session[name].to_numpy(dtype=float)
    vn, ve = col("vel_n_mps"), col("vel_e_mps")
    out = pd.DataFrame({
        "lat": col("lat_deg"), "lon": col("lon_deg"), "alt": col("alt_m"), "epv": col("v_acc_m"),
        "hdop": col("hdop"), "vdop": col("vdop"), "vel_m_s": np.hypot(vn, ve), "vel_n_m_s": vn, "vel_e_m_s": ve,
        "vel_d_m_s": col("vel_d_mps"), "cog_rad": np.arctan2(ve, vn), "satellites_used": col("num_sv"),
    })
    if not np.isfinite(out.to_numpy()).all():
        raise ValueError(f"non-finite Nayfeh feature in session {session['session_id'].iloc[0]}")
    return out


def nayfeh_split(split: Split) -> Split:
    """The same sessions and warm-up masks as `split`, with the Nayfeh feature tables."""
    return Split([(s, nayfeh_features(s)) for s, _ in split.items], split.cfg)


def make_estimator(name: str, dataset: int, seed: int = 0, dt_code_pruning: bool = False):
    """Table 4 settings. dataset 1 = location dependent, 2 = location independent."""
    d1 = dataset == 1
    if name == "RF":
        return RandomForestClassifier(criterion="entropy", n_estimators=757, max_depth=394, min_samples_split=489, min_samples_leaf=39,
                                      ccp_alpha=0.00114063, random_state=seed, n_jobs=-1)
    if name == "KNN":
        return KNeighborsClassifier(n_neighbors=538 if d1 else 755, leaf_size=728, weights="distance", algorithm="ball_tree" if d1 else "kd_tree",
                                    metric="manhattan", p=6, n_jobs=-1)
    if name == "MLP":
        return MLPClassifier(hidden_layer_sizes=(221, 170) if d1 else (602,), activation="logistic", solver="lbfgs", max_iter=954 if d1 else 596,
                             alpha=0.001761192 if d1 else 0.533722, early_stopping=True, random_state=seed)
    if name == "LR":
        if d1:
            return LogisticRegression(penalty="l2", solver="sag", C=7.210172, max_iter=459, random_state=seed)
        return LogisticRegression(penalty=None, solver="newton-cg", max_iter=904)
    if name == "DT":
        alpha = 0.00140636 if d1 else (0.00114064 if dt_code_pruning else 0.3489472)
        return DecisionTreeClassifier(criterion="entropy", splitter="best", max_depth=394, min_samples_split=489, min_samples_leaf=39,
                                      ccp_alpha=alpha, random_state=seed)
    if name == "SVM":
        return LinearSVC(penalty="l1" if d1 else "l2", loss="squared_hinge", dual=False, C=3.50658 if d1 else 6.29736,
                         max_iter=777 if d1 else 1159, random_state=seed)
    if name == "NB":
        return GaussianNB(var_smoothing=0.433139 if d1 else 1.724043e-6)
    raise ValueError(f"unknown classifier {name!r}")


class NayfehScorer:
    """Scorer interface of v4_study (cols, fit, score) so rules, calibration and metrics are shared."""

    def __init__(self, name, dataset, cfg, model_seed=0, dt_code_pruning=False, train_rows=TRAIN_ROWS):
        self.name = f"nayfeh_{name}_d{dataset}" + ("_code" if dt_code_pruning else "")
        self.clf, self.dataset, self.seed, self.train_rows = name, dataset, model_seed, train_rows
        self.cols = list(D1_FEATURES if dataset == 1 else D2_FEATURES)
        self.cfg, self.dt_code = cfg, dt_code_pruning

    def fit(self, tr: Split, X=None, y=None):
        if X is None:
            X, y = tr.train_xy(self.cols)
            if len(X) > self.train_rows:
                idx = np.random.default_rng(self.seed).choice(len(X), self.train_rows, replace=False)
                X, y = X[idx], y[idx]
        self.model = Pipeline([("scale", StandardScaler()), ("clf", make_estimator(self.clf, self.dataset, self.seed, self.dt_code))]).fit(X, y)
        return self

    def score(self, X):
        """Attack log-odds (log of predict_proba) or the SVM margin; higher = more likely attacked."""
        est = self.model.named_steps["clf"]
        Z = self.model.named_steps["scale"].transform(X)
        if hasattr(est, "predict_proba"):
            lp = np.clip(np.log(np.clip(est.predict_proba(Z), 1e-300, 1.0)), -SCORE_CLIP, 0.0)
            s = lp[:, 1] - lp[:, 0]
        else:
            s = est.decision_function(Z)
        return np.clip(s, -SCORE_CLIP, SCORE_CLIP)

    def predict(self, X):
        return self.model.predict(X)
