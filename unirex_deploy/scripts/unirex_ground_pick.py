"""Run one phase-commanded GroundPick cycle inside the VelStand control loop."""

import json
import math

import numpy as np

from unirex_config import ORDER, sha256


class PosturePolicy:
    def __init__(self, path, manifest, config, velstand, policy):
        if manifest.get("policy_task") != self.task:
            raise ValueError(f"Expected the {self.task} bundle")
        for key in ("joint_to_motor_id", "position_source", "action_scale", "policy_dt_s",
                    "observation_names", "tail_frequency_hz", "actuator"):
            if config[key] != velstand[key]:
                raise ValueError(f"{self.task} and VelStand differ in {key}")
        coordinates = path.parent / "board_coordinates.json"
        if sha256(coordinates) != manifest["board_coordinates_sha256"]:
            raise ValueError(f"{self.task} board coordinate hash mismatch")
        transform = json.loads(coordinates.read_text())
        if set(transform) != set(ORDER) or any(
            transform[name]["sign"] not in (-1, 1)
            or not math.isfinite(transform[name]["offset_rad"]) for name in ORDER
        ):
            raise ValueError(f"Invalid {self.task} board coordinate transform")
        self.sign = np.array([transform[name]["sign"] for name in ORDER], dtype=np.float32)
        offset = np.array([transform[name]["offset_rad"] for name in ORDER], dtype=np.float32)
        home = np.array([config["home_rad"][name] for name in ORDER], dtype=np.float32)
        self.board_home = offset + self.sign * home
        limits = np.array([config["joint_limits_rad"][name] for name in ORDER], dtype=np.float32)
        board_limits = np.array([velstand["joint_limits_rad"][name] for name in ORDER], dtype=np.float32)
        mapped_limits = np.sort(offset[:, None] + self.sign[:, None] * limits, axis=1)
        self.lower = np.maximum(mapped_limits[:, 0], board_limits[:, 0])
        self.upper = np.minimum(mapped_limits[:, 1], board_limits[:, 1])
        if np.any(self.board_home < self.lower) or np.any(self.board_home > self.upper):
            raise ValueError(f"{self.task} HOME outside shared joint limits")
        self.policy = policy


class GroundPick(PosturePolicy):
    task = "UniRex-GroundPick"
    use_head_command = False

    def __init__(self, path, manifest, config, velstand, policy):
        super().__init__(path, manifest, config, velstand, policy)
        self.period = float(manifest["phase_period_s"])
        if self.period != 4.0:
            raise ValueError("Unsupported GroundPick cycle period")
        self.started = None

    def update(self, elapsed, requested, upright, tilt_deg, q=None, dq=None):
        if self.started is None:
            if requested and upright:
                self.started = elapsed
                print("GroundPick started.", flush=True)
                return True, True
            return False, False
        duration = elapsed - self.started
        if tilt_deg >= 55.0 or (duration >= self.period and upright) or duration >= self.period + 0.6:
            self.started = None
            print("GroundPick returned control to VelStand.", flush=True)
            return False, True
        return True, False

    def command(self, elapsed):
        angle = math.tau * min((elapsed - self.started) / self.period, 1.0)
        return np.array([math.cos(angle), math.sin(angle), 0.0], dtype=np.float32)


class SitStand(PosturePolicy):
    task = "UniRex-SitStand"
    use_head_command = True
    knees = [ORDER.index("left_knee"), ORDER.index("right_knee")]
    RISE_TIMEOUT_SECONDS = 4.0

    def __init__(self, path, manifest, config, velstand, policy):
        super().__init__(path, manifest, config, velstand, policy)
        self.sitting = False
        self.rise_started = None
        self.stable_since = None
        self.recovery_handoff = False

    def update(self, elapsed, requested, upright, tilt_deg, q, dq):
        active = self.sitting or self.rise_started is not None
        if not active:
            if requested and upright:
                self.sitting = True
                print("SitStand sitting.", flush=True)
                return True, True
            return False, False
        if self.sitting and requested:
            self.sitting = False
            self.rise_started = elapsed
            print("SitStand standing up.", flush=True)
        if self.rise_started is not None:
            knee_error = np.max(np.abs(q[self.knees] - self.board_home[self.knees]))
            knee_speed = np.max(np.abs(dq[self.knees]))
            if upright and knee_error < 0.27 and knee_speed < 0.5:
                if self.stable_since is None:
                    self.stable_since = elapsed
            else:
                self.stable_since = None
        stood_up = self.stable_since is not None and elapsed - self.stable_since >= 0.3
        timed_out = self.rise_started is not None and elapsed - self.rise_started >= self.RISE_TIMEOUT_SECONDS
        fell = tilt_deg >= 55.0
        if stood_up or fell or timed_out:
            self.sitting = False
            self.rise_started = self.stable_since = None
            self.recovery_handoff = not stood_up
            if stood_up:
                reason = "standing confirmed"
            elif fell:
                reason = f"fall detected, tilt={tilt_deg:.1f} deg"
            else:
                reason = (
                    f"rise timed out after {self.RISE_TIMEOUT_SECONDS:g} s, "
                    f"tilt={tilt_deg:.1f} deg, max knee error={knee_error:.3f} rad, "
                    f"max knee speed={knee_speed:.3f} rad/s"
                )
            print(f"SitStand returned control to VelStand ({reason}).", flush=True)
            return False, True
        return True, False

    def command(self, elapsed):
        return np.array([float(self.sitting), 0.0, 0.0], dtype=np.float32)
