# UniRex user guide

[简体中文](user-guide.zh-CN.md) · [Pairing and input test](radxa-bringup.zh-CN.md#gamepad) · [Automatic startup](radxa-bringup.zh-CN.md#autostart) · [Keyboard controls](../unirex_deploy/README.md#键盘控制)

This guide covers the VelStand controller shipped in this repository and an Xbox-style gamepad. Before the first walk, [calibrate the joints](radxa-bringup.zh-CN.md#zero), [verify HOME](radxa-bringup.zh-CN.md#home) and test the controller inputs.

> [!WARNING]
> **Stopping and releasing torque are separate actions.** Centering the left stick stops walking commands while the joints remain under control. The robot may collapse on exit or disconnection. Use fall protection and keep the servo power cutoff within reach.

## First walk

1. Support the robot upright on a level, nonslip floor. Power it on, turn on the controller and center both sticks. Keep the body still. Wait for the startup service to reconnect. If the service is not installed, use the [foreground controller](../unirex_deploy/README.md#手柄控制). Run only one controller at a time.
2. Release both shoulder buttons for at least 0.25 seconds. Hold **LB + RB** together for about 0.2 seconds and release. Wait for a stable stance before gradually reducing support.
3. Push the left stick forward gently. Release it after a step or two. Once the robot stops, try turning in place.
4. To exit, center the sticks and support the body. Release both bumpers for at least 0.25 seconds, then hold **LB + RB** for a full second. Keep supporting the robot after torque is released. The service returns to idle.
5. To walk again, repeat step 2. To shut down, run `sudo poweroff` on the Radxa and wait for shutdown before disconnecting power.

## Controls

| Control | Action |
|---|---|
| LB + RB in idle | Hold for at least 0.15 seconds to start VelStand, then release |
| Left stick up / down | Walk forward or backward, up to 0.21 m/s forward or 0.28 m/s backward |
| Left stick left / right | Turn left or right. Push diagonally to turn while walking |
| Center the left stick | Stop walking and turning while maintaining control |
| Right stick up / down | Tilt the head |
| Right stick left / right | Turn the head independently of the body |
| RT | Squeeze to open the mouth proportionally. Release to close |
| LB + A | Sit, release both buttons, then press again to stand |
| LB + B | Perform one bend lasting about four seconds, then return to VelStand |
| LB + RB while active | Support the body and hold for one second to release torque |

Center the sticks and wait for a stable stance before starting a posture action. Release both bumpers for at least 0.25 seconds after startup. Use one combination at a time. Wait for the robot to rise before walking. Leave room for the head to move during a bend. Head commands are temporarily ignored during that action.

The [bundled controller](../unirex_deploy/scripts/unirex_gamepad.py) does not bind LT to independent tail control or RB + A/B/X to expressions.

## Troubleshooting

- **No response**. Release the bumpers and retry. Look for `Gamepad connected` in the [service logs](radxa-bringup.zh-CN.md#autostart). The sticks have an 8% center dead zone.
- **Mouth stays closed**. Check for `ID 0 mouth control unavailable`. RT requires valid open and closed endpoints. See [mouth calibration](../unirex_deploy/README.md#嘴部零位).
- **Disconnect or fall**. Center the sticks and maintain fall protection. On input loss, the program attempts to exit and release torque. Recovery can move the joints after a fall. Keep hands clear and cut servo power if needed. Inspect the robot before restarting.
