#!/usr/bin/env python3
"""Score a recorded flight CSV with the locked detector.

Run from the project root:
    python3 score_csv.py logs/clean_outdoor_01.csv [--plot]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def score_file(path: str, plot: bool = False, quiet: bool = False) -> dict:
    from demo.engine import analyse_csv

    text = Path(path).read_text()
    t0 = time.perf_counter()
    r = analyse_csv(text)
    dt = time.perf_counter() - t0

    scores = [v for v in r["score"] if v is not None]
    n = len(r["t"])
    alarms = sum(r["alarm"])
    summary = dict(
        file=str(path), rows=n, threshold=r["threshold"], k=r["k"],
        max_score=max(scores) if scores else float("nan"),
        alarm_epochs=alarms, first_alarm=r["first_alarm"],
        verdict="SPOOFING SUSPECTED" if alarms else "CLEAN",
        per_epoch_ms=1000.0 * dt / max(n, 1), missing_features=r["missing_features"],
    )
    if not quiet:
        print(f"File          : {summary['file']}")
        print(f"Rows          : {n}")
        print(f"Threshold     : {summary['threshold']:.3f}   (persistence k={summary['k']})")
        print(f"Max score     : {summary['max_score']:.3f}")
        print(f"Alarm epochs  : {alarms}")
        if r["first_alarm"] is not None:
            print(f"First alarm   : t = {r['first_alarm']:.1f} s")
        print(f"Per-epoch time: {summary['per_epoch_ms']:.3f} ms")
        if r["missing_features"]:
            print(f"Missing feats : {r['missing_features']}")
        print(f"VERDICT       : {summary['verdict']}")

    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        t = r["t"]
        sc = [float("nan") if v is None else v for v in r["score"]]
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(t, sc, lw=0.8, label="detector score")
        ax.axhline(r["threshold"], color="r", ls="--", label=f"threshold {r['threshold']:.2f}")
        al = [x for x, a in zip(t, r["alarm"]) if a]
        if al:
            ax.scatter(al, [r["threshold"]] * len(al), color="r", s=8, label="alarm")
        ax.set_xlabel("time (s)")
        ax.set_ylabel("score")
        ax.set_title(Path(path).name)
        ax.legend()
        fig.tight_layout()
        out = Path(path).with_suffix(".png")
        fig.savefig(out, dpi=150)
        if not quiet:
            print(f"Plot saved    : {out}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    score_file(a.csv, plot=a.plot)


if __name__ == "__main__":
    main()
