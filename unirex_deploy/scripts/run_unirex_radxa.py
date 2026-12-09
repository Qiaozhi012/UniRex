#!/usr/bin/env python3
"""Radxa entry: check by default; motion requires explicit --run/--home."""
import argparse
import glob
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import onnxruntime as ort
from smbus2 import SMBus

from deploy_unirex_s288_real import read_bundle
from unirex_config import validate_calibration
from unirex_imu_mounting import load_mounting, validate_mounting

ROOT = Path(__file__).resolve().parent
VELSTAND_BUNDLE = ROOT/'models/velstand'
HOME_BUNDLE = ROOT/'models/walk'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true', help='Enable VelStand with keyboard velocity control')
    mode.add_argument('--home', action='store_true', help='Enable fixed HOME transition only')
    parser.add_argument('--gamepad', action='store_true',
                        help='Use the paired Bluetooth controller for VelStand')
    parser.add_argument('--recovery-test', action='store_true',
                        help='Disable deployment thresholds for a VelStand recovery test')
    parser.add_argument('--port', default='/dev/ttyACM0')
    parser.add_argument('--i2c-bus', type=int)
    parser.add_argument('--i2c-address', type=lambda x: int(x, 0))
    parser.add_argument('--imu-pitch-offset-deg', type=float)
    parser.add_argument('--imu-roll-offset-deg', type=float)
    parser.add_argument('--imu-yaw-offset-deg', type=float)
    parser.add_argument('--bundle', type=Path,
                        help='Override the default VelStand bundle or fixed HOME bundle')
    args = parser.parse_args()
    if args.recovery_test and not args.run:
        parser.error('--recovery-test requires --run')
    if args.gamepad and (not args.run or args.recovery_test):
        parser.error('--gamepad requires --run with normal runtime checks')
    mounting = load_mounting()
    for name in ('pitch', 'roll', 'yaw'):
        value = getattr(args, f'imu_{name}_offset_deg')
        if value is not None:
            mounting[f'{name}_offset_deg'] = value
    try:
        validate_mounting(mounting)
    except ValueError as exc:
        parser.error(str(exc))
    bundle = (args.bundle or (HOME_BUNDLE if args.home else VELSTAND_BUNDLE)).resolve()
    manifest, config, policy = read_bundle(bundle)
    calibration_file = manifest.get('calibration_file')
    calibration = (bundle/calibration_file if calibration_file
                   else ROOT/'unirex_s288_calibration.json')
    try:
        validate_calibration(calibration, config)
        calibration_status = '14 zeros/directions valid'
    except (ValueError, FileNotFoundError) as exc:
        calibration_status = f'{calibration}: {exc}'
        if args.home or args.run:
            parser.error(f'Complete zero and direction calibration first: {calibration_status}')
    timings = []
    if not args.gamepad:
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        session = ort.InferenceSession(str(policy), options, providers=['CPUExecutionProvider'])
        obs = np.zeros((1, 63), dtype=np.float32)
        obs[0, 5] = -1
        obs[0, -1] = 1
        timings = []
        for i in range(220):
            began = time.perf_counter()
            action = session.run(None, {session.get_inputs()[0].name: obs})[0]
            if action.shape != (1, 14) or not np.isfinite(action).all():
                raise RuntimeError('Invalid policy output')
            if i >= 20:
                timings.append((time.perf_counter()-began)*1000)
    sensors, errors = [], []
    buses = [args.i2c_bus] if args.i2c_bus is not None else [
        int(Path(p).name.split('-')[-1]) for p in glob.glob('/dev/i2c-*')
        if 'HDMI' not in (Path('/sys/class/i2c-dev')/Path(p).name/'name').read_text()]
    for bus in buses:
        for address in ([args.i2c_address] if args.i2c_address is not None else [0x6a, 0x6b]):
            try:
                with SMBus(bus) as device:
                    identity = device.read_byte_data(address, 0x0f)
                if identity == 0x70:
                    sensors.append((bus, address))
            except OSError as exc:
                errors.append(f'i2c-{bus} {address:#x}: {exc}')
    report = dict(policy=str(policy), calibration=calibration_status,
                  inference_p95_ms=float(np.percentile(timings, 95)) if timings else None,
                  inference_max_ms=max(timings, default=None), serial_present=Path(args.port).exists(),
                  imu_candidates=[dict(bus=b,address=hex(a)) for b,a in sensors],
                  imu_mounting=mounting,
                  imu_probe_errors=errors, motor_io=False)
    print(json.dumps(report, indent=2), flush=True)
    if not (args.run or args.home):
        return 0
    if not Path(args.port).exists():
        parser.error(f'Motor USB missing: {args.port}')
    if args.home:
        standing = bundle/'standing_config.json'
        if not standing.is_file():
            standing = bundle/'robot_config.json'
        os.execv(sys.executable, [sys.executable, str(ROOT/'stand_unirex_s288.py'),
                 '--config', str(standing), '--calibration', str(calibration),
                 '--port', args.port, '--arm-home'])
    if len(sensors) != 1:
        parser.error('Require exactly one LSM6DSV16X; check wiring or specify I2C bus/address')
    bus, address = sensors[0]
    mounting_args = []
    for name in ('pitch', 'roll', 'yaw'):
        value = mounting[f'{name}_offset_deg']
        mounting_args.extend([f'--imu-{name}-offset-deg', str(value)])
    os.execv(sys.executable, [sys.executable, str(ROOT/'deploy_unirex_s288_real.py'),
             '--bundle', str(bundle), '--calibration', str(calibration),
             '--port', args.port, '--i2c-bus', str(bus),
             '--i2c-address', hex(address), '--arm-ground-test', '--duration', '0',
             *mounting_args, *(['--recovery-test'] if args.recovery_test else []),
             *(['--gamepad'] if args.gamepad else [])])


if __name__ == '__main__':
    raise SystemExit(main())
