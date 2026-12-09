#!/usr/bin/env python3
"""UniRex rotor q=0 capture/direction calibration using the Duck tools.

Capture uses zero gains/torque only. Direction testing is separately explicit.
The reference is URDF q=0, NOT trained standing HOME.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
import time

from unirex_config import CONTRACT, DEFAULT_CONFIG, load_config, validate_calibration

ACTIVE_BUNDLE = Path(__file__).with_name('models') / 'walk'


def configure_calibration(config, outpos_from_rotor=None):
    import s288_calibration_io as tool
    tool.__doc__ = ('Capture OutPos at model q=0 using zero gains and torque.'
                    if outpos_from_rotor else __doc__)
    tool.JOINTS = tuple((name, config['joint_to_motor_id'][name], 0.) for name in config['joint_order'])
    tool.MOTOR_IDS = [motor for _, motor, _ in tool.JOINTS]
    tool.JOINT_BY_ID = {motor: name for name, motor, _ in tool.JOINTS}
    tool.MOTOR_GROUPS = {
        'all': list(tool.MOTOR_IDS),
        'head': [config['joint_to_motor_id'][n] for n in ('neck_pitch', 'head_pitch', 'head_yaw')],
        'left': [config['joint_to_motor_id'][n] for n in config['joint_order'] if n.startswith('left_')],
        'right': [config['joint_to_motor_id'][n] for n in config['joint_order'] if n.startswith('right_')],
        'tail': [config['joint_to_motor_id']['tail_yaw']],
    }
    tool.CALIBRATION_ROBOT = 'unirex_s288'
    tool.DEFAULT_POSITION_SOURCE = 'outpos' if outpos_from_rotor else 'rotor'
    tool.DEFAULT_GROUP = 'all'
    tool.DEFAULT_OUTPUT = Path(__file__).with_name('unirex_s288_calibration.json')
    original_parse, original_write = tool.parse_args, tool.write_json
    if outpos_from_rotor:
        rotor_config = {**config, 'observation_contract': CONTRACT}
        rotor_document = validate_calibration(outpos_from_rotor, rotor_config)
        tool.DEFAULT_OUTPUT = outpos_from_rotor.with_name('unirex_outpos_calibration.json')

        def merge_outpos_samples(path, samples, _position_source):
            if path.exists():
                document = validate_calibration(path, rotor_config)
                rotor = {item['motor_id']: item for item in rotor_document['joints']}
                for item in document['joints']:
                    source = rotor[item['motor_id']]
                    if any(item[key] != source[key] for key in ('encoder_home_rad', 'direction')):
                        raise tool.CalibrationAbort('Existing output uses a different Rotor calibration')
            else:
                document = rotor_document
            for item in document['joints']:
                if item['motor_id'] not in samples:
                    continue
                mean, std = tool.circular_mean(samples[item['motor_id']])
                if std > .02:
                    raise tool.CalibrationAbort(f"ID {item['motor_id']} moved during OutPos capture")
                item.update(outpos_home_rad=mean, outpos_capture_std_rad=std,
                            outpos_sample_count=len(samples[item['motor_id']]))
            return document

        tool.merge_home_samples = merge_outpos_samples

    def parse_args():
        args = original_parse(default_port='/dev/ttyACM0')
        if args.position_source != tool.DEFAULT_POSITION_SOURCE:
            raise tool.CalibrationAbort(f'Expected {tool.DEFAULT_POSITION_SOURCE} capture')
        if outpos_from_rotor and (args.calibrate_directions or args.output.resolve() == outpos_from_rotor.resolve()):
            raise tool.CalibrationAbort('OutPos capture reuses Rotor directions and requires a separate output file')
        if args.output.exists():
            validate_calibration(args.output, config, require_complete=False)
        return args

    def write_json(path, document):
        # Record exact raw encoder reference separately from training HOME.
        for item in document['joints']:
            item['position_source'] = 'rotor'
            if item.get('sample_count', 0) and item.get('capture_std_rad', 0) > .02:
                raise tool.CalibrationAbort(f"ID {item['motor_id']} moved during zero capture; std >0.02rad")
        document['training_profile_sha256'] = config['model_profile_sha256']
        if path.exists():
            shutil.copy2(path, path.with_name(path.name + f'.before_{time.time_ns()}.bak'))
        original_write(path, document)

    tool.parse_args, tool.write_json = parse_args, write_json
    return tool


def main():
    parser = argparse.ArgumentParser(add_help=False)
    bundled_config = ACTIVE_BUNDLE / 'robot_config.json'
    parser.add_argument('--config', type=Path,
                        default=bundled_config if ACTIVE_BUNDLE.is_dir() else DEFAULT_CONFIG)
    parser.add_argument('--outpos-from-rotor', type=Path,
                        help='Capture OutPos q=0 and add it to a separate copy of this Rotor calibration')
    parser.add_argument('--check', action='store_true')
    args, rest = parser.parse_known_args()
    config = load_config(args.config)
    tool = configure_calibration(config, args.outpos_from_rotor)
    if args.outpos_from_rotor is None and args.config.resolve() == bundled_config.resolve():
        from deploy_unirex_s288_real import read_bundle
        manifest, _, _ = read_bundle(ACTIVE_BUNDLE)
        tool.DEFAULT_OUTPUT = ACTIVE_BUNDLE / manifest['calibration_file']
    if args.check:
        print(json.dumps({'robot': 'unirex_s288', 'reference_pose': 'mujoco_reset_qpos_zero',
                          'groups': tool.MOTOR_GROUPS, 'output': str(tool.DEFAULT_OUTPUT),
                          'hardware_io': False}, indent=2))
        return 0
    sys.argv = [sys.argv[0], *rest]
    return tool.main()


if __name__ == '__main__':
    raise SystemExit(main())
