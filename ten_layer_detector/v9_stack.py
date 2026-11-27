"""Journal revision Step 1 (configs/stack_plan.json): two-subspace one-class SVM stacking, Optuna tuning, checks.

    python -m ten_layer_detector.v9_stack tune    # Optuna on the training split of sim_t3_val (writes configs/locked_stack.json)
    python -m ten_layer_detector.v9_stack val     # M0/M1/M2 on the validation sets
    python -m ten_layer_detector.v9_stack test    # sealed sim_t3_test3, once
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
from sklearn.svm import SVC, OneClassSVM

from .layers.base import is_clean_session
from .splits import session_type
from .v4_study import Rule, Scorer, Split, calibrate_rule, evaluate, measure, session_scores
from .v9_kinematic_week3 import CFG, LOCK, extra_metrics, load, splits_from, whole

PLAN = json.loads(Path("configs/stack_plan.json").read_text())
B = json.loads(LOCK.read_text())["sets"]["B"]
KIN = PLAN["stage1"]["kin_subspace"]
SIG = [c for c in B if c not in KIN]
KI, SI = [B.index(c) for c in KIN], [B.index(c) for c in SIG]
LOCKF = Path("configs/locked_stack.json")
DEFAULT = dict(nu=0.05, gamma="scale", num_leaves=31, max_depth=-1, learning_rate=0.1, n_estimators=200, min_child_samples=20, subsample=1.0, colsample_bytree=1.0, reg_lambda=0.0, reg_alpha=0.0, ct_weight=1.0)
N_SVM, N_ROWS = 8000, 30000


def _fold(sid):
    return ((sid.astype(np.int64) * 2654435761) % (2**32)) % 3


def gather(split: Split, keep=None):
    X, y, sid, ct = [], [], [], []
    for i, ((s, f), a) in enumerate(zip(split.items, split.active)):
        if keep is not None and not keep(s):
            continue
        n = int(a.sum())
        X.append(f[B].to_numpy(float)[a]); y.append(s["label"].to_numpy()[a]); sid.append(np.full(n, i))
        ct.append(np.full(n, session_type(s) == "consistent_takeover" and not is_clean_session(s)))
    return np.vstack(X), np.concatenate(y), np.concatenate(sid), np.concatenate(ct)


class Stack:
    """Stage 1 (two SVMs) + stage 3 (LightGBM). oc=True: one-class SVMs on clean rows; False: binary SVMs on labelled rows."""

    def __init__(self, params=None, oc=True, seed=0, n_svm=N_SVM):
        self.p, self.oc, self.seed, self.n_svm = {**DEFAULT, **(params or {})}, oc, seed, n_svm
        self.cols = list(B)

    def _svm(self, X, y, clean_row, idx):
        rng = np.random.default_rng(self.seed)
        p = self.p
        if self.oc:
            pool = np.flatnonzero(clean_row & idx)
            sel = rng.choice(pool, min(self.n_svm, len(pool)), replace=False)
            mk = lambda: make_pipeline(StandardScaler(), OneClassSVM(nu=p["nu"], gamma=p["gamma"]))
            return [mk().fit(X[sel][:, J]) for J in (KI, SI)]
        pos, neg = np.flatnonzero((y == 1) & idx), np.flatnonzero((y == 0) & idx)
        sel = np.r_[rng.choice(pos, min(self.n_svm // 2, len(pos)), replace=False), rng.choice(neg, min(self.n_svm // 2, len(neg)), replace=False)]
        mk = lambda: make_pipeline(StandardScaler(), SVC(C=1.0, gamma=p["gamma"], class_weight="balanced"))
        return [mk().fit(X[sel][:, J], y[sel]) for J in (KI, SI)]

    def _dist(self, svms, X):
        d = [(-m.decision_function(X[:, J]) if self.oc else m.decision_function(X[:, J])) for m, J in zip(svms, (KI, SI))]
        return np.c_[d[0], d[1]]

    def fit(self, split: Split, keep=None):
        X, y, sid, ct = gather(split, keep)
        clean_row = np.array([is_clean_session(split.items[i][0]) for i in range(len(split.items))])[sid]
        rng = np.random.default_rng(self.seed)
        idx = np.sort(rng.choice(len(X), min(N_ROWS, len(X)), replace=False))
        fold = _fold(sid)
        D = np.zeros((len(idx), 2))
        for f in range(3):
            svms = self._svm(X, y, clean_row, fold != f)
            m = fold[idx] == f
            D[m] = self._dist(svms, X[idx][m])
        self.svms = self._svm(X, y, clean_row, np.ones(len(X), bool))
        p = self.p
        self.model = LGBMClassifier(learning_rate=p["learning_rate"], num_leaves=p["num_leaves"], max_depth=p["max_depth"], n_estimators=p["n_estimators"],
                                    min_child_samples=p["min_child_samples"], subsample=p["subsample"], subsample_freq=1 if p["subsample"] < 1 else 0, colsample_bytree=p["colsample_bytree"],
                                    reg_lambda=p["reg_lambda"], reg_alpha=p["reg_alpha"], class_weight="balanced", random_state=self.seed, n_jobs=20, verbose=-1)
        w = np.where(ct[idx] & (y[idx] == 1), p["ct_weight"], 1.0)
        self.model.fit(np.c_[X[idx], D], y[idx], sample_weight=w)
        return self

    def score(self, X):
        X = np.nan_to_num(np.asarray(X, float))
        return self.model.predict_proba(np.c_[X, self._dist(self.svms, X)])[:, 1]


def best_k(model, ca: Split):
    sc = session_scores(model, ca)
    best = None
    for k in range(1, 11):
        rule = Rule(cfg=CFG, kind="persistence", k=k)
        clean = [v for v, (s, _) in zip(sc, ca.items) if is_clean_session(s)]
        from .v4_study import _hours
        rule.fit(clean, _hours(ca))
        m, per = measure(sc, ca, rule)
        key = (m["all_attacks"]["rate"], -(m["delay_median_s"] if m["delay_median_s"] == m["delay_median_s"] else 1e9))
        if best is None or key > best[0]:
            best = (key, k, m["all_attacks"]["rate"])
    return best[1], best[2]


def cv_objective(params, tr: Split, oc=True):
    items = list(range(len(tr.items)))
    fold = _fold(np.array(items))
    aps = []
    for f in range(3):
        sub = lambda sel: Split([tr.items[i] for i in items if sel(fold[i])], CFG)
        a, b = sub(lambda x: x != f), sub(lambda x: x == f)
        st = Stack(params, oc=oc).fit(a)
        X, y, _, _ = gather(b)
        rng = np.random.default_rng(f)
        j = rng.choice(len(X), min(40000, len(X)), replace=False)
        aps.append(average_precision_score(y[j], st.score(X[j])))
    return float(np.mean(aps))


def tune():
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    d = load("sim_t3_val")
    tr, ca, va = splits_from(d)

    def obj(t):
        p = dict(nu=t.suggest_float("nu", 0.005, 0.15, log=True), gamma=t.suggest_float("gamma", 1e-3, 1.0, log=True), num_leaves=t.suggest_int("num_leaves", 15, 127),
                 max_depth=t.suggest_int("max_depth", 3, 10), learning_rate=t.suggest_float("learning_rate", 0.01, 0.2, log=True), min_child_samples=t.suggest_int("min_child_samples", 10, 100),
                 subsample=t.suggest_float("subsample", 0.6, 1.0), colsample_bytree=t.suggest_float("colsample_bytree", 0.6, 1.0), reg_lambda=t.suggest_float("reg_lambda", 1e-3, 10, log=True),
                 reg_alpha=t.suggest_float("reg_alpha", 1e-3, 10, log=True), ct_weight=t.suggest_float("ct_weight", 1.0, 5.0), n_estimators=200)
        v = cv_objective(p, tr)
        print("trial", t.number, round(v, 4), flush=True)
        return v

    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0))
    st.optimize(obj, n_trials=40)
    best = {**DEFAULT, **st.best_params, "n_estimators": 200}
    model = Stack(best).fit(tr)
    k, cal_det = best_k(model, ca)
    LOCKF.write_text(json.dumps({"locked": "after tuning on the training split of sim_t3_val, before sim_t3_test3 is opened", "params": best, "k": k, "cal_detection_at_k": cal_det, "best_cv_ap": st.best_value,
                                 "trials": [{"n": t.number, "value": t.value, "params": t.params} for t in st.trials]}, indent=1, default=float))
    print("best", best, "k", k)


def _acc(*ds):
    out = {}
    for d in ds:
        out.update({str(m["session_id"]): m.get("accel_mps2", np.nan) for m in d.meta})
    return out


def arms():
    lock = json.loads(LOCKF.read_text())
    return {"M1": (Stack(), 5), "M2": (Stack(lock["params"]), lock["k"])}


def val():
    dv, dw, dh = load("sim_t3_val"), load("sim_t3_weakval"), load("sim_t3_fahold")
    tr, ca, va = splits_from(dv)
    weak, fah = whole(dw), whole(dh)
    acc = _acc(dv, dw)
    out = {}
    m0 = Scorer("lightgbm", B, CFG).fit(tr)
    todo = {"M0": (m0, 5), **{k: (v.fit(tr), kk) for k, (v, kk) in arms().items()}}
    for name, (m, k) in todo.items():
        rule = calibrate_rule(m, Rule(cfg=CFG, kind="persistence", k=k), ca)
        mm = evaluate(m, rule, ca, va, weak, fah)
        out[name] = {"k": k, "val": extra_metrics(m, rule, va, acc), "weak": extra_metrics(m, rule, weak, acc), "hold_fa": mm["far_hold"], "hold_fa_upper95": mm["far_hold_upper95"]}
        print(name, k, round(out[name]["val"]["overall"]["recall"], 3), round(out[name]["val"]["by_type"]["consistent_takeover"]["recall"], 2), round(mm["far_hold"], 2), flush=True)
    Path("results/stack_val.json").write_text(json.dumps(out, indent=1, default=float))


def test():
    from .v9_phase12 import with_xie
    from .v4_study import fa_ci
    from .metrics import wilson_interval
    d = load("sim_t3_test3")
    dv = load("sim_t3_val")
    tr, ca, va = splits_from(dv)
    sp = whole(d)
    acc = _acc(d, dv)
    out = {}
    lock = json.loads(LOCKF.read_text())
    m0 = Scorer("lightgbm", B, CFG).fit(tr)
    todo = {"M0": (m0, 5), "M1": (Stack().fit(tr), 5), "M2": (Stack(lock["params"]).fit(tr), lock["k"])}
    for name, (m, k) in todo.items():
        rule = calibrate_rule(m, Rule(cfg=CFG, kind="persistence", k=k), ca)
        out[name] = {"k": k, "test": extra_metrics(m, rule, sp, acc)}
        print(name, round(out[name]["test"]["overall"]["recall"], 3), round(out[name]["test"]["fa_per_hour"], 2), flush=True)
    # Comment 4: clean-only one-class vs binary SVM stage 1, slow takeovers withheld
    keep = lambda s: not (session_type(s) == "consistent_takeover" and not is_clean_session(s) and acc.get(str(s["session_id"].iloc[0]), 1) < 0.15)
    c4 = {}
    for name, oc in (("S_oc", True), ("S_bin", False)):
        st = Stack(oc=oc).fit(tr, keep=keep)
        rule = calibrate_rule(st, Rule(cfg=CFG, kind="persistence", k=5), ca)
        sc = session_scores(st, sp)
        summ, per = measure(sc, sp, rule)
        res = {"fa_per_hour": summ["false_alarms_per_hour"]}
        for lab, lo, hi in (("lt_0.10", 0, .10), ("0.10_0.15", .10, .15), ("ge_0.15", .15, 9)):
            dets = [o["detected"] for k_, o in per.items() if o["type"] == "consistent_takeover" and lo <= acc.get(k_, np.nan) < hi]
            tp, n = int(sum(dets)), len(dets)
            res[lab] = {"n": n, "rate": tp / n if n else None, "ci95": wilson_interval(tp, n) if n else None}
        c4[name] = res
        print(name, res, flush=True)
    out["comment4"] = c4
    # Comment 1c: Table-2-style layer-1 statistics vs set B
    from .v9_phase12 import XIE
    for dd in (d, dv):
        with_xie(dd)
    tr2, ca2, _ = splits_from(dv)
    sp2 = whole(d)
    c1 = {}
    for name, cols in (("X", list(XIE)), ("B", B)):
        sc_ = Scorer("lightgbm", cols, CFG).fit(tr2)
        rule = calibrate_rule(sc_, Rule(cfg=CFG, kind="persistence", k=5), ca2)
        c1[name] = extra_metrics(sc_, rule, sp2, acc)
    out["comment1c"] = c1
    Path("results/stack_test.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    {"tune": tune, "val": val, "test": test}[sys.argv[1]]()
