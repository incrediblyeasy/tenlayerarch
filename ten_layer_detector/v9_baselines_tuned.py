"""Same Optuna search for our model and the re-implemented comparison detectors (configs/baselines_tuned_plan.json).

    python -m ten_layer_detector.v9_baselines_tuned tune   # writes configs/locked_baselines_tuned.json
    python -m ten_layer_detector.v9_baselines_tuned test   # sealed sim_t3_test4, once
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from .baselines.gormus_full import FEATURES as GF, gormus_split
from .v4_study import Rule, Scorer, Split, calibrate_rule
from .v9_phase12 import XIE, with_xie
from .v9_stack import B, _fold, best_k, gather
from .v9_kinematic_week3 import CFG, extra_metrics, load, splits_from, whole

PLAN = json.loads(Path("configs/baselines_tuned_plan.json").read_text())
LOCKB = Path("configs/locked_baselines_tuned.json")
N_ROWS = 30000


class Model:
    """cols, fit(split), score(X) interface shared with v4_study (rules, calibration, metrics)."""

    def __init__(self, kind, cols, params=None, seed=0):
        self.kind, self.cols, self.p, self.seed = kind, list(cols), params or {}, seed

    def fit(self, split: Split):
        X, y = split.train_xy(self.cols)
        rng = np.random.default_rng(self.seed)
        if len(X) > N_ROWS:
            j = rng.choice(len(X), N_ROWS, replace=False)
            X, y = X[j], y[j]
        p = self.p
        if self.kind == "lgbm":
            self.model = LGBMClassifier(learning_rate=p.get("learning_rate", .1), num_leaves=p.get("num_leaves", 31), max_depth=p.get("max_depth", -1), n_estimators=200,
                                        min_child_samples=p.get("min_child_samples", 20), subsample=p.get("subsample", 1.0), subsample_freq=1 if p.get("subsample", 1.0) < 1 else 0,
                                        colsample_bytree=p.get("colsample_bytree", 1.0), reg_lambda=p.get("reg_lambda", 0.0), reg_alpha=p.get("reg_alpha", 0.0), class_weight="balanced",
                                        random_state=self.seed, n_jobs=20, verbose=-1).fit(X, y)
        else:  # xgb with scaler, margin score
            self.model = make_pipeline(StandardScaler(), XGBClassifier(n_estimators=p.get("n_estimators", 100), max_depth=p.get("max_depth", 6), learning_rate=p.get("learning_rate", .3),
                                                                      subsample=p.get("subsample", 1.0), colsample_bytree=p.get("colsample_bytree", 1.0), min_child_weight=p.get("min_child_weight", 1),
                                                                      reg_lambda=p.get("reg_lambda", 1.0), tree_method="hist", random_state=self.seed, n_jobs=20, verbosity=0)).fit(X, y)
        return self

    def score(self, X):
        X = np.nan_to_num(np.asarray(X, float))
        if self.kind == "lgbm":
            return self.model.predict_proba(X)[:, 1]
        return self.model[-1].predict(self.model[0].transform(X), output_margin=True)


class Ident:
    """KF14: the innovation statistic itself is the score."""
    cols = ["x2_nis_window"]

    def fit(self, split):
        return self

    def score(self, X):
        return np.nan_to_num(np.asarray(X, float)[:, 0])


LGBM_SPACE = lambda t: dict(num_leaves=t.suggest_int("num_leaves", 15, 127), max_depth=t.suggest_int("max_depth", 3, 10), learning_rate=t.suggest_float("learning_rate", .01, .2, log=True),
                            min_child_samples=t.suggest_int("min_child_samples", 10, 100), subsample=t.suggest_float("subsample", .6, 1.0), colsample_bytree=t.suggest_float("colsample_bytree", .6, 1.0),
                            reg_lambda=t.suggest_float("reg_lambda", 1e-3, 10, log=True), reg_alpha=t.suggest_float("reg_alpha", 1e-3, 10, log=True))
XGB_SPACE = lambda t: dict(n_estimators=t.suggest_int("n_estimators", 50, 400), max_depth=t.suggest_int("max_depth", 3, 10), learning_rate=t.suggest_float("learning_rate", .01, .3, log=True),
                           subsample=t.suggest_float("subsample", .6, 1.0), colsample_bytree=t.suggest_float("colsample_bytree", .6, 1.0), min_child_weight=t.suggest_int("min_child_weight", 1, 20),
                           reg_lambda=t.suggest_float("reg_lambda", 1e-3, 10, log=True))
METHODS = {"B_tuned": ("lgbm", B, LGBM_SPACE, "base"), "Xie12": ("lgbm", list(XIE), LGBM_SPACE, "xie"), "Gormus13": ("xgb", list(GF), XGB_SPACE, "gormus")}


def space_split(kind: str, split: Split) -> Split:
    return gormus_split(split) if kind == "gormus" else split


def cv_ap(mk, tr: Split) -> float:
    idx = np.arange(len(tr.items))
    fold = _fold(idx)
    aps = []
    for f in range(3):
        a = Split([tr.items[i] for i in idx if fold[i] != f], CFG)
        b = Split([tr.items[i] for i in idx if fold[i] == f], CFG)
        m = mk().fit(a)
        X, y, _, _ = gather_cols(b, m.cols)
        j = np.random.default_rng(f).choice(len(X), min(40000, len(X)), replace=False)
        aps.append(average_precision_score(y[j], m.score(X[j])))
    return float(np.mean(aps))


def gather_cols(split: Split, cols):
    X, y, sid = [], [], []
    for i, ((s, f), a) in enumerate(zip(split.items, split.active)):
        X.append(f[list(cols)].to_numpy(float)[a]); y.append(s["label"].to_numpy()[a]); sid.append(np.full(int(a.sum()), i))
    return np.vstack(X), np.concatenate(y), np.concatenate(sid), None


def tune():
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    d = with_xie(load("sim_t3_val"))
    tr, ca, _ = splits_from(d)
    out = {"locked": "after tuning on sim_t3_val training split, before sim_t3_test4 is opened", "methods": {}}
    for name, (kind, cols, space, sp) in METHODS.items():
        trs, cas = space_split(sp, tr), space_split(sp, ca)

        def obj(t):
            p = space(t)
            v = cv_ap(lambda: Model(kind, cols, p), trs)
            print(name, "trial", t.number, round(v, 4), flush=True)
            return v

        st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0))
        st.optimize(obj, n_trials=30)
        m = Model(kind, cols, st.best_params).fit(trs)
        k, cd = best_k(m, cas)
        out["methods"][name] = {"params": st.best_params, "k": k, "cal_detection": cd, "best_cv_ap": st.best_value, "trials": [{"n": t.number, "value": t.value} for t in st.trials]}
        LOCKB.write_text(json.dumps(out, indent=1, default=float))
        print(name, "best", st.best_params, "k", k, flush=True)
    # untuned references: Gormus defaults and KF14, k by the same calibration rule
    trs, cas = space_split("gormus", tr), space_split("gormus", ca)
    m = Model("xgb", GF, {}).fit(trs)
    out["methods"]["Gormus13_default"] = {"params": {}, "k": best_k(m, cas)[0]}
    out["methods"]["KF14"] = {"params": {}, "k": best_k(Ident(), ca)[0]}
    out["methods"]["B_default"] = {"params": {}, "k": 5}
    LOCKB.write_text(json.dumps(out, indent=1, default=float))


def test():
    lock = json.loads(LOCKB.read_text())["methods"]
    dv, dt = with_xie(load("sim_t3_val")), with_xie(load("sim_t3_test4"))
    tr, ca, _ = splits_from(dv)
    te = whole(dt)
    acc = {str(m["session_id"]): m.get("accel_mps2", np.nan) for m in dt.meta}
    res = {}
    for name in ("B_default", "B_tuned", "Xie12", "Gormus13", "Gormus13_default", "KF14"):
        L = lock[name]
        if name == "KF14":
            m, sp_tr, sp_ca, sp_te = Ident(), tr, ca, te
        else:
            kind, cols, sp = {"B_default": ("lgbm", B, "base"), "B_tuned": METHODS["B_tuned"][:2] + ("base",), "Xie12": ("lgbm", list(XIE), "xie"),
                              "Gormus13": ("xgb", list(GF), "gormus"), "Gormus13_default": ("xgb", list(GF), "gormus")}[name]
            sp_tr, sp_ca, sp_te = space_split(sp, tr), space_split(sp, ca), space_split(sp, te)
            m = Model(kind, cols, L["params"]).fit(sp_tr)
        rule = calibrate_rule(m, Rule(cfg=CFG, kind="persistence", k=L["k"]), sp_ca)
        res[name] = {"k": L["k"], "params": L["params"], "test": extra_metrics(m, rule, sp_te, acc)}
        o = res[name]["test"]
        print(name, "k", L["k"], "det %.3f ct %.2f fa %.2f" % (o["overall"]["recall"], o["by_type"]["consistent_takeover"]["recall"], o["fa_per_hour"]), flush=True)
    Path("results/baselines_tuned.json").write_text(json.dumps(res, indent=1, default=float))
    write_report(res)


def write_report(res):
    L = ["# Same-search comparison on the sealed sim_t3_test4 (simulation)", "", "Plan `configs/baselines_tuned_plan.json`. Optuna (30 trials, session-grouped 3-fold average precision) for B_tuned, Xie12 and Gormus13; defaults for the others; persistence k and thresholds from the clean-flight rule on the calibration split.", "",
         "| method | k | detection | CT (95%) | slow CT | precision | F1 | row PR-AUC | FA/h (95% upper) | delay med/p90 (s) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in res.items():
        t = r["test"]; o = t["overall"]; ct = t["by_type"]["consistent_takeover"]; sl = t["ct_slow_below_0.15"]
        L.append(f"| {n} | {r['k']} | {o['recall']:.3f} | {ct['recall']:.2f} ({ct['recall_ci95'][0]:.2f}-{ct['recall_ci95'][1]:.2f}) | {sl['recall']:.2f} | {o['precision']:.3f} | {o['f1']:.3f} | {t['pr_auc_rows']:.3f} | {t['fa_per_hour']:.2f} ({t['fa_upper95']:.2f}) | {o['delay_median_s']:.1f} / {o['delay_p90_s']:.1f} |")
    Path("reports_v7/baselines_tuned.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"tune": tune, "test": test}[sys.argv[1]]()
