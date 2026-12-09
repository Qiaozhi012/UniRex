"""UniRex layout on the existing MicroDuck synchronous S288 bus driver."""
import json
import math
from pathlib import Path

from .s288_bus_driver import MicroDuck288, HardwareProfile, SafetyLimits, wrap_pi
from .unirex_mouth import UniRexMouth


class UniRexS288Rotor(MicroDuck288):
    def __init__(self, port, calibration_path, *, configuration, mouth_calibration=None, **kwargs):
        config = configuration
        document = json.loads(Path(calibration_path).read_text())
        if any(item.get('position_source') != 'rotor'
               or item.get('model_home_rad') != 0.
               or not math.isfinite(item.get('encoder_home_rad')
                                    if item.get('encoder_home_rad') is not None else float('nan'))
               for item in document.get('joints', [])):
            raise ValueError('UniRex requires a complete rotor q=0 calibration')
        self.outpos_homes = {item['motor_id']: item['outpos_home_rad']
                             for item in document['joints'] if 'outpos_home_rad' in item}
        ids = tuple(sorted(config['joint_to_motor_id'].values()))
        profile = HardwareProfile(
            name='unirex_s288', calibration_robot='unirex_s288',
            default_kp_by_id=dict.fromkeys(ids, 15 / 1280000),
            default_kd_by_id=dict.fromkeys(ids, 0.), effort_limit_nm=.6,
            motor_ids=ids)
        kwargs.pop('position_target_source', None)
        if kwargs.get('safety') is None:
            kwargs['safety'] = SafetyLimits(max_speed_rad_s=11.,
                                          max_following_error_rad=math.inf)
        super().__init__(port, calibration_path, profile=profile,
                         position_target_source='rotor',
                         joint_to_motor_id=config['joint_to_motor_id'],
                         policy_joint_order=config['joint_order'],
                         stand_model_positions=config['home_rad'], **kwargs)
        self.mouth = UniRexMouth(self, mouth_calibration) if mouth_calibration is not None else None

    def outpos_to_model(self, motor_id, angle):
        item = self.calibration[motor_id]
        return item.model_home_rad + item.direction * wrap_pi(angle - self.outpos_homes[motor_id])

    def command_mouth(self, fraction):
        if self.mouth is not None:
            self.mouth.update(fraction)

    def close(self):
        try:
            if self.mouth is not None:
                self.mouth.stop()
        finally:
            super().close()
