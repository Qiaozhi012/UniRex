#!/usr/bin/env python3
"""UniRex 63D tail-phase policy on the established MicroDuck real-IMU loop.

--check validates a bundle without opening motor/IMU devices. Motion uses the
existing explicit --arm-ground-test option after zero AND direction calibration.
"""
import argparse
import functools
import json
from pathlib import Path
import sys
import time

import numpy as np

from unirex_config import CONTRACT, OUTPOS_CONTRACT, ORDER, load_config, sha256, tail_phase, validate_calibration
from unirex_imu_mounting import load_mounting, validate_mounting

SCRIPT_DIR = Path(__file__).resolve().parent
VELSTAND_TASK = 'UniRex-VelStand-v7'
RECOVERY_TASKS = (VELSTAND_TASK, 'UniRex-StandUp')


class VelStandRecovery:
    STILL_SECONDS = 0.5
    START_TIMEOUT_SECONDS = 5.
    RECOVERY_TIMEOUT_SECONDS = 8.
    FALL_TILT_DEG = 40.
    UPRIGHT_TILT_DEG = 25.

    def __init__(self, runtime, *, recovery_timeout=RECOVERY_TIMEOUT_SECONDS, entry_still_seconds=0.5):
        self.runtime = runtime
        self.recovery_timeout = recovery_timeout
        self.entry_still_seconds = entry_still_seconds
        self.recovery_started = 0.
        self.upright_since = None

    def wait_for_stillness(self, robot, imu, args):
        """Read the actual pose with zero gain until body and joints are still."""
        still_since = None
        deadline = time.monotonic() + self.START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            states = robot.poll_zero_gain(retries=3)
            self.runtime.require_online_positions(states)
            joint_speed = np.abs(self.runtime.feedback_velocity(states)).max()
            sample = imu.latest(args.imu_max_age)
            self.runtime.validate_imu(sample, None, args.max_angular_speed)
            now = time.monotonic()
            if joint_speed <= 0.25 and np.linalg.norm(sample.angular_velocity_rad_s) <= 0.15:
                if still_since is None:
                    still_since = now
                if now - still_since >= self.entry_still_seconds:
                    return states
            else:
                still_since = None
            time.sleep(1. / self.runtime.POLICY_RATE_HZ)
        raise self.runtime.DeploymentAbort('VelStand entry timed out while waiting for the robot to be still')

    def begin_recovery(self, elapsed):
        self.recovery_started = elapsed
        self.upright_since = None
        print('VelStand recovery active. Velocity command cleared.', flush=True)

    def allow_velocity(self, tilt_deg, elapsed):
        if self.recovery_started is None:
            if tilt_deg <= self.FALL_TILT_DEG:
                return True
            self.begin_recovery(elapsed)
        if tilt_deg <= self.UPRIGHT_TILT_DEG:
            if self.upright_since is None:
                self.upright_since = elapsed
            if elapsed - self.upright_since >= self.STILL_SECONDS:
                self.recovery_started = None
                print('VelStand upright. Keyboard velocity control available.', flush=True)
                # Discard any input pressed before the upright window completed.
                return False
        else:
            self.upright_since = None
        if elapsed - self.recovery_started >= self.recovery_timeout:
            raise self.runtime.DeploymentAbort('VelStand did not recover within 8 s')
        return False


def read_bundle(path):
    root = Path(path).resolve()
    manifest = json.loads((root/'manifest.json').read_text())
    if manifest.get('robot') != 'unirex_s288' or manifest.get('contract') not in (CONTRACT, OUTPOS_CONTRACT):
        raise ValueError('Not a UniRex deployment bundle')
    for field in ('config_file', 'policy_file'):
        if Path(manifest[field]).name != manifest[field]:
            raise ValueError('Bundle files must be local basenames')
    calibration_file = manifest.get('calibration_file')
    if calibration_file is not None and (not calibration_file or
            Path(calibration_file).name != calibration_file or calibration_file in ('.', '..')):
        raise ValueError('Calibration file must be a local basename')
    config_file, policy = root/manifest['config_file'], root/manifest['policy_file']
    if sha256(config_file) != manifest['config_sha256'] or sha256(policy) != manifest['onnx_sha256']:
        raise ValueError('Bundle hash mismatch')
    config = load_config(config_file)
    if config.get('observation_contract', CONTRACT) != manifest['contract']:
        raise ValueError('Bundle/config observation contract mismatch')
    if 'standing_config_file' in manifest:
        name = manifest['standing_config_file']
        if Path(name).name != name:
            raise ValueError('Standing config must be a local basename')
        standing_path = root/name
        if sha256(standing_path) != manifest['standing_config_sha256']:
            raise ValueError('Standing config hash mismatch')
        standing = load_config(standing_path)
        for field in ('joint_order', 'joint_to_motor_id', 'joint_limits_rad',
                      'model_profile_sha256', 'actuator'):
            if standing[field] != config[field]:
                raise ValueError(f'Standing/policy configuration mismatch: {field}')
        config['startup_home_rad'] = standing['home_rad']
    return manifest, config, policy


