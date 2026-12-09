"""Right-foot BallKick using the UniRex Walking actuator and Rotor inputs."""

import math

import mujoco
from mjlab.entity import EntityCfg
from mjlab.managers import CurriculumTermCfg, EventTermCfg, ObservationTermCfg, RewardTermCfg, TerminationTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg
from mjlab.sensor import ContactMatch, ContactSensorCfg

from unirex_rl.robot.unirex_s288 import get_unirex_standup_spec

from . import mdp, velocity_agent, velocity_play, velocity_train


BALL_RADIUS = 0.035
BALL_MASS = 0.015
BALL_OFFSET = (0.115, -0.058)
BALL_SPEED = 1.0
EPISODE_S = 5.0


def get_ball_spec():
    spec = mujoco.MjSpec()
    ball = spec.worldbody.add_body(name="ball")
    ball.add_freejoint(name="ball_free")
    ball.add_geom(
        name="ball_geom", type=mujoco.mjtGeom.mjGEOM_SPHERE,
        size=(BALL_RADIUS, 0, 0), mass=BALL_MASS, rgba=(1, 0.55, 0, 1),
        friction=(0.5, 0.005, 0.0001),
    )
    shell_inertia = 2 * BALL_MASS * BALL_RADIUS**2 / 3
    ball.inertia = (shell_inertia,) * 3
    ball.mass = BALL_MASS
    ball.explicitinertial = True
    return spec


