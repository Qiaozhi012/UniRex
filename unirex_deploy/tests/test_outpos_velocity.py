import unittest

import numpy as np

from scripts.policy_qdot_delay import OutputVelocity, PolicyQdotDelay


class OutputVelocityTest(unittest.TestCase):
    def test_wrap_duplicate_frame_and_actor_delay(self):
        velocity, delay = OutputVelocity(), PolicyQdotDelay(1)
        q = [np.pi - .01, 0.]
        stamp = [1., 1.]
        np.testing.assert_allclose(delay.sample(velocity.sample(q, stamp), stamp)[0], [0., 0.])
        q = [-np.pi + .01, .02]
        stamp = [1.02, 1.01]
        np.testing.assert_allclose(delay.sample(velocity.sample(q, stamp), stamp)[0], [0., 0.])
        # Same second-axis frame retains its previous valid derivative.
        stamp = [1.04, 1.01]
        current = velocity.sample([-np.pi + .05, .02], stamp)
        np.testing.assert_allclose(current, [2., 2.])
        np.testing.assert_allclose(delay.sample(current, stamp)[0], [1., 2.])
