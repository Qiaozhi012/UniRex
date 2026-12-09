"""Pollen Robotics keyframes mapped to the frozen UniRex VelStand command ABI."""

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

PRIORITY = ("excited", "angry", "curious", "laugh", "sad", "yes", "no")
HEAD_JOINTS = ("neck_pitch", "head_pitch", "head_yaw")
TRACKED_AXES = (*HEAD_JOINTS, "body_z", "body_pitch", "body_roll")
UNIREX_BODY_FORMAT = "unirex_body_v1"
# Neck uses the final VelStand curriculum. Pitch/yaw use the deployed gamepad
# bounds. Body limits are the standing body-command ranges of the frozen task.
COMMAND_BOUNDS = np.array([
    [-0.4361420119390884, 0.9775746821763185],
    [-0.50, 0.50],
    [-0.70, 0.70],
    [-0.025, 0.01],
    [-np.pi / 15, np.pi / 15],
    [-np.pi / 15, np.pi / 15],
])
SOURCE_FIELDS = ("neck", "head_pitch", "head_yaw", "body_z", "body_pitch", "body_roll", "mouth")
SOURCE_SIGNS = np.array([-1., 1., 1., 1., 1., 1., 1.])


@dataclass(frozen=True)
class Frame:
    requested: np.ndarray
    limited: np.ndarray
    mouth: float

    def commands(self) -> dict[str, np.ndarray]:
        neck, pitch, yaw, body_z, body_pitch, body_roll = self.limited
        return {
            "twist": np.zeros(3),
            "head_pose": np.array([neck, pitch, yaw, 0.]),
            "body_pose": np.array([0., 0., body_z, body_roll, body_pitch, 0.]),
        }


@dataclass(frozen=True)
class Emotion:
    name: str
    timestamps: np.ndarray
    values: np.ndarray
    sounds: tuple[Path, ...]
    unsupported: dict[str, float]
    head_roll_peak: float
    metadata_duration: float

    @classmethod
    def load(cls, dataset: Path, row: dict) -> "Emotion":
        motion = json.loads((dataset / row["keyframes"]).read_text())
        keys = motion["keyframes"]
        times = np.array([key["t"] for key in keys], dtype=float)
        if (times.size == 0 or not np.isfinite(times).all() or times[0] < 0
                or np.any(np.diff(times) <= 0)):
            raise ValueError(f"{row['name']}: invalid timestamps")
        values = np.array([[key.get(field, 0.) for field in SOURCE_FIELDS] for key in keys], dtype=float)
        if row.get("command_format") != UNIREX_BODY_FORMAT:
            # robotd's official emotion mapping always supplies zero body roll.
            values[:, SOURCE_FIELDS.index("body_roll")] = 0.
        head_roll = np.array([key.get("head_roll", 0.) for key in keys], dtype=float)
        if not np.isfinite(values).all() or not np.isfinite(head_roll).all():
            raise ValueError(f"{row['name']}: nonfinite keyframe")
        unsupported = {}
        for key in keys:
            if key.get("skill"):
                unsupported.setdefault(f"skill={key['skill']}", key["t"])
            for mode in ("relax", "soften"):
                if key.get(mode):
                    unsupported.setdefault(mode, key["t"])
        if motion.get("pose_joints"):
            unsupported["pose_joints"] = min(stage["at"] for stage in motion["pose_joints"])
        return cls(row["name"], times, values * SOURCE_SIGNS,
                   tuple(dataset / sound for sound in row["sounds"]), unsupported,
                   float(np.abs(head_roll).max()), float(row["duration_s"]))

    def sample(self, seconds: float) -> Frame:
        if self.unsupported:
            raise ValueError(f"{self.name}: unsupported modes {self.unsupported}")
        if not np.isfinite(seconds):
            raise ValueError("Playback time must be finite")
        # The stock player holds the first frame until its timestamp and
        # releases the command at the first policy tick past the last frame.
        if seconds < 0 or seconds > self.timestamps[-1] + 1e-9:
            return Frame(np.zeros(len(TRACKED_AXES)), np.zeros(len(TRACKED_AXES)), 0.)
        neck_to_mouth = [np.interp(seconds, self.timestamps, column) for column in self.values.T]
        requested = np.array(neck_to_mouth[:-1])
        limited = np.clip(requested, COMMAND_BOUNDS[:, 0], COMMAND_BOUNDS[:, 1])
        return Frame(requested, limited, float(np.clip(neck_to_mouth[-1], 0., 1.)))
