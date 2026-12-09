#!/usr/bin/env python3
"""Move from measured current position to selected UniRex standing HOME; no RL/IMU."""
import argparse
from pathlib import Path
import sys
import time

import numpy as np

from unirex_config import ORDER, load_config, validate_calibration

STANDING_CONFIG = Path(__file__).with_name('unirex_standing_config.json')


def transition_target(config, start, phase, max_travel=1.5):
    start = np.asarray(start, dtype=float)
    home = np.array([config['home_rad'][n] for n in ORDER])
    limits = np.array([config['joint_limits_rad'][n] for n in ORDER])
    if start.shape != (14,) or not np.isfinite(start).all():
        raise ValueError('Invalid current joint positions')
    outside = (start < limits[:, 0]-.05) | (start > limits[:, 1]+.05)
    if outside.any():
        details = '; '.join(
            f'{ORDER[i]} (ID {config["joint_to_motor_id"][ORDER[i]]}): '
            f'{np.degrees(start[i]):+.2f} deg, range '
            f'[{np.degrees(limits[i, 0]):+.2f}, {np.degrees(limits[i, 1]):+.2f}] deg'
            for i in np.flatnonzero(outside))
        raise ValueError('Current position outside model range; check zero/direction: '+details)
    if np.max(np.abs(home-start)) > max_travel:
        raise ValueError('Start-to-HOME travel too large; check pose and calibration')
    phase = float(np.clip(phase, 0, 1))
    blend = phase*phase*(3-2*phase)
    return np.clip(start + blend*(home-start), limits[:, 0], limits[:, 1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='/dev/ttyACM0')
    parser.add_argument('--config', type=Path, default=STANDING_CONFIG,
                        help='Fixed-hold HOME config; policy inference uses its original training config')
    parser.add_argument('--calibration', type=Path,
                        default=Path(__file__).with_name('unirex_s288_calibration.json'))
    parser.add_argument('--ramp-seconds', type=float, default=12.)
    parser.add_argument('--hold-seconds', type=float, default=0., help='0: hold until Ctrl+C')
    parser.add_argument('--max-start-travel', type=float, default=1.5)
    parser.add_argument('--timeout', type=float, default=.003)
    parser.add_argument('--arm-home', action='store_true')
    parser.add_argument('--check', action='store_true', help='Validate configuration/calibration without hardware I/O')
    args = parser.parse_args()
    if (not np.isfinite([args.ramp_seconds,args.hold_seconds,args.max_start_travel,args.timeout]).all()
            or args.ramp_seconds < 5 or args.hold_seconds < 0
            or args.max_start_travel <= 0 or args.timeout <= 0):
        parser.error('Require ramp>=5s, hold>=0, positive travel/timeout')
    robot = None
    try:
        config = load_config(args.config)
        validate_calibration(args.calibration, config)
        if args.check:
            print('UniRex HOME and all 14 zero/direction calibrations verified; no hardware I/O.')
            return 0
        if not args.arm_home:
            parser.error('--arm-home is required to send position commands')
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from robot_control.arm.unirex_s288 import UniRexS288Rotor
        robot = UniRexS288Rotor(args.port,args.calibration,configuration=config,
                                 timeout=args.timeout,motor_timeout_enabled=True)
        states = robot.poll_zero_gain(retries=3)
        start = np.array([states[n].model_position_rad for n in ORDER],dtype=float)
        transition_target(config,start,0,args.max_start_travel)
        print(f'Current position -> HOME in {args.ramp_seconds:g}s at Kp15/Kd0. No RL policy.')
        print('Keep the robot supported. Ctrl+C releases gains/torque.')
        began = next_tick = time.perf_counter()
        next_print = began
        while True:
            now = time.perf_counter()
            elapsed = now-began
            if args.hold_seconds and elapsed >= args.ramp_seconds+args.hold_seconds:
                break
            target = transition_target(config,start,elapsed/args.ramp_seconds,args.max_start_travel)
            states = robot.command_model_positions(target.tolist())
            if now >= next_print:
                actual = np.array([states[n].model_position_rad for n in ORDER])
                phase = 'RAMP' if elapsed < args.ramp_seconds else 'HOLD'
                print(f'{phase} t={elapsed:.1f}s max target error={np.max(np.abs(target-actual)):.3f}rad',flush=True)
                next_print = now+1.
            next_tick += config['policy_dt_s']
            if next_tick < time.perf_counter()-config['policy_dt_s']:
                next_tick = time.perf_counter()
            time.sleep(max(0,next_tick-time.perf_counter()))
        return 0
    except KeyboardInterrupt:
        print('Stopped by operator.')
        return 0
    except Exception as exc:
        print(f'HOME STOP: {exc}',file=sys.stderr)
        return 2
    finally:
        if robot is not None:
            robot.close()


if __name__ == '__main__':
    raise SystemExit(main())
