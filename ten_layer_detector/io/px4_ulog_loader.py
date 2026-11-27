"""PX4 ULog loader: real flight logs to canonical session frames (configs/px4_hybrid_plan.json).

Streams used: sensor_combined (IMU), vehicle_attitude, vehicle_air_data (barometer), vehicle_gps_position,
vehicle_local_position_setpoint (fallback trajectory_setpoint). All share the ULog boot clock, so alignment is
exact; TimeBase is used on the GPS UTC time to record an offset/jitter check. Everything is resampled to a
uniform 10 Hz grid: GPS, attitude and setpoint are causal zero-order holds, IMU and barometer are cell means.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..schema import CANONICAL_COLUMNS
from ..time_base import DEFAULT_TIME_BASE

GRID_DT = 0.1
EDGE_TOL_S = 1e-6  # ULog time resolution: a sample within 1 us after a cell edge belongs to that cell
GPS_STALE_S = 2.0
SETPOINT_STALE_S = 1.0
MIN_SEGMENT_S = 60.0


def quat_to_euler(q: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Roll, pitch, yaw (rad) from unit quaternions [w, x, y, z] (body FRD to NED, as in PX4)."""
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    roll = np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    pitch = np.arcsin(np.clip(2 * (w * y - z * x), -1.0, 1.0))
    yaw = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return roll, pitch, yaw


