"""Journal revision Phase 1.2 (configs/phase12_plan.json): Xie layer-1 features vs receiver-only vs A vs B, same split.

    python -m ten_layer_detector.v9_phase12
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .baselines.xie_layer1 import f_mad_dd, f_rho_va, f_slope_p, f_slope_v
from .v4_study import run, session_scores
from .v9_kinematic_week3 import CFG, LOCK, RULE, extra_metrics, load, splits_from, whole

PLAN = json.loads(Path("configs/phase12_plan.json").read_text())
XIE = {"xie_mad_dd": f_mad_dd, "xie_rho_va": f_rho_va, "xie_slope_p": f_slope_p, "xie_slope_v": f_slope_v}


def with_xie(d):
    for s, f in zip(d.sessions, d.feats):
        for k, fn in XIE.items():
            f[k] = fn(s, CFG)
    return d


def main():
    lock = json.loads(LOCK.read_text())
    arms = {"X": list(XIE), "RX": PLAN["arms"]["RX"]}
    arms["X+RX"] = arms["X"] + arms["RX"]
    arms["A"], arms["B"] = lock["sets"]["A"], lock["sets"]["B"]
    dv, dw, dh = (with_xie(load(n)) for n in ("sim_t3_val", "sim_t3_weakval", "sim_t3_fahold"))
    tr, ca, va = splits_from(dv)
    weak, fah = whole(dw), whole(dh)
    acc = {str(m["session_id"]): m.get("accel_mps2", np.nan) for m in dv.meta}
    acc.update({str(m["session_id"]): m.get("accel_mps2", np.nan) for m in dw.meta})
    out = {}
    for name, cols in arms.items():
        sc, rule, m = run("lightgbm", cols, CFG, RULE, (tr, ca, va, weak, fah))
        out[name] = {"n_features": len(cols), "val": extra_metrics(sc, rule, va, acc), "weak": extra_metrics(sc, rule, weak, acc), "hold_fa": m["far_hold"], "hold_fa_upper95": m["far_hold_upper95"]}
        o = out[name]["val"]["overall"]
        print(name, len(cols), "det %.3f f1 %.3f ct %.2f fa_hold %.2f" % (o["recall"], o["f1"], out[name]["val"]["by_type"]["consistent_takeover"]["recall"], m["far_hold"]), flush=True)
    Path("results/phase12.json").write_text(json.dumps(out, indent=1, default=float))
    L = ["# Phase 1.2: [12]-style features vs receiver-only vs ours (simulated, validation sets, exploratory)", "", "Plan `configs/phase12_plan.json`. LightGBM, persistence 5.", "",
         "| arm | n | detection (val) | F1 | PR-AUC | CT recall (95%) | CT F1 | weak CT recall | weak detection | hold-out FA/h (upper 95%) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in out.items():
        v, w = r["val"], r["weak"]
        ct, cw = v["by_type"]["consistent_takeover"], w["by_type"]["consistent_takeover"]
        L.append(f"| {n} | {r['n_features']} | {v['overall']['recall']:.3f} | {v['overall']['f1']:.3f} | {v['pr_auc_rows']:.3f} | {ct['recall']:.2f} ({ct['recall_ci95'][0]:.2f}-{ct['recall_ci95'][1]:.2f}) | {ct['f1']:.2f} | {cw['recall']:.2f} | {w['overall']['recall']:.3f} | {r['hold_fa']:.2f} ({r['hold_fa_upper95']:.2f}) |")
    Path("reports_v7/phase12.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
