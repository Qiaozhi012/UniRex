import unittest
from unittest.mock import patch

from scripts.unirex_gamepad import VelStandGamepad


def sample(**axes):
    return dict.fromkeys(("lx", "ly", "rx", "ry", "lt", "rt"), 0.0) | {"lb": False, "rb": False} | axes


class GamepadCommandTests(unittest.TestCase):
    def setUp(self):
        self.gamepad = VelStandGamepad(mode="idle")
        self.pressed = sample(lb=True, rb=True)
        self.released = sample()

    def poll(self, state, now):
        with patch.object(self.gamepad.reader, "poll", return_value=state), patch(
            "scripts.unirex_gamepad.time.monotonic", return_value=now,
        ):
            return self.gamepad.poll()

    def release(self, now):
        self.poll(self.released, now)
        self.poll(self.released, now + 0.3)

    def test_sticks_map_to_velocity_and_head_commands_and_return_to_zero(self):
        commands = self.poll(sample(lx=-1, ly=1, rx=1, ry=-1), 0)
        self.assertEqual((commands.vx, commands.vy, commands.wz), (0.21, 0, 0.7))
        self.assertEqual(commands.head, [0.0, -0.5, -0.7, 0.0])

        commands = self.poll(sample(lx=1, ly=-1), 0.05)
        self.assertEqual((commands.vx, commands.wz), (-0.28, -0.7))

        commands = self.poll(self.released, 0.1)
        self.assertEqual((commands.vx, commands.wz), (0, 0))
        self.assertEqual(commands.head, [0.0] * 4)

    def test_held_bumpers_at_connect_require_both_to_release(self):
        for now, state in (
            (0, self.pressed), (2, self.pressed), (3, sample(lb=True)), (4, sample(lb=True)),
            (5, self.pressed), (7, self.pressed),
        ):
            self.assertNotEqual(self.poll(state, now), "start")

        self.release(8)
        self.assertNotEqual(self.poll(self.pressed, 9), "start")
        self.assertNotEqual(self.poll(self.pressed, 9.1), "start")
        self.assertEqual(self.poll(self.pressed, 9.2), "start")
        self.assertNotEqual(self.poll(self.pressed, 12), "start")

    def test_partial_release_breaks_hold(self):
        self.release(0)
        self.poll(self.pressed, 1)
        self.poll(sample(lb=True), 1.8)
        self.assertNotEqual(self.poll(self.pressed, 1.9), "start")
        self.assertNotEqual(self.poll(self.pressed, 2.0), "start")
        self.assertEqual(self.poll(self.pressed, 2.1), "start")

    def test_reconnect_discards_previous_arming_and_hold(self):
        self.release(0)
        self.poll(self.pressed, 1)
        self.assertIsNone(self.poll(None, 1.5))
        self.assertNotEqual(self.poll(self.pressed, 2), "start")
        self.assertNotEqual(self.poll(self.pressed, 4), "start")

    def test_active_exit_requires_both_released_then_a_new_hold(self):
        self.gamepad = VelStandGamepad(mode="active")
        self.poll(self.pressed, 0)
        self.poll(self.pressed, 2)
        self.release(3)
        self.poll(self.pressed, 4)
        with self.assertRaises(KeyboardInterrupt):
            self.poll(self.pressed, 5.1)

    def test_lb_a_one_request_per_press_keeps_head_commands(self):
        self.gamepad = VelStandGamepad(mode="active")
        self.release(0)
        chord = sample(lb=True, a=True, ry=.4, rx=-.5)
        first = self.poll(chord, 1)
        self.assertTrue(first.sitstand_requested)
        self.assertFalse(first.ground_pick_requested)
        self.assertAlmostEqual(first.head[1], .2)
        self.assertAlmostEqual(first.head[2], .35)
        self.assertFalse(self.poll(chord, 2).sitstand_requested)
        self.poll(sample(lb=True), 3)
        self.assertTrue(self.poll(chord, 4).sitstand_requested)

    def test_lb_b_requests_ground_pick_once_per_press_and_keeps_rt(self):
        self.gamepad = VelStandGamepad(mode="active")
        chord = sample(lb=True, b=True, rt=0.6)
        self.release(0)
        self.assertFalse(self.poll(sample(b=True), 1).ground_pick_requested)
        commands = self.poll(chord, 1.02)
        self.assertTrue(commands.ground_pick_requested)
        self.assertEqual(commands.mouth, 0.6)
        self.assertFalse(self.poll(chord, 1.04).ground_pick_requested)
        self.poll(self.released, 1.06)
        self.assertFalse(self.poll(chord | {"rb": True}, 1.08).ground_pick_requested)

    def test_active_disconnect_stops(self):
        self.gamepad = VelStandGamepad(mode="active")
        with self.assertRaises(KeyboardInterrupt):
            self.poll(None, 0)

    def test_rt_only_maps_to_mouth_after_entry_chord_is_released(self):
        self.gamepad = VelStandGamepad(mode="active")
        self.assertIsNone(self.poll(self.pressed, 0).mouth)
        self.release(1)
        for value in (0.0, 0.3, 0.7, 1.0, 0.0):
            self.assertEqual(self.poll(sample(rt=value), 2).mouth, value)

    def test_triggers_do_not_switch_modes_and_rt_still_controls_mouth(self):
        self.release(0)
        triggers = sample(lt=1.0, rt=1.0)
        self.assertNotEqual(self.poll(triggers, 1), "start")
        self.assertNotEqual(self.poll(triggers, 3), "start")

        self.gamepad = VelStandGamepad(mode="active")
        self.release(4)
        self.assertEqual(self.poll(triggers, 5).mouth, 1.0)
        self.assertEqual(self.poll(triggers, 7).mouth, 1.0)


if __name__ == "__main__":
    unittest.main()