def hold_latest(src_t: np.ndarray, src_v: np.ndarray, grid_t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Causal zero-order hold: value of the latest sample at or before each grid time, and its age (s).
    Rows before the first sample get NaN and an infinite age."""
    idx = np.searchsorted(src_t, grid_t + EDGE_TOL_S, side="right") - 1
    ok = idx >= 0
    v = np.full((len(grid_t),) + src_v.shape[1:], np.nan)
    age = np.full(len(grid_t), np.inf)
    v[ok] = src_v[idx[ok]]
    age[ok] = np.maximum(0.0, grid_t[ok] - src_t[idx[ok]])
    return v, age


def cell_mean(src_t: np.ndarray, src_v: np.ndarray, t0: float, n: int, dt: float = GRID_DT) -> np.ndarray:
    """Mean of src_v over the cell ending at each grid time t0 + (k+1)*dt (k = 0..n-1); NaN for empty cells."""
    cell = np.floor((src_t - t0) / dt).astype(int)
    ok = (cell >= 0) & (cell < n)
    v2 = src_v.reshape(len(src_v), -1)
    out = np.full((n, v2.shape[1]), np.nan)
    cnt = np.bincount(cell[ok], minlength=n)
    for j in range(v2.shape[1]):
        s = np.bincount(cell[ok], weights=v2[ok, j], minlength=n)
        out[cnt > 0, j] = s[cnt > 0] / cnt[cnt > 0]
    return out.reshape((n,) + src_v.shape[1:])


def valid_segments(valid: np.ndarray, dt: float = GRID_DT, min_s: float = MIN_SEGMENT_S) -> list[tuple[int, int]]:
    """[start, stop) index ranges of contiguous True runs at least min_s long."""
    v = np.r_[False, np.asarray(valid, bool), False]
    edges = np.flatnonzero(v[1:] != v[:-1])
    runs = list(zip(edges[::2], edges[1::2]))
    return [(a, b) for a, b in runs if (b - a) * dt >= min_s]


def gps_provenance(hw: str | None, hdop: np.ndarray, sats: np.ndarray) -> str:
    """'simulated_gps' for SITL logs and for hdop-0 constant-satellite GPS (HITL/SIH); otherwise 'real_gps'."""
    if hw == "PX4_SITL":
        return "simulated_gps"
    if float(np.nanmax(hdop)) == 0.0 and np.unique(sats).size == 1:
        return "simulated_gps"
    return "real_gps"


def _topic(u, name, multi=0):
    for d in u.data_list:
        if d.name == name and d.multi_id == multi:
            return d.data
    for d in u.data_list:
        if d.name == name:
            return d.data
    return None


def _col(d: dict, *names):
    for n in names:
        if n in d:
            return np.asarray(d[n], dtype=float)
    raise KeyError(names)


def _stack(d: dict, pattern: str, n: int) -> np.ndarray:
    return np.column_stack([np.asarray(d[pattern % i], dtype=float) for i in range(n)])


def load_ulog(path: str | Path, min_segment_s: float = MIN_SEGMENT_S):
    """Load one log. Returns (segments, meta): a list of canonical session frames (one per usable contiguous
    segment, possibly empty) and a metadata dict. Frames carry the schema columns plus cmd_vn_mps, cmd_ve_mps,
    gps_new and gps_provenance."""
    from pyulog import ULog

    u = ULog(str(path))
    hw = u.msg_info_dict.get("ver_hw")
    gps, att, imu, air = _topic(u, "vehicle_gps_position"), _topic(u, "vehicle_attitude"), _topic(u, "sensor_combined"), _topic(u, "vehicle_air_data")
    sp = _topic(u, "vehicle_local_position_setpoint")
    sp_src = "vehicle_local_position_setpoint"
    if sp is None or np.isnan(np.asarray(sp.get("vx", [np.nan]))).all():
        sp, sp_src = _topic(u, "trajectory_setpoint"), "trajectory_setpoint"
    meta = {"log": Path(path).stem, "ver_hw": hw, "duration_s": (u.last_timestamp - u.start_timestamp) / 1e6, "setpoint_source": sp_src, "segments": []}
    if any(x is None for x in (gps, att, imu, air, sp)):
        meta["skipped"] = "missing topic"
        return [], meta
    us = 1e-6
    gt = _col(gps, "timestamp") * us
    lat = _col(gps, "latitude_deg") if "latitude_deg" in gps else _col(gps, "lat") * 1e-7
    lon = _col(gps, "longitude_deg") if "longitude_deg" in gps else _col(gps, "lon") * 1e-7
    alt = _col(gps, "altitude_msl_m") if "altitude_msl_m" in gps else _col(gps, "alt") * 1e-3
    hdop, sats = _col(gps, "hdop"), _col(gps, "satellites_used")
    meta["gps_provenance"] = gps_provenance(hw, hdop, sats)
    t0 = gt[0]
    n = int((gt[-1] - t0) / GRID_DT)
    if n < int(min_segment_s / GRID_DT):
        meta["skipped"] = "shorter than the minimum segment"
        return [], meta
    gk = t0 + (np.arange(n) + 1) * GRID_DT  # cell end times (boot clock, s)
    # GPS, causal hold
    gcols = np.column_stack([lat, lon, alt, _col(gps, "vel_n_m_s"), _col(gps, "vel_e_m_s"), _col(gps, "vel_d_m_s"), hdop, _col(gps, "vdop"), sats, _col(gps, "fix_type"), _col(gps, "eph"), _col(gps, "epv")])
    G, gage = hold_latest(gt, gcols, gk)
    gps_new = np.r_[True, np.diff(np.searchsorted(gt, gk + EDGE_TOL_S, side="right")) > 0]
    # attitude (hold), IMU and barometer (cell means), setpoint (hold)
    at = _col(att, "timestamp") * us
    q = _stack(att, "q[%d]", 4)
    Q, _ = hold_latest(at, q, gk)
    ok_q = ~np.isnan(Q).any(axis=1)
    roll = np.full(n, np.nan); pitch = roll.copy(); yaw = roll.copy()
    roll[ok_q], pitch[ok_q], yaw[ok_q] = quat_to_euler(Q[ok_q])
    it = _col(imu, "timestamp") * us
    acc = cell_mean(it, _stack(imu, "accelerometer_m_s2[%d]", 3), t0, n)
    gyr = cell_mean(it, _stack(imu, "gyro_rad[%d]", 3), t0, n)
    bt = _col(air, "timestamp") * us
    baro = pd.Series(cell_mean(bt, _col(air, "baro_alt_meter"), t0, n)).ffill().to_numpy()
    st = _col(sp, "timestamp") * us
    S, sage = hold_latest(st, np.column_stack([_col(sp, "vx"), _col(sp, "vy")]), gk)
    valid = (G[:, 9] >= 3) & (gage <= GPS_STALE_S) & (sage <= SETPOINT_STALE_S) & ~np.isnan(S).any(axis=1) & ~np.isnan(acc).any(axis=1) & ok_q & ~np.isnan(baro)
    # clock check: GPS UTC time against the boot clock
    utc = _col(gps, "time_utc_usec") * us
    good = utc > 0
    if good.sum() > 2:
        meta["time_check"] = {k: float(v) for k, v in DEFAULT_TIME_BASE.estimate_offset(gt[good] - t0, utc[good]).items()}
    frames = []
    for si, (a, b) in enumerate(valid_segments(valid, GRID_DT, min_segment_s)):
        sl = slice(a, b)
        tt = gk[sl] - gk[a]
        f = pd.DataFrame({c: np.nan for c in CANONICAL_COLUMNS}, index=range(b - a))
        sid = f"{meta['log']}_s{si}"
        f["session_id"] = sid
        f["source"] = "px4_ulog"
        f["t_gnss_s"] = tt
        f["t_host_ns"] = ((gk[sl] * 1e9).astype("int64"))
        f["label"] = 0
        f["attack_type"] = "clean"
        f["attack_onset_s"] = np.nan
        for name, j in (("lat_deg", 0), ("lon_deg", 1), ("alt_m", 2), ("vel_n_mps", 3), ("vel_e_mps", 4), ("vel_d_mps", 5), ("hdop", 6), ("vdop", 7), ("num_sv", 8), ("fix_type", 9), ("h_acc_m", 10), ("v_acc_m", 11)):
            f[name] = G[sl, j]
        for k, nm in enumerate(("acc_bx_mps2", "acc_by_mps2", "acc_bz_mps2")):
            f[nm] = acc[sl, k]
        for k, nm in enumerate(("gyr_bx_rps", "gyr_by_rps", "gyr_bz_rps")):
            f[nm] = gyr[sl, k]
        f["roll_rad"], f["pitch_rad"], f["yaw_rad"], f["baro_alt_m"] = roll[sl], pitch[sl], yaw[sl], baro[sl]
        f["cmd_vn_mps"], f["cmd_ve_mps"] = S[sl, 0], S[sl, 1]
        f["gps_new"] = gps_new[sl].astype(int)
        f["gps_provenance"] = meta["gps_provenance"]
        frames.append(f)
        meta["segments"].append({"session_id": sid, "start_s": float(gk[a] - t0), "duration_s": float((b - a) * GRID_DT)})
    return frames, meta
