"""Detection metrics: per-session outcomes, rates with Wilson intervals, false alarms per hour, delay."""
from __future__ import annotations

from typing import Dict, Iterable, List

import numpy as np


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return float(max(0.0, centre - half)), float(min(1.0, centre + half))


def rising_edges(alarm: np.ndarray) -> int:
    a = np.asarray(alarm, dtype=bool)
    return int(np.sum(a[1:] & ~a[:-1]) + (1 if a.size and a[0] else 0))


def _events_at(score_sessions: List[np.ndarray], thr: float, k: int) -> int:
    from .layers.base import persistent_alarm

    return sum(rising_edges(persistent_alarm(v, thr, k)) for v in score_sessions)


def fa_target_threshold(score_sessions: List[np.ndarray], clean_hours: float, start: float, target_per_hour: float, k: int) -> float:
    """Lowest threshold, not below `start`, whose persistent-alarm events on the given clean
    calibration sessions are at most target_per_hour * clean_hours.

    Persistence can split one alarm run into two, so event counts are not guaranteed to fall as the
    threshold rises. A binary search gives the first answer; it is then checked against the 25 candidates
    just below it and 200 evenly spaced candidates below it, and the lowest candidate that meets the
    budget is returned. A warning is raised if the binary search did not return the lowest."""
    import warnings

    allowed = target_per_hour * clean_hours
    pooled = np.concatenate([v[np.isfinite(v)] for v in score_sessions])
    candidates = np.unique(np.r_[start, pooled[pooled >= start]])
    lo, hi = 0, len(candidates) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _events_at(score_sessions, candidates[mid], k) <= allowed:
            hi = mid
        else:
            lo = mid + 1
    found = lo
    below = np.unique(np.r_[np.arange(max(0, found - 25), found), np.linspace(0, found, 200).astype(int)])
    below = below[below < found]
    for i in below:  # ascending: the first one that meets the budget is the lowest
        if _events_at(score_sessions, candidates[i], k) <= allowed:
            warnings.warn(f"fa_target_threshold: event counts are not monotone in the threshold; using candidate {i} instead of {found}")
            found = int(i)
            break
    return float(candidates[found])


def session_outcome(alarm: np.ndarray, t: np.ndarray, onset_s: float | None, active: np.ndarray) -> dict:
    """onset_s None means a clean session. Alarms before onset count as false alarms.

    A detection needs an alarm that starts (rising edge) at or after onset: an alarm already on at onset is
    a false alarm that continues, not a detection. `detected_legacy` / `delay_legacy_s` give the old rule
    (any alarm sample at or after onset) for side-by-side reporting."""
    alarm = np.asarray(alarm, dtype=bool)
    dt = float(np.median(np.diff(t))) if t.size > 1 else 0.0
    if onset_s is None:
        return {"fa_events": rising_edges(alarm), "clean_s": float(active.sum() * dt), "alarmed": bool(alarm.any())}
    pre = t < onset_s
    legacy = alarm & ~pre
    first_legacy = t[np.argmax(legacy)] if legacy.any() else None
    rise = np.r_[alarm[:1], alarm[1:] & ~alarm[:-1]] if alarm.size else alarm
    post_rise = rise & ~pre
    first = t[np.argmax(post_rise)] if post_rise.any() else None
    return {
        "fa_events_pre_onset": rising_edges(alarm & pre),
        "detected": first is not None,
        "delay_s": float(first - onset_s) if first is not None else float("nan"),
        "detected_legacy": first_legacy is not None,
        "delay_legacy_s": float(first_legacy - onset_s) if first_legacy is not None else float("nan"),
    }


def rate(k: int, n: int) -> dict:
    lo, hi = wilson_interval(k, n)
    return {"rate": k / n if n else float("nan"), "k": int(k), "n": int(n), "ci95": [lo, hi]}


def far_event_pct(tp: float, fp: float) -> float:
    """Event-based false-alarm ratio in percent: FP / (TP + FP) * 100 = 100 - precision (%).

    FP are clean-flight false-alarm events, TP detected attacked sessions. It depends on the ratio of clean to
    attacked sessions in the evaluation set (a false discovery rate), so it is reported next to false alarms per hour.
    Returns 0.0 when there is no alarm event at all."""
    return 100.0 * fp / (tp + fp) if tp + fp else 0.0


def summarize_outcomes(clean: List[dict], attacked: Dict[str, List[dict]]) -> dict:
    events = sum(o["fa_events"] for o in clean)
    hours = sum(o["clean_s"] for o in clean) / 3600.0
    per_type = {a: rate(sum(o["detected"] for o in outs), len(outs)) for a, outs in sorted(attacked.items())}
    all_outs = [o for outs in attacked.values() for o in outs]
    delays = np.array([o["delay_s"] for o in all_outs if o["detected"]])
    return {
        "per_type": per_type,
        "all_attacks": rate(sum(o["detected"] for o in all_outs), len(all_outs)),
        "fa_events": int(events),
        "clean_hours": hours,
        "false_alarms_per_hour": events / hours if hours else float("nan"),
        "false_alarm_event_rate_pct": far_event_pct(sum(o["detected"] for o in all_outs), events),
        "clean_sessions_alarmed": rate(sum(o["alarmed"] for o in clean), len(clean)),
        "pre_onset_fa_events": int(sum(o["fa_events_pre_onset"] for o in all_outs)),
        "all_attacks_legacy": rate(sum(o["detected_legacy"] for o in all_outs), len(all_outs)),
        "delay_median_s": float(np.median(delays)) if delays.size else float("nan"),
        "delay_p90_s": float(np.percentile(delays, 90)) if delays.size else float("nan"),
    }


def compute_classification_metrics(y_true: Iterable[int], y_pred: Iterable[int]) -> Dict[str, float]:
    y_true = np.asarray(list(y_true), dtype=int)
    y_pred = np.asarray(list(y_pred), dtype=int)
    tp = float(np.sum((y_true == 1) & (y_pred == 1)))
    fp = float(np.sum((y_true == 0) & (y_pred == 1)))
    fn = float(np.sum((y_true == 1) & (y_pred == 0)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"accuracy": float(np.mean(y_true == y_pred)) if len(y_true) else 0.0, "precision": precision, "recall": recall, "f1": f1}
