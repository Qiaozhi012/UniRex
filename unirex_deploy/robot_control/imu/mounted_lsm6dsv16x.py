"""Constant sensor-to-body rotation for a remounted LSM6DSV16X."""
import math
import numpy as np

from .lsm6dsv16x import LSM6DSV16X, ImuSample


def sensor_to_body_rotation(pitch_offset_deg=0., roll_offset_deg=0., yaw_offset_deg=0.):
    """Offsets are pitch/roll observed with the physical trunk upright.

    Apply Rx(roll), Ry(pitch), then Rz(yaw). Positive yaw means the
    sensor X axis turns toward body +Y when viewed from above.
    """
    if any(not math.isfinite(x) or abs(x) > 45 for x in (pitch_offset_deg, roll_offset_deg)):
        raise ValueError('IMU mounting offsets must be finite and within +/-45 degrees')
    if not math.isfinite(yaw_offset_deg) or abs(yaw_offset_deg) > 180:
        raise ValueError("IMU yaw must be finite and within +/-180 degrees")
    p, r, y = np.radians([pitch_offset_deg, roll_offset_deg, yaw_offset_deg])
    cp, sp, cr, sr = math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    rx = np.array([[1., 0., 0.], [0., cr, -sr], [0., sr, cr]])
    ry = np.array([[cp, 0., sp], [0., 1., 0.], [-sp, 0., cp]])
    cy, sy = math.cos(y), math.sin(y)
    rz = np.array([[cy, -sy, 0.], [sy, cy, 0.], [0., 0., 1.]])
    return rz @ ry @ rx


class MountedLSM6DSV16X(LSM6DSV16X):
    def __init__(self, *args, pitch_offset_deg=0., roll_offset_deg=0., yaw_offset_deg=0., **kwargs):
        self.sensor_to_body = sensor_to_body_rotation(pitch_offset_deg, roll_offset_deg, yaw_offset_deg)
        super().__init__(*args, **kwargs)

    def latest(self, max_age_s=.05):
        sample = super().latest(max_age_s)
        rotate = lambda vector: (self.sensor_to_body @ vector).astype(np.float32)
        return ImuSample(timestamp=sample.timestamp,
                         accel_m_s2=rotate(sample.accel_m_s2),
                         angular_velocity_rad_s=rotate(sample.angular_velocity_rad_s),
                         projected_gravity=rotate(sample.projected_gravity),
                         temperature_c=sample.temperature_c)

    @property
    def gyro_bias(self):
        return (self.sensor_to_body @ super().gyro_bias).astype(np.float32)
