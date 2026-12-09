"""Train Rotor policies across passive drivetrain travel measured on UniRex."""

import math

from mjlab.envs.mdp.dr.joint import joint_limits
from mjlab.managers.event_manager import EventTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg

# Conservative symmetric envelopes from the moving, offset-centered 95th
# percentiles in the five 2026-12-02 Rotor logs. Both flanks are sampled
# independently from the nominal 2 degrees. Cap this first experiment at
# 6 degrees, especially on the hip pitches, where held-out fits generalize poorly.
JOINTS_BY_MAX_HALF_TRAVEL_DEG = {
    3: ("left_ankle", "right_hip_roll"),
    4: ("neck_pitch", "left_hip_roll", "right_hip_yaw", "tail_yaw"),
    5: ("head_yaw", "left_hip_yaw", "right_knee", "right_ankle"),
    6: ("head_pitch", "left_hip_pitch", "left_knee", "right_hip_pitch"),
}


def add_transmission_dr(cfg):
    """Sample physical joint stops at startup and return the recorded settings."""
    nominal = math.radians(2.0)
    for max_degrees, joints in JOINTS_BY_MAX_HALF_TRAVEL_DEG.items():
        bound = math.radians(max_degrees)
        cfg.events[f"transmission_joint_limits_{max_degrees}deg"] = EventTermCfg(
            func=joint_limits,
            mode="startup",
            params={
                "asset_cfg": SceneEntityCfg(
                    name="robot",
                    joint_names=tuple(f"passive_{name}_backlash" for name in joints),
                ),
                "ranges": {0: (-bound, -nominal), 1: (nominal, bound)},
                "operation": "abs",
            },
        )
    return {
        "source": "UniRex Rotor/OutPos VelStand logs, 2026-12-02",
        "minimum_flank_deg": 2,
        "maximum_flank_deg_by_joint": {
            joint: limit for limit, joints in JOINTS_BY_MAX_HALF_TRAVEL_DEG.items()
            for joint in joints
        },
    }
