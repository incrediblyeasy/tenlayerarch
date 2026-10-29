"""CODE_FIX_PLAN step 3: independent checks (configs/b2_checks.json). B0 against B0 + cmc_shift_m at a matched
false-alarm level, in the v8 world.

    python -m ten_layer_detector.v7_b2"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .config import ProjectConfig
from .layers.base import is_clean_session, persistent_alarm
from .metrics import wilson_interval
from .r2_run import fit_arm, load_split, reset_ids_of, three_way
from .splits import session_type
from .v4_study import feature_sets, session_scores
from .v6_match import kmax, thr_for_events
from .v6_run import evaluate_alarms

CMC = ["cmc_shift_m"]


def kind_rates(det: dict):
    """Consistent-takeover and overall detection split by attacker kind (o ordinary, m matched-power)."""
    out = {}
    for kind in ("o", "m"):
        ids = [s for s in det if f"_{kind}_" in s]
        ct = [det[s] for s in ids if "consistent_takeover" in s]
        out[kind] = {"detection": float(np.mean([det[s] for s in ids])), "n": len(ids), "consistent_takeover": float(np.mean(ct)), "n_ct": len(ct),
                     "ct_ci95": list(wilson_interval(int(sum(ct)), len(ct)))}
    return out


def main():
    cfg = ProjectConfig.load("configs/sim_v5.json").detector
    d, tr, ca, _ = three_way("datasets/sim_v8_val", cfg)
    de, ev = load_split("datasets/sim_v8_eval", cfg)
    dm, match = load_split("datasets/sim_v8_match", cfg)
    dv, verify = load_split("datasets/sim_v8_verify", cfg)
    cols = feature_sets(list(tr.items[0][1].columns))["S_v3"]
    h_match = sum(a.sum() * 0.1 / 3600.0 for (s, _), a in zip(match.items, match.active))
    cap = kmax(h_match)
    out = {"cap_events": cap, "match_hours": h_match, "methods": {}}
    for name, extra in (("B0", []), ("B0+cmc", CMC)):
        scorer, rule = fit_arm(cols + extra, tr, ca, cfg)
        sc = {"eval": session_scores(scorer, ev), "match": session_scores(scorer, match), "verify": session_scores(scorer, verify)}
        mclean = [x for x, (s, _) in zip(sc["match"], match.items) if is_clean_session(s)]
        thr = thr_for_events(mclean, h_match, cap, 5)
        res = {"threshold": thr}
        res["eval"] = evaluate_alarms([persistent_alarm(x, thr, 5) for x in sc["eval"]], ev, reset_ids_of(de))
        res["match"] = evaluate_alarms([persistent_alarm(x, thr, 5) for x in sc["match"]], match, set())
        res["verify"] = evaluate_alarms([persistent_alarm(x, thr, 5) for x in sc["verify"]], verify, set())
        res["by_kind"] = kind_rates(res["eval"]["detected"])
        # standard calibration (the usual rule) for reference
        res["standard"] = evaluate_alarms([persistent_alarm(x, rule.thr, 5) for x in sc["eval"]], ev, reset_ids_of(de))
        out["methods"][name] = res
        e = res["eval"]
        print(name, f"matched: det {e['detection']:.3f} ct {e['consistent_takeover']:.3f} | ordinary ct {res['by_kind']['o']['consistent_takeover']:.3f} matched-power ct {res['by_kind']['m']['consistent_takeover']:.3f} | FA verify {res['verify']['fa_per_hour']:.2f} (<= {res['verify']['fa_upper95']:.2f})", flush=True)
        Path("results/b2_checks.json").write_text(json.dumps(out, indent=2, default=float))
    b, c = out["methods"]["B0"], out["methods"]["B0+cmc"]
    gain = c["eval"]["consistent_takeover"] - b["eval"]["consistent_takeover"]
    fa_ok = {}
    for p, x in c["verify"]["fa_per_platform"].items():
        base = b["verify"]["fa_per_platform"][p]["upper95"]
        fa_ok[p] = bool(x["upper95"] <= max(1.0, base))
    out["rule"] = {"ct_gain": gain, "ct_gain_ge_0.05": bool(gain >= 0.05), "fa_ok_by_airframe": fa_ok, "enters_model": bool(gain >= 0.05 and all(fa_ok.values())),
                   "gain_ordinary": c["by_kind"]["o"]["consistent_takeover"] - b["by_kind"]["o"]["consistent_takeover"],
                   "gain_matched_power": c["by_kind"]["m"]["consistent_takeover"] - b["by_kind"]["m"]["consistent_takeover"]}
    Path("results/b2_checks.json").write_text(json.dumps(out, indent=2, default=float))
    print("rule:", out["rule"])


if __name__ == "__main__":
    main()
