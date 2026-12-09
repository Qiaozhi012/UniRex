"""Walking v2 inherits the complete frozen Rotor walking recipe."""
from copy import deepcopy

from mjlab.managers.event_manager import EventTermCfg

from . import mdp, velocity_play, velocity_train


def make_cfg(play=False):
    cfg = (velocity_play if play else velocity_train).make_cfg()
    for group in ("actor", "critic"):
        terms = cfg.observations[group].terms
        terms["joint_pos"].func = mdp.output_position_rel
        terms["joint_vel"].func = mdp.sampled_output_velocity
    cfg.events["reset_output_samples"] = EventTermCfg(
        func=mdp.reset_output_samples, mode="reset",
        params=deepcopy(cfg.observations["actor"].terms["joint_vel"].params),
    )
    cfg.rewards["pose"].func = mdp.OutputVariablePosture
    cfg.rewards["dof_pos_limits"].func = mdp.output_joint_pos_limits
    for name in ("tail_swing_tracking", "leg_limit_proximity", "tail_limit_proximity"):
        cfg.rewards[name].params["output_side"] = True
    return cfg
