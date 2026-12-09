"""Register the UniRex training recipes."""

from mjlab.tasks.registry import register_mjlab_task
from mjlab.tasks.velocity.rl import VelocityOnPolicyRunner
from mjlab.managers.event_manager import EventTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg

from unirex_rl.robot.unirex_s288 import get_home_frame, load_profile

from . import standup_agent, standup_play, standup_train
from . import velocity_agent, velocity_outpos, velocity_play, velocity_train
from . import velstand_agent, velstand_play, velstand_train
from . import sitstand_agent, sitstand_play, sitstand_train
from . import ground_pick_agent, ground_pick_play, ground_pick_train
from . import ball_kick
from .biased_backlash import add_biased_backlash
from .mdp import randomize_electronics_mount

TASKS = {
    "velocity": "UniRex-Velocity",
    "velocity_outpos": "UniRex-Velocity-OutPos",
    "standup": "UniRex-StandUp",
    "velstand": "UniRex-VelStand-v7",
    "sitstand": "UniRex-SitStand",
    "ground_pick": "UniRex-GroundPick",
    "ball_kick": "UniRex-BallKick",
}


class UniRexRunner(VelocityOnPolicyRunner):
    """Use mjlab's normalized policy export and velocity command viewer."""

    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        algorithm = train_cfg.get("algorithm", {})
        symmetry = algorithm.get("symmetry_cfg")
        if isinstance(symmetry, dict) and "_env" in symmetry:
            algorithm["symmetry_cfg"] = {k: v for k, v in symmetry.items() if k != "_env"}


profile = load_profile()


def _remap_sitstand_pose(cfg):
    offsets = profile["zero_reference"]["new_q_equals_old_q_minus_rad"]
    neck_sign = profile["sitstand_neck_coordinate_sign"]
    neck_offset = profile["neck_zero_reference"]["new_q_equals_old_q_plus_rad"]

    def remap(joint, angle):
        if joint == "neck_pitch":
            return neck_sign * angle + neck_offset
        return angle - offsets.get(joint, 0.0)

    for term_name in ("seated_goal", "seat_pose_cost"):
        params = cfg.rewards[term_name].params
        params["pose"] = tuple(
            remap(joint, angle)
            for joint, angle in zip(params["asset_cfg"].joint_names, params["pose"], strict=True)
        )
    if "reset_sitstand" in cfg.events:
        params = cfg.events["reset_sitstand"].params
        params["sit_joint_pos"] = {
            joint: remap(joint, angle) for joint, angle in params["sit_joint_pos"].items()
        }


def _apply_model_profile(name, cfg):
    if name in profile.get("home_tasks", ()):
        cfg.scene.entities["robot"].init_state = get_home_frame()
        if name == "standup" and "standing_height_m" in profile:
            height = profile["standing_height_m"]
            for term_name in ("height_stand", "height_stand_sharp", "height_stand_l1", "standing_composite"):
                cfg.rewards[term_name].params["target_height"] = height
            cfg.rewards["upright_sharp"].params["height_high"] = height
            cfg.rewards["body_pose_tracking"].params["nominal_height"] = height
    if name in ("ground_pick", "sitstand") and "head_electronics_mount" in profile:
        # These posture recipes embed the previous model's joint frame.
        cfg.scene.entities["robot"].init_state = get_home_frame()
        limits = {
            joint: tuple(values["range_rad"])
            for joint, values in profile["joints"].items()
            if values.get("enabled", True)
        }
        if name == "sitstand":
            # The seated pose uses the wider hip travel in the SitStand spec.
            old_limits = cfg.actions["joint_pos"].clip
            for joint in ("left_hip_pitch", "right_hip_pitch"):
                limits[joint] = old_limits[joint]
            _remap_sitstand_pose(cfg)
        cfg.actions["joint_pos"].clip = limits
        cfg.events["electronics_mount"] = EventTermCfg(
            func=randomize_electronics_mount,
            mode="reset",
            params={
                "asset_cfg": SceneEntityCfg("robot", body_names=("head_electronics",)),
                "offset_range_m": tuple(profile["head_electronics_mount"]["fore_aft_offset_m"]),
            },
        )
    if profile.get("default_biased_backlash"):
        add_biased_backlash(cfg)
    return cfg


for name, train, play, agent in (
    ("velocity", velocity_train, velocity_play, velocity_agent),
    ("standup", standup_train, standup_play, standup_agent),
    ("velstand", velstand_train, velstand_play, velstand_agent),
    ("sitstand", sitstand_train, sitstand_play, sitstand_agent),
    ("ground_pick", ground_pick_train, ground_pick_play, ground_pick_agent),
):
    register_mjlab_task(
        task_id=TASKS[name],
        env_cfg=_apply_model_profile(name, train.make_cfg()),
        play_env_cfg=_apply_model_profile(name, play.make_cfg()),
        rl_cfg=agent.make_cfg(), runner_cls=UniRexRunner,
    )

outpos_agent = velocity_agent.make_cfg()
outpos_agent.experiment_name += "_outpos"
register_mjlab_task(
    task_id=TASKS["velocity_outpos"],
    env_cfg=_apply_model_profile("velocity_outpos", velocity_outpos.make_cfg()),
    play_env_cfg=_apply_model_profile("velocity_outpos", velocity_outpos.make_cfg(play=True)),
    rl_cfg=outpos_agent,
    runner_cls=UniRexRunner,
)

register_mjlab_task(
    task_id=TASKS["ball_kick"],
    env_cfg=_apply_model_profile("ball_kick", ball_kick.make_cfg()),
    play_env_cfg=_apply_model_profile("ball_kick", ball_kick.make_cfg(play=True)),
    rl_cfg=ball_kick.make_agent_cfg(),
    runner_cls=UniRexRunner,
)
