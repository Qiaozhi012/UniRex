#!/usr/bin/env python3
"""Read, zero or move the UniRex mouth motor (S288 ID 0)."""

import argparse
import fcntl
import json
import math
from pathlib import Path
import signal
import statistics
import subprocess
import time

from s288_calibration_io import (
    CalibrationAbort, UnitreeMotorSDK, circular_mean, require_state, safe_request, write_json,
)

MOTOR_ID = 0
ZERO_FILE = Path.home() / ".config/unirex/mouth_zero.json"
TRAVEL_DEG = 5.0
SERVICE = "unirex-gamepad.service"


def relative_deg(position, zero):
    return math.degrees(math.remainder(position - zero, math.tau))


def position_report(state, zero=None):
    report = {
        "motor_id": MOTOR_ID,
        "rotor_position_rad": state.pos_rad,
        "output_encoder_deg": state.OutPos_deg,
        "temperature_c": max(state.temp_case, state.temp_winding),
    }
    if zero is not None:
        report["relative_deg"] = relative_deg(state.OutPos_rad, zero["output_zero_rad"])
    print(json.dumps(report, indent=2))


def capture_zero(sdk):
    rotor, output = [], []
    for _ in range(25):
        state = require_state(sdk, MOTOR_ID)
        rotor.append(state.pos_rad)
        output.append(state.OutPos_rad)
        time.sleep(0.02)
    output_zero, deviation = circular_mean(output)
    if statistics.pstdev(rotor) > math.radians(0.5) or deviation > math.radians(0.5):
        raise CalibrationAbort("ID 0 moved during zero capture")
    zero = {"motor_id": MOTOR_ID, "rotor_zero_rad": statistics.mean(rotor),
            "output_zero_rad": output_zero, "samples": len(output)}
    write_json(ZERO_FILE, zero)
    return zero


def move(sdk, state, zero, degrees):
    start = state.pos_rad
    rotor_deg = relative_deg(start, zero["rotor_zero_rad"])
    output_deg = relative_deg(state.OutPos_rad, zero["output_zero_rad"])
    if abs(output_deg) > TRAVEL_DEG + 2.0 or abs(rotor_deg - output_deg) > 3.0:
        raise CalibrationAbort("ID 0 is outside the calibrated start range or encoders disagree")
    target = start + math.radians(degrees - rotor_deg)
    started = time.monotonic()
    while True:
        elapsed = time.monotonic() - started
        if elapsed >= 2.0:
            return state
        if (state.MError or state.ExFlag
                or max(state.temp_case, state.temp_winding) >= 70
                or abs(state.speed_rads) > 1.0
                or abs(relative_deg(state.OutPos_rad, zero["output_zero_rad"])) > TRAVEL_DEG + 2.0):
            raise CalibrationAbort("ID 0 feedback exceeded a motion limit")
        position = start + min(1.0, elapsed) * (target - start)
        sdk.write_control_packet(MOTOR_ID, pos=position, kp_raw=15, kd_raw=0,
                                 torque=0.0, speed=0.0, timeout_enable=1)
        state = sdk.read(expected_motor_id=MOTOR_ID)
        if state is None:
            raise CalibrationAbort(f"ID 0 feedback lost ({sdk.last_read_error})")
        time.sleep(max(0.0, started + elapsed + 0.02 - time.monotonic()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture-zero", action="store_true")
    mode.add_argument("--angle-deg", type=float, help="Move to a relative target within ±5°")
    parser.add_argument("--port", default="/dev/ttyACM0")
    args = parser.parse_args()
    if args.angle_deg is not None and not -TRAVEL_DEG <= args.angle_deg <= TRAVEL_DEG:
        parser.error("--angle-deg must be within ±5°")

    def interrupt(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGHUP, interrupt)
    try:
        service_state = subprocess.check_output(
            ["systemctl", "show", "-p", "ActiveState", "--value", SERVICE], text=True,
        ).strip()
        if service_state not in ("inactive", "failed"):
            raise CalibrationAbort(f"Stop {SERVICE} before using the shared serial bus")
        zero = None
        if not args.capture_zero and (args.angle_deg is not None or ZERO_FILE.exists()):
            zero = json.loads(ZERO_FILE.read_text())
            if (zero.get("motor_id") != MOTOR_ID
                    or not all(math.isfinite(zero[key]) for key in ("rotor_zero_rad", "output_zero_rad"))):
                raise CalibrationAbort("Invalid ID 0 zero file")

        sdk = UnitreeMotorSDK([MOTOR_ID], args.port, timeout=0.03, position_target_source="rotor")
        try:
            fcntl.flock(sdk.ser.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            state = require_state(sdk, MOTOR_ID)
            if args.capture_zero:
                zero = capture_zero(sdk)
            if args.angle_deg is not None:
                try:
                    state = move(sdk, state, zero, args.angle_deg)
                finally:
                    for _ in range(3):
                        try:
                            safe_request(sdk, MOTOR_ID)
                        except OSError:
                            break
            position_report(state, zero)
        finally:
            sdk.close()
    except KeyboardInterrupt:
        return 130
    except (CalibrationAbort, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
