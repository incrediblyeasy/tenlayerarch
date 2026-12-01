"""Build dashboard/index.html, a standalone page (no network, no server) from the saved result files.
Run: python dashboard/build_dashboard.py   then open dashboard/index.html in a browser."""
import json
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "results"
load = lambda n: json.loads((R / n).read_text())
far, bt, st, px = load("far_event.json"), load("baselines_tuned.json"), load("stack_test.json"), load("px4_hybrid_eval.json")

def row(group, name, m, key):
    o, ct = m["overall"], m["by_type"]["consistent_takeover"]
    return dict(group=group, method=name, det=o["recall"], det_ci=o["recall_ci95"], ct=ct["recall"], ct_ci=ct["recall_ci95"],
                fa=m["fa_per_hour"], fa_up=m["fa_upper95"], fd=far[key]["far_event_pct"],
                delay=o["delay_median_s"], p90=o["delay_p90_s"], pr=m["pr_auc_rows"])

names4 = {"B_default": "Our model (default)", "B_tuned": "Our model (tuned)", "Xie12": "Xie [12] features", "Gormus13": "Gormus [13] features",
          "Gormus13_default": "Gormus [13] (default)", "KF14": "Kalman innovation [14]"}
rows = [row("Test set 4", names4[k], bt[k]["test"], "test4/" + k) for k in names4]
names3 = {"M0": "Our model (locked)", "M1": "Stack (default)", "M2": "Stack (tuned)"}
rows += [row("Test set 3", names3[k], st[k]["test"], "stack_test3/" + k) for k in names3]

pxn = {"real_gps": "Real GPS (77 s flight)", "simulated_gps_convergent": "Simulated GPS, converged logs", "simulated_gps_all": "Simulated GPS, all logs"}
pxr = []
for k, n in pxn.items():
    s = px["slices"][k]
    pxr.append(dict(name=n, n=s["n_sessions"], det=s["overall"]["recall"], ci=s["overall"]["recall_ci95"], fa=s["fa_per_hour"],
                    fa_up=s["fa_upper95"], hours=s["clean_hours"], fd=far["px4/" + k]["far_event_pct"]))
c4 = st["comment4"]
slow = [dict(bin=lab, oc=c4["S_oc"][k]["rate"], oc_ci=c4["S_oc"][k]["ci95"], bn=c4["S_bin"][k]["rate"], bn_ci=c4["S_bin"][k]["ci95"], n=c4["S_oc"][k]["n"])
        for k, lab in (("lt_0.10", "< 0.10 m/s²"), ("0.10_0.15", "0.10 – 0.15 m/s²"), ("ge_0.15", "≥ 0.15 m/s²"))]
data = dict(rows=rows, px4=pxr, slow=slow)
html = (Path(__file__).parent / "template.html").read_text().replace("/*DATA*/null", json.dumps(data))
(Path(__file__).parent / "index.html").write_text(html)
print("wrote dashboard/index.html with", len(rows), "method rows")