def make_cfg(play=False):
    cfg = (velocity_play if play else velocity_train).make_cfg()
    cfg.scene.entities["robot"].spec_fn = get_unirex_standup_spec
    cfg.scene.entities["ball"] = EntityCfg(
        spec_fn=get_ball_spec, init_state=EntityCfg.InitialStateCfg(pos=(0.115, -0.058, BALL_RADIUS)),
    )
    cfg.episode_length_s = EPISODE_S
    cfg.sim.nconmax = max(cfg.sim.nconmax or 0, 96)

    sole = "right_foot_collision"
    ball_geom = ContactMatch(mode="geom", pattern="ball_geom", entity="ball")
    support = ContactSensorCfg(
        name="support_foot_ground_contact",
        primary=ContactMatch(mode="geom", pattern="left_foot_collision", entity="robot"),
        secondary=ContactMatch(mode="body", pattern="terrain"),
        fields=("found", "force"), reduce="netforce", num_slots=1, history_length=cfg.decimation,
    )
    kick = ContactSensorCfg(
        name="kick_foot_ball_contact",
        primary=ContactMatch(mode="geom", pattern=sole, entity="robot"),
        secondary=ball_geom, fields=("force",), reduce="none", history_length=cfg.decimation,
    )
    other = ContactSensorCfg(
        name="other_ball_contact",
        primary=ContactMatch(mode="geom", pattern=r".*_collision$", entity="robot", exclude=(sole,)),
        secondary=ball_geom, fields=("force",), reduce="none", history_length=cfg.decimation,
    )
    cfg.scene.sensors = (*cfg.scene.sensors, support, kick, other)
    cfg.terminations["ball_nan_state"] = TerminationTermCfg(
        func=mdp.robot_state_is_nan, params={"asset_cfg": SceneEntityCfg("ball")},
    )

    for name in (
        "track_linear_velocity", "track_angular_velocity", "air_time", "foot_clearance",
        "foot_swing_height", "foot_slip", "pose", "head_pose_tracking", "head_pose_bias",
        "body_pose_tracking", "short_air_time", "command_standstill",
    ):
        cfg.rewards.pop(name, None)
    cfg.rewards["ball_forward_velocity"] = RewardTermCfg(
        func=mdp.ball_forward_velocity_after_kick, weight=12.0,
        params={"max_speed": BALL_SPEED, "kick_sensor": kick.name,
                "other_sensor": other.name, "support_sensor": support.name},
    )
    cfg.rewards["ball_speed_overshoot"] = RewardTermCfg(
        func=mdp.ball_speed_overshoot, weight=-4.0, params={"target_speed": BALL_SPEED},
    )
    cfg.rewards["support_foot_grounded"] = RewardTermCfg(
        func=mdp.kick_support_foot_grounded, weight=2.0, params={"sensor_name": support.name},
    )
    for name, pattern, weight, std in (
        ("pose_stand_legs", r"^(left|right)_(hip_yaw|hip_roll|hip_pitch|knee|ankle)$", 2.0, 0.5),
        ("pose_stand_neck", r"^(neck_pitch|head_pitch|head_yaw|head_roll)$", 1.0, 0.3),
    ):
        cfg.rewards[name] = RewardTermCfg(
            func=mdp.pose_target_match, weight=weight,
            params={"std": std, "asset_cfg": SceneEntityCfg("robot", joint_names=(pattern,))},
        )
    cfg.rewards["upright"].params["std"] = math.sqrt(0.05)
    cfg.rewards["height_stand"] = RewardTermCfg(
        func=mdp.height_target_gaussian, weight=1.0, params={"target_height": 0.145, "std": 0.04},
    )
    cfg.rewards["action_rate_l2"].weight = -0.1

    for name in ("standing_envs", "head_pose_range", "body_pose_range", "head_pose_bias_weight"):
        cfg.curriculum.pop(name, None)
    if play:
        cfg.events.pop("push_robot", None)
    else:
        push = cfg.events["push_robot"]
        push.interval_range_s = (3.0, 6.0)
        push.params["velocity_range"] = {"x": (0.0, 0.0), "y": (0.0, 0.0)}
        cfg.curriculum["push_magnitude"] = CurriculumTermCfg(
            func=mdp.push_curriculum,
            params={
                "event_name": "push_robot",
                "push_stages": [
                    {"step": 0, "velocity_range": {"x": (0.0, 0.0), "y": (0.0, 0.0)}},
                    {"step": 12000, "velocity_range": {"x": (-0.08, 0.08), "y": (-0.08, 0.08)}},
                    {"step": 24000, "velocity_range": {"x": (-0.30, 0.30), "y": (-0.30, 0.30)}},
                ],
            },
        )

    twist = cfg.commands["twist"]
    twist.heading_command = False
    twist.rel_standing_envs = 1.0 if play else 0.25
    twist.rel_heading_envs = twist.rel_forward_envs = twist.rel_turn_in_place_envs = 0.0
    twist.ranges.heading = None
    twist.resampling_time_range = (EPISODE_S, 2 * EPISODE_S)
    for axis, limit in (("lin_vel_x", 0.01), ("lin_vel_y", 0.01), ("ang_vel_z", 0.05)):
        setattr(twist.ranges, axis, (0.0, 0.0) if play else (-limit, limit))
    padding = 0.0 if play else 1e-4
    for name in ("head_pose", "body_pose"):
        command = cfg.commands[name]
        command.ranges = ((-padding, padding),) * len(command.ranges)
    critic = cfg.observations["critic"].terms
    critic["ball_position"] = ObservationTermCfg(func=mdp.kick_ball_position)
    critic["ball_velocity"] = ObservationTermCfg(func=mdp.kick_ball_velocity)

    pitch = math.radians(3.5)
    cfg.events["reset_base"].params.update(
        pose_range={"z": (0.003, 0.003) if play else (0.002, 0.004),
                    "pitch": (pitch, pitch), "yaw": (0.0, 0.0) if play else (-math.pi, math.pi)},
        velocity_range={},
    )
    cfg.events["reset_robot_joints"].params.update(
        position_range=(0.0, 0.0) if play else (-0.008, 0.008),
        velocity_range=(0.0, 0.0),
    )
    cfg.events["reset_ball"] = EventTermCfg(
        func=mdp.reset_kick_ball, mode="reset",
        params={"offset": BALL_OFFSET, "noise_xy": 0.0 if play else 0.012, "radius": BALL_RADIUS},
    )
    return cfg


def make_agent_cfg():
    agent = velocity_agent.make_cfg()
    agent.experiment_name = "ball_kick_right_unirex"
    agent.max_iterations = 5000
    return agent
