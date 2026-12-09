"""UniRex frozen training contract. Importing this module performs no I/O."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROBOT = 'unirex_s288'
ORDER = ('neck_pitch', 'head_pitch', 'head_yaw', 'left_hip_yaw',
         'left_hip_roll', 'left_hip_pitch', 'left_knee', 'left_ankle',
         'right_hip_yaw', 'right_hip_roll', 'right_hip_pitch', 'right_knee',
         'right_ankle', 'tail_yaw')
OBS_NAMES = ('base_ang_vel,projected_gravity,joint_pos,joint_vel,actions,'
             'command,head_command,body_command,tail_phase')
CONTRACT = 'unirex_tail_phase_63d_v1'
OUTPOS_CONTRACT = 'unirex_outpos_tail_phase_63d_v2'
DEFAULT_CONFIG = Path(__file__).parent / 'models/walk/robot_config.json'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_config(path=DEFAULT_CONFIG):
    config = json.loads(Path(path).read_text())
    if config.get('robot') != ROBOT or tuple(config.get('joint_order', ())) != ORDER:
        raise ValueError('UniRex robot/joint order mismatch')
    mapping = config['joint_to_motor_id']
    if (set(mapping) != set(ORDER) or len(set(mapping.values())) != 14
            or any(type(i) is not int or not 0 <= i <= 14 for i in mapping.values())):
        raise ValueError('UniRex requires 14 unique motor IDs in 0..14')
    for name in ORDER:
        home = config['home_rad'][name]
        low, high = config['joint_limits_rad'][name]
        if not all(math.isfinite(x) for x in (home, low, high)) or not low <= home <= high or low >= high:
            raise ValueError(f'Invalid UniRex HOME/range: {name}')
    if (config['observation_size'] != 63 or config['observation_names'] != OBS_NAMES
            or config['policy_dt_s'] != .02 or config['action_scale'] != 1.
            or config['position_source'] != 'rotor'):
        raise ValueError('Unsupported UniRex observation/action contract')
    if config.get('observation_contract', CONTRACT) == OUTPOS_CONTRACT:
        if (config.get('policy_position_source') != 'outpos'
                or config.get('policy_velocity_source') != 'outpos_difference'
                or config.get('policy_velocity_delay_steps') != 1):
            raise ValueError('Invalid Walking v2 output encoder contract')
    elif config.get('observation_contract', CONTRACT) != CONTRACT or config.get('policy_position_source', 'rotor') != 'rotor':
        raise ValueError('Unknown policy encoder contract')
    actuator = config['actuator']
    if (actuator['kp_sdk'] != 15 / 1280000 or actuator['kd_sdk'] != 0.
            or actuator['gear_ratio'] != 288.35 or actuator['model'] != 'm6'):
        raise ValueError('UniRex requires matched S288 M6 Kp15/Kd0')
    if not math.isfinite(config['tail_frequency_hz']) or config['tail_frequency_hz'] <= 0:
        raise ValueError('Invalid tail clock')
    return config


def tail_phase(config, elapsed):
    phase = 2 * math.pi * config['tail_frequency_hz'] * elapsed
    return np.array([math.sin(phase), math.cos(phase)], dtype=np.float32)


def validate_calibration(path, config, *, require_complete=True):
    document = json.loads(Path(path).read_text())
    if document.get('robot') != ROBOT or document.get('reference_pose') != 'mujoco_reset_qpos_zero':
        raise ValueError('Use a separate UniRex q=0 calibration, not MicroDuck calibration')
    entries = document.get('joints', [])
    if (len(entries) != 14 or {(x.get('joint_name'), x.get('motor_id')) for x in entries}
            != set(config['joint_to_motor_id'].items())):
        raise ValueError('Calibration motor mapping does not match UniRex')
    for item in entries:
        if item.get('model_home_rad') != 0. or item.get('position_source', 'rotor') != 'rotor':
            raise ValueError('Calibration reference must be rotor encoder at model q=0')
        if require_complete and config.get('observation_contract') == OUTPOS_CONTRACT:
            outpos_home = item.get('outpos_home_rad')
            if type(outpos_home) not in (float, int) or not math.isfinite(outpos_home):
                raise ValueError(f"Missing OutPos q=0 calibration: {item['joint_name']}")
        encoder, direction = item.get('encoder_home_rad'), item.get('direction')
        if encoder is not None and not math.isfinite(encoder):
            raise ValueError('Nonfinite encoder reference')
        if require_complete and (encoder is None or type(direction) is not int or direction not in (-1, 1)):
            raise ValueError(f"Incomplete zero/direction: {item['joint_name']}")
    return document
