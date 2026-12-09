"""Hardware mounting configuration, independent of policy HOME and hashes."""
import json
import math
from pathlib import Path

DEFAULT_MOUNTING = Path(__file__).with_name('unirex_imu_mounting.json')


OFFSET_LIMITS = {'pitch_offset_deg': 45, 'roll_offset_deg': 45, 'yaw_offset_deg': 180}


def validate_mounting(offsets):
    for key, limit in OFFSET_LIMITS.items():
        value = offsets[key]
        if not math.isfinite(value) or abs(value) > limit:
            raise ValueError(f'IMU {key} must be finite and within +/-{limit} degrees')


def load_mounting(path=DEFAULT_MOUNTING):
    path = Path(path)
    if not path.exists():
        return dict.fromkeys(OFFSET_LIMITS, 0.)
    data = json.loads(path.read_text())
    if data.get('robot') != 'unirex_s288':
        raise ValueError('Wrong robot in IMU mounting configuration')
    result = {key: float(data[key]) for key in ('pitch_offset_deg', 'roll_offset_deg')}
    result['yaw_offset_deg'] = float(data.get('yaw_offset_deg', 0.))
    validate_mounting(result)
    return result