def configure_runtime(config, manifest, policy_path, *, pitch_offset_deg=0.,
                      roll_offset_deg=0., yaw_offset_deg=0., recovery_test=False, gamepad=False):
    # Importing the entry itself is side-effect-free. Configure only this
    # process's existing Duck runtime when explicitly requested by main().
    sys.path.insert(0, str(SCRIPT_DIR.parent))
    import s288_control_loop as runtime
    import s288_policy_io as fixture
    from robot_control.arm.unirex_s288 import UniRexS288Rotor
    from robot_control.arm.unirex_mouth import MouthCalibration
    from robot_control.arm.s288_bus_driver import MicroDuck288Error
    from robot_control.imu.mounted_lsm6dsv16x import MountedLSM6DSV16X
    from unirex_gamepad import VelStandGamepad
    from s288_v0_keyboard import KeyboardCommands, TerminalKeyboard

    class Commands(KeyboardCommands):
        def apply(self, key):
            key = key.lower()
            if key in ('w', 's'):
                self.vx = max(-.4, min(.4, round(self.vx + (.1 if key == 'w' else -.1), 2)))
                return True
            if key in ('a', 'd'):
                self.wz = max(-1., min(1., round(self.wz + (.1 if key == 'a' else -.1), 2)))
                return True
            return super().apply(key)

    class Keyboard(TerminalKeyboard):
        def __init__(self):
            super().__init__(enable_head=False)
            self.commands = Commands()

        def start(self):
            import termios
            import tty

            if not sys.stdin.isatty():
                raise RuntimeError('UniRex keyboard control requires terminal stdin')
            self._fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(self._fd)
            tty.setcbreak(self._fd)
            print('W/S vx +/-0.1m/s; A/D yaw +/-0.1rad/s; X/Space zero; Ctrl+C quit. Head/body commands zero.')

    for module in (runtime, fixture):
        module.POLICY_JOINT_ORDER = tuple(config['joint_order'])
        module.JOINT_TO_MOTOR_ID = dict(config['joint_to_motor_id'])
        module.STAND_MODEL_POSITIONS = dict(config['home_rad'])
        module.JOINT_LIMITS = dict(config['joint_limits_rad'])
        module.OBS_SIZE = 63
    fixture.ONNX_INTRA_OP_THREADS = fixture.ONNX_INTER_OP_THREADS = 1
    mouth_calibration = None
    if gamepad:
        try:
            mouth_calibration = MouthCalibration.load()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f'ID 0 mouth control unavailable ({exc}).', flush=True)
        else:
            print('ID 0 mouth control enabled. Use RT alone to open proportionally.', flush=True)
    runtime.MicroDuckJ288 = functools.partial(
        UniRexS288Rotor, configuration=config, mouth_calibration=mouth_calibration
    )
    runtime.LSM6DSV16X = functools.partial(MountedLSM6DSV16X,
        pitch_offset_deg=pitch_offset_deg, roll_offset_deg=roll_offset_deg,
        yaw_offset_deg=yaw_offset_deg)
    runtime.MicroDuckJ288Error = MicroDuck288Error
    runtime.HARDWARE_NAME = 'UniRex S288'
    calibration_file = manifest.get('calibration_file')
    runtime.DEFAULT_CALIBRATION = (
        policy_path.parent/calibration_file if calibration_file
        else SCRIPT_DIR/'unirex_s288_calibration.json'
    )
    runtime.DEFAULT_POLICY = policy_path
    runtime.DEFAULT_STANDUP_POLICY = None
    runtime.RECOVERY_CONTROLLER = (
        VelStandRecovery(
            runtime,
            entry_still_seconds=0.10 if gamepad else 0.5,
            recovery_timeout=float('inf') if recovery_test else VelStandRecovery.RECOVERY_TIMEOUT_SECONDS,
        ) if manifest.get('policy_task') in RECOVERY_TASKS else None
    )
    runtime.DEFAULT_LOG_DIR = SCRIPT_DIR/'logs/unirex_s288'
    runtime.DEFAULT_STAND_RAMP_SECONDS = 12.
    runtime.DEFAULT_POLICY_POSITION_SOURCE = config.get('policy_position_source', 'rotor')
    runtime.DEFAULT_TARGET_SPEED = None
    runtime.POLICY_RAMP_MODE = 'none'
    runtime.PRESERVE_POLICY_CLOCK_PHASE = True
    outpos = manifest['contract'] == OUTPOS_CONTRACT
    runtime.OBSERVATION_MODE = 'unirex_outpos_tail_63d' if outpos else 'unirex_rotor_tail_63d'
    runtime.HEAD_ACTION_INDICES = [0, 1, 2]
    runtime.HEAD_TARGET_LOWPASS = runtime.LEGS_TARGET_LOWPASS = None
    runtime.PD_GAIN_OUTPUT_SCALE = runtime.PD_EFFORT_LIMIT_NM = None
    runtime.PD_SATURATION_EFFORT_NM = runtime.PD_VELOCITY_LIMIT_RAD_S = None
    runtime.POLICY_ENTRY_ACTION = (0.,)*14
    # Startup holding targets are independent of the frozen policy's q-HOME
    # observations and HOME+action outputs.
    startup = config.get('startup_home_rad')
    runtime.STARTUP_STAND_MODEL_TARGETS = (
        tuple(startup[n] for n in ORDER) if startup is not None else None)
    runtime.EXTRA_OBSERVATION_BUILDER = functools.partial(tail_phase, config)
    runtime.COMMAND_SOURCE = VelStandGamepad(mode='active') if gamepad else Keyboard()

    def gains(kp_scale=1., kd_scale=1.):
        if kp_scale != 1. or kd_scale != 1.:
            raise ValueError('UniRex uses matched Kp15/Kd0 without gain scaling')
        ids = config['joint_to_motor_id'].values()
        return dict.fromkeys(ids, 15/1280000), dict.fromkeys(ids, 0.)

    def verify_policy(path, manifest, config):
        if sha256(path) != manifest['onnx_sha256']:
            raise runtime.DeploymentAbort('Use this bundle\'s exact ONNX')
        result = fixture.load_policy(path, expected_obs_size=63)
        metadata = result[0].get_modelmeta().custom_metadata_map
        if (metadata.get('unirex_observation_contract') != manifest['contract']
                or metadata.get('unirex_config_sha256') != manifest['config_sha256']
                or json.loads(metadata.get('unirex_tail_contract', '{}')) != config['tail_contract']
                or metadata.get('unirex_policy_task') != manifest.get('policy_task')
                or result[3] != config['action_scale']):
            raise runtime.DeploymentAbort('UniRex policy/config/tail contract mismatch')
        return result

    def load_policy(path):
        if Path(path).resolve() != policy_path:
            raise runtime.DeploymentAbort('Use this bundle’s exact ONNX')
        return verify_policy(path, manifest, config)

    runtime.POLICY_SWITCHER = None
    runtime.ARM_DELAY_SECONDS = 0.0 if gamepad else 2.0
    if gamepad:
        from unirex_ground_pick import GroundPick, SitStand

        def load_posture(name, controller):
            posture_manifest, posture_config, path = read_bundle(SCRIPT_DIR / 'models' / name)
            policy = verify_policy(path, posture_manifest, posture_config)
            runtime.benchmark_policy(*policy[:3], 10.0)
            return controller(path, posture_manifest, posture_config, config, policy[:3])

        runtime.POLICY_SWITCHER = (
            load_posture('ground_pick', GroundPick),
            load_posture('sitstand', SitStand),
        )

    base_parse = runtime.parse_args

    def parse_args():
        args = base_parse()
        args.imu_pitch_offset_deg = pitch_offset_deg
        args.imu_roll_offset_deg = roll_offset_deg
        args.imu_yaw_offset_deg = yaw_offset_deg
        if gamepad:
            args.imu_calibration_seconds = 1.0
        args.max_speed = 11.
        args.max_following_error = float('inf')
        if manifest.get('policy_task') == VELSTAND_TASK or recovery_test:
            args.max_angular_speed = float('inf')
        if recovery_test:
            args.max_temperature = args.max_inference_ms = float('inf')
            print('VelStand recovery test: joint speed cutoff 11 rad/s. '
                  'Body angular speed, temperature, inference and recovery time limits disabled.',
                  flush=True)
        elif manifest.get('policy_task') == VELSTAND_TASK:
            print('VelStand joint speed cutoff 11 rad/s. Body angular speed abort disabled.', flush=True)
        if (args.action_scale != 1. or args.head_action_scale != 1.
                or args.kp_scale != 1. or args.kd_scale != 1.
                or args.max_policy_offset is not None or args.max_target_speed is not None
                or args.friction_ff_nm != 0. or args.friction_ff_profile is not None
                or args.policy_qdot_delay_steps != 0 or args.policy_position_source != runtime.DEFAULT_POLICY_POSITION_SOURCE
                or args.standup_onnx is not None):
            raise runtime.DeploymentAbort('UniRex requires frozen gains/actions, no extra filter/feedforward/delay')
        args.policy_qdot_delay_steps = config.get('policy_velocity_delay_steps', 0)
        if any(arg.split('=')[0] in ('--vx', '--vy', '--wz', '--head-neck-pitch', '--head-pitch', '--head-yaw', '--head-roll') for arg in sys.argv[1:]):
            raise runtime.DeploymentAbort('Use the selected live input source for UniRex commands')
        args.vx = args.vy = args.wz = 0.
        args.head_neck_pitch = args.head_pitch = args.head_yaw = args.head_roll = 0.
        validate_calibration(args.calibration, config)
        return args

    runtime.scaled_gain_profile = gains
    runtime.load_policy = load_policy
    runtime.parse_args = parse_args
    return runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--recovery-test', action='store_true')
    parser.add_argument('--gamepad', action='store_true')
    parser.add_argument('--imu-pitch-offset-deg', type=float)
    parser.add_argument('--imu-roll-offset-deg', type=float)
    parser.add_argument('--imu-yaw-offset-deg', type=float)
    args, rest = parser.parse_known_args()
    manifest, config, policy = read_bundle(args.bundle)
    if args.recovery_test and manifest.get('policy_task') not in RECOVERY_TASKS:
        parser.error('--recovery-test requires a recovery bundle')
    if args.gamepad and (manifest.get('policy_task') != VELSTAND_TASK or args.recovery_test):
        parser.error('--gamepad requires the VelStand bundle with normal runtime checks')
    mounting = load_mounting()
    for key in ('pitch_offset_deg', 'roll_offset_deg', 'yaw_offset_deg'):
        value = getattr(args, 'imu_'+key)
        if value is not None:
            mounting[key] = value
    try:
        validate_mounting(mounting)
    except ValueError as exc:
        parser.error(str(exc))
    runtime = configure_runtime(config, manifest, policy, recovery_test=args.recovery_test,
                                gamepad=args.gamepad, **mounting)
    print('IMU mounting correction:', mounting, flush=True)
    if args.check:
        runtime.load_policy(policy)
        if manifest['contract'] == OUTPOS_CONTRACT and manifest.get('calibration_file'):
            validate_calibration(policy.parent / manifest['calibration_file'], config)
        print(f"Verified {manifest['contract']}, 63D -> 14 Rotor targets, Kp15/Kd0.")
        print('Policy order:', ','.join(ORDER))
        print('Motor IDs:', [config['joint_to_motor_id'][n] for n in ORDER])
        return 0
    sys.argv = [sys.argv[0], *rest]
    return runtime.main()


if __name__ == '__main__':
    raise SystemExit(main())
