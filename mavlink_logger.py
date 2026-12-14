#!/usr/bin/env python3
"""Record a Cube Orange MAVLink stream to the detector's CSV schema, then score it.

Receive-only: this script never sends control commands and never transmits RF.
Props stay OFF; the vehicle is never flown.

    python3 mavlink_logger.py --port /dev/ttyACM0 --baud 115200 \
        --out logs/clean_outdoor_01.csv --duration 600 [--live]
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SCALE_LAT_LON = 1e-7      # degE7 -> deg
SCALE_ALT_MM = 1e-3       # mm -> m
SCALE_VEL_CM = 0.01       # cm/s -> m/s
SCALE_ACC_MG = 9.81e-3    # milli-g -> m/s^2
SCALE_GYR_MRPS = 1e-3     # mrad/s -> rad/s
SCALE_HDOP = 0.01         # eph (cm) -> HDOP

RATE_HZ = 10.0
COLUMNS = [
    "t_gnss_s", "lat_deg", "lon_deg", "alt_m", "baro_alt_m",
    "vel_n_mps", "vel_e_mps", "vel_d_mps",
    "roll_rad", "pitch_rad", "yaw_rad",
    "acc_bx_mps2", "acc_by_mps2", "acc_bz_mps2",
    "gyr_bx_rps", "gyr_by_rps", "gyr_bz_rps",
    "num_sv", "hdop", "cn0_dbhz", "cn0_std_dbhz", "clk_bias_ns", "clk_drift_nsps",
    "label", "session_id", "source", "attack_type",
]
NAN = float("nan")


def request_streams(master, hz: int = 10) -> None:
    """Ask the autopilot for the messages we need (read-only request)."""
    from pymavlink import mavutil

    ids = [
        mavutil.mavlink.MAVLINK_MSG_ID_GPS_RAW_INT,
        mavutil.mavlink.MAVLINK_MSG_ID_GLOBAL_POSITION_INT,
        mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE,
        mavutil.mavlink.MAVLINK_MSG_ID_RAW_IMU,
        mavutil.mavlink.MAVLINK_MSG_ID_SCALED_PRESSURE,
    ]
    for mid in ids:
        master.mav.command_long_send(
            master.target_system, master.target_component,
            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, mid, int(1e6 / hz), 0, 0, 0, 0, 0)
    # older ArduPilot builds: legacy stream request as a fallback
    master.mav.request_data_stream_send(
        master.target_system, master.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, hz, 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", default="/dev/ttyACM0", help="serial device or pymavlink connection string")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", default="logs/recording.csv")
    ap.add_argument("--duration", type=float, default=300.0, help="seconds to record")
    ap.add_argument("--live", action="store_true", help="score the recent window while recording")
    ap.add_argument("--live-every", type=int, default=20, help="rows between live scores")
    ap.add_argument("--no-score", action="store_true", help="skip the detector run after recording")
    ap.add_argument("--session-id", default=None)
    a = ap.parse_args()

    from pymavlink import mavutil

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sid = a.session_id or out.stem

    print(f"Connecting to {a.port} @ {a.baud} ...", flush=True)
    m = mavutil.mavlink_connection(a.port, baud=a.baud)
    m.wait_heartbeat(timeout=30)
    print(f"Heartbeat from system {m.target_system}, component {m.target_component}", flush=True)
    request_streams(m, int(RATE_HZ))

    st = dict(lat=0.0, lon=0.0, alt=0.0, vn=0.0, ve=0.0, vd=0.0, roll=0.0, pitch=0.0, yaw=0.0,
              ax=0.0, ay=0.0, az=0.0, gx=0.0, gy=0.0, gz=0.0, sv=0, hdop=99.99, press=None)
    p0 = None            # first pressure reading (hPa)
    baro_off = 0.0       # aligns baro altitude to GPS altitude once a fix exists
    alt0 = None
    fix_seen = False

    live_score = None
    if a.live:
        import score_csv
        live_score = score_csv.score_file

    rows = []
    t_start = time.monotonic()
    next_tick = t_start
    last_warn = 0.0
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        while True:
            now = time.monotonic()
            if now - t_start >= a.duration:
                break
            msg = m.recv_match(blocking=True, timeout=0.05)
            if msg is not None:
                t = msg.get_type()
                if t == "GPS_RAW_INT":
                    st["lat"] = msg.lat * SCALE_LAT_LON
                    st["lon"] = msg.lon * SCALE_LAT_LON
                    st["alt"] = msg.alt * SCALE_ALT_MM
                    st["sv"] = msg.satellites_visible if msg.satellites_visible != 255 else 0
                    st["hdop"] = 99.99 if msg.eph == 65535 else msg.eph * SCALE_HDOP
                    st["fix"] = msg.fix_type
                elif t == "GLOBAL_POSITION_INT":
                    st["vn"] = msg.vx * SCALE_VEL_CM
                    st["ve"] = msg.vy * SCALE_VEL_CM
                    st["vd"] = msg.vz * SCALE_VEL_CM
                elif t == "ATTITUDE":
                    st["roll"], st["pitch"], st["yaw"] = msg.roll, msg.pitch, msg.yaw
                elif t == "RAW_IMU":
                    st["ax"] = msg.xacc * SCALE_ACC_MG
                    st["ay"] = msg.yacc * SCALE_ACC_MG
                    st["az"] = msg.zacc * SCALE_ACC_MG
                    st["gx"] = msg.xgyro * SCALE_GYR_MRPS
                    st["gy"] = msg.ygyro * SCALE_GYR_MRPS
                    st["gz"] = msg.zgyro * SCALE_GYR_MRPS
                elif t == "SCALED_PRESSURE":
                    st["press"] = msg.press_abs
                    if p0 is None and msg.press_abs > 0:
                        p0 = msg.press_abs

            if now < next_tick:
                continue
            next_tick += 1.0 / RATE_HZ

            has_fix = st["sv"] >= 4 and abs(st["lat"]) > 1e-6
            baro_rel = NAN
            if st["press"] and p0:
                baro_rel = 44330.0 * (1.0 - (st["press"] / p0) ** 0.1903)
            if has_fix and not fix_seen:
                fix_seen = True
                alt0 = st["alt"]
                if not math.isnan(baro_rel):
                    baro_off = alt0 - baro_rel
            baro_alt = baro_rel + baro_off if not math.isnan(baro_rel) else NAN

            row = [round(now - t_start, 1), st["lat"], st["lon"], st["alt"], baro_alt,
                   st["vn"], st["ve"], st["vd"], st["roll"], st["pitch"], st["yaw"],
                   st["ax"], st["ay"], st["az"], st["gx"], st["gy"], st["gz"],
                   st["sv"], st["hdop"], NAN, NAN, NAN, NAN,
                   0, sid, "cube_orange", "clean"]
            w.writerow(row)
            fh.flush()
            rows.append(row)

            if not has_fix and now - last_warn > 5:
                last_warn = now
                print(f"[warn] no GPS fix yet: sv={st['sv']} hdop={st['hdop']:.1f} "
                      f"lat={st['lat']:.5f} (need sv>=6, hdop<2)", flush=True)

            n = len(rows)
            if n % 100 == 0:
                print(f"t={row[0]:6.1f}s rows={n} sv={st['sv']} hdop={st['hdop']:.2f} "
                      f"lat={st['lat']:.6f} lon={st['lon']:.6f}", flush=True)

            if live_score and n % a.live_every == 0 and n >= 100:
                tmp = out.with_suffix(".live.csv")
                with tmp.open("w", newline="") as lf:
                    lw = csv.writer(lf)
                    lw.writerow(COLUMNS)
                    lw.writerows(rows[-400:])
                s = live_score(str(tmp), quiet=True)
                flag = "ALARM" if s["alarm_epochs"] else "ok"
                print(f"  [live] max score {s['max_score']:.2f} / thr {s['threshold']:.2f}  {flag}", flush=True)

    print(f"\nSaved {len(rows)} rows -> {out}", flush=True)
    if not a.no_score and rows:
        import score_csv
        score_csv.score_file(str(out), plot=True)


if __name__ == "__main__":
    main()
