import re
import unittest
from types import SimpleNamespace

import mujoco
import torch

from unirex_rl.robot.unirex_s288 import get_spec
from unirex_rl.tasks import mdp, velocity_outpos, velocity_train


class OutPosTests(unittest.TestCase):
    def test_walking_baseline(self):
        base, v2 = velocity_train.make_cfg(), velocity_outpos.make_cfg()
        for attr in ('actions', 'sim', 'curriculum', 'terminations', 'commands'):
            self.assertEqual(getattr(base, attr), getattr(v2, attr))
        self.assertEqual(base.scene.entities['robot'].articulation, v2.scene.entities['robot'].articulation)
        self.assertEqual(base.scene.entities['robot'].init_state, v2.scene.entities['robot'].init_state)
        self.assertEqual(base.rewards.keys(), v2.rewards.keys())
        for name in base.rewards:
            self.assertEqual(base.rewards[name].weight, v2.rewards[name].weight)
        self.assertEqual(base.rewards['servo_overspeed'], v2.rewards['servo_overspeed'])
        for group in ('actor', 'critic'):
            self.assertEqual(tuple(base.observations[group].terms), tuple(v2.observations[group].terms))
            self.assertEqual(v2.observations[group].terms['joint_vel'].delay_max_lag,
                             1 if group == 'actor' else 0)

    def test_output_mapping_speed_reset_limits_and_bias(self):
        model = get_spec().compile()
        names = [model.joint(i).name for i in range(model.njnt)
                 if model.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE]
        ids = [i for i, n in enumerate(names) if not n.startswith('passive_')]
        self.assertEqual(len(ids), 14)
        passive = [names.index(f'passive_{names[i]}_backlash') for i in ids]
        q = torch.zeros(2, len(names))
        data = SimpleNamespace(joint_pos=q, joint_vel=q.clone(), default_joint_pos=q.clone(),
                               encoder_bias=q.clone(), soft_joint_pos_limits=torch.zeros(*q.shape, 2))
        asset = SimpleNamespace(data=data, joint_names=names)
        asset.find_joints = lambda pattern: ([i for i, n in enumerate(names) if re.fullmatch(pattern, n)],
                                              [n for n in names if re.fullmatch(pattern, n)])
        env = SimpleNamespace(scene={'robot': asset}, step_dt=.02, common_step_counter=0)
        cfg = SimpleNamespace(name='robot', joint_ids=ids)
        mdp.reset_output_samples(env, slice(None), cfg)
        expected = torch.arange(1, 15).expand(2, -1) * .001
        q[:, passive] = expected
        data.encoder_bias[:, ids] = .005
        data.encoder_bias[:, passive] = .01
        env.common_step_counter += 1
        torch.testing.assert_close(mdp.output_position_rel(env, cfg, True), expected + .005)
        torch.testing.assert_close(mdp.output_position_rel(env, cfg), expected)
        torch.testing.assert_close(mdp.output_joint_pos_limits(env, cfg), expected.sum(dim=1))
        for _ in range(2):
            torch.testing.assert_close(mdp.sampled_output_velocity(env, cfg), expected / .02)
        data.joint_vel[:, passive] = 15.
        self.assertFalse(mdp.servo_joint_overspeed_l2(env).any())
        mdp.reset_output_samples(env, [0], cfg)
        velocity = mdp.sampled_output_velocity(env, cfg)
        self.assertFalse(velocity[0].any())
        torch.testing.assert_close(velocity[1], expected[1] / .02)
