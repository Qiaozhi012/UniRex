"""ID 0 mouth control on the UniRex S288 serial bus."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import time

from .uniarm_l1_bus import MotorState


MOTOR_ID = 0
ZERO_FILE = Path.home() / ".config/unirex/mouth_zero.json"
MAX_TARGET_SPEED = math.radians(120)
ENDPOINT_MARGIN = math.radians(3)


@dataclass(frozen=True)
class MouthCalibration:
    rotor_zero_rad: float
    output_zero_rad: float
    rotor_open_rad: float
    output_open_rad: float

    @classmethod
    def load(cls, path=ZERO_FILE):
        data = json.loads(path.read_text())
        if data.get("motor_id") != MOTOR_ID:
            raise ValueError("Mouth calibration must belong to ID 0")
        calibration = cls(**{name: float(data[name]) for name in cls.__annotations__})
        rotor_travel = calibration.rotor_travel
        output_travel = calibration.output_travel
        if not (math.radians(0.5) <= abs(output_travel) < math.pi
                and rotor_travel * output_travel > 0
                and abs(rotor_travel - output_travel) <= ENDPOINT_MARGIN):
            raise ValueError("ID 0 endpoint travel is invalid or the encoders disagree")
        return calibration

    @property
    def rotor_travel(self):
        return math.remainder(self.rotor_open_rad - self.rotor_zero_rad, math.tau)

    @property
    def output_travel(self):
        return math.remainder(self.output_open_rad - self.output_zero_rad, math.tau)


class UniRexMouth:
    def __init__(self, robot, calibration):
        self.robot = robot
        self.sdk = robot.sdk
        self.sdk.motor_states[MOTOR_ID] = MotorState(id=MOTOR_ID)
        self.calibration = calibration
        self.rotor_zero = None
        self.target = None
        self.last_tick = None
        self.enabled = True

    def _feedback(self):
        state = self.sdk.read(expected_motor_id=MOTOR_ID)
        if state is None:
            raise RuntimeError(f"feedback lost ({self.sdk.last_read_error})")
        angle = math.remainder(state.OutPos_rad - self.calibration.output_zero_rad, math.tau)
        travel = self.calibration.output_travel
        if not min(0.0, travel) - ENDPOINT_MARGIN <= angle <= max(0.0, travel) + ENDPOINT_MARGIN:
            raise RuntimeError("output outside calibrated travel")
        if state.MError or state.ExFlag or max(state.temp_case, state.temp_winding) >= 70:
            raise RuntimeError("motor fault or temperature limit")
        if self.rotor_zero is None:
            rotor_angle = math.remainder(state.pos_rad - self.calibration.rotor_zero_rad, math.tau)
            if abs(rotor_angle - angle) > ENDPOINT_MARGIN:
                raise RuntimeError("rotor and output encoders disagree")
            self.rotor_zero = state.pos_rad - rotor_angle
            self.target = state.pos_rad
        return state

    def update(self, fraction):
        if not self.enabled:
            return
        try:
            if self.rotor_zero is None:
                self.sdk.write_control_packet(MOTOR_ID, kp=0.0, kd=0.0, speed=0.0)
                self._feedback()
                self.last_tick = time.monotonic()
                return
            now = time.monotonic()
            max_step = MAX_TARGET_SPEED * min(now - self.last_tick, 0.02)
            goal = self.rotor_zero + fraction * self.calibration.rotor_travel
            self.target += max(-max_step, min(max_step, goal - self.target))
            self.last_tick = now
            self.sdk.write_control_packet(MOTOR_ID, pos=self.target, kp_raw=15, kd_raw=0,
                                          torque=0.0, speed=0.0, timeout_enable=1)
            self._feedback()
        except (OSError, RuntimeError) as exc:
            self.stop()
            print(f"ID 0 mouth control stopped ({exc}).", flush=True)

    def stop(self):
        if self.enabled and self.rotor_zero is not None:
            self.robot.safe_stop(motor_ids=(MOTOR_ID,))
        self.enabled = False
