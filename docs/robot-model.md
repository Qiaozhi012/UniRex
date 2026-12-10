# 机器人模型与关节接口 · Robot Model and Joint Interfaces

[ROS 描述](../microrex-5deg-2/microrex-5deg-2)用于结构可视化。[强化学习模型](../unirex_rl/src/unirex_rl/robot)包含运行时 MJCF、被动背隙铰链、尾部联动、碰撞网格和惯量。训练入口通过 joint_profile.json 设置关节范围和 HOME。采用训练快照时，优先使用该快照随附的配置。

The table below pairs the nominal training MJCF axes with the shipped VelStand bundle and its development-unit calibration. Axes are local joint coordinates. Indices are zero-based policy columns, excluding passive joints. Rotor offsets are sample encoder readings at the model reference pose in radians. Each physical build requires its own calibration.

## 15 轴对照表 · 15-servo mapping

训练与板端 HOME、限位和偏移均为 rad。速度列为板端反馈阈值（rad/s），并非额定转速。力矩列为包内限制（N·m），训练模型另用 0.572 N·m。Kp 和 Kd 使用 SDK 单位。嘴部独立控制采用端点标定，部分字段须在定版硬件上确认。

| Joint | Index | ID | Local axis | Motor sign | Rotor zero | Training HOME | Board HOME | Board limits | Speed | Torque | SDK Kp | SDK Kd |
|---|---:|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| mouth_pitch | — | 0 | TBD | 按端点 / endpoints | 本机采集 / per unit | — | 闭合 / closed | 按本机端点 | 2.094¹ | TBD | raw 15 | raw 0 |
| neck_pitch | 0 | 3 | `0 0 -1` | +1 | 4.274930 | -0.139626 | -0.104720 | [-0.619402, 2.783990] | 11 | 0.6 | 15/1280000 | 0 |
| head_pitch | 1 | 2 | `1 0 0` | -1 | 1.639213 | 0.191986 | 0.157080 | [-0.778226, 0.792570] | 11 | 0.6 | 15/1280000 | 0 |
| head_yaw | 2 | 1 | `0.172384 -3.15604e-09 0.98503` | +1 | 4.614977 | 0.000000 | 0.000000 | [-1.570796, 1.570796] | 11 | 0.6 | 15/1280000 | 0 |
| left_hip_yaw | 3 | 5 | `0 -4.89981e-12 1` | +1 | 2.432309 | 0.000000 | 0.000000 | [-0.436332, 0.523599] | 11 | 0.6 | 15/1280000 | 0 |
| left_hip_roll | 4 | 6 | `0 -9.7964e-12 1` | +1 | 0.859685 | -0.000006 | -0.087266 | [-0.383972, 0.383972] | 11 | 0.6 | 15/1280000 | 0 |
| left_hip_pitch | 5 | 7 | `0 0 1` | +1 | 1.552013 | -0.523599 | -0.523599 | [-2.079903, 2.108887] | 11 | 0.6 | 15/1280000 | 0 |
| left_knee | 6 | 8 | `0 0 1` | +1 | 1.809782 | -1.047198 | -1.047198 | [-2.079903, 0.014492] | 11 | 0.6 | 15/1280000 | 0 |
| left_ankle | 7 | 9 | `0 0 1` | +1 | 5.997157 | -0.541052 | -0.575959 | [-1.082103, 1.012292] | 11 | 0.6 | 15/1280000 | 0 |
| right_hip_yaw | 8 | 10 | `0 -4.89979e-12 1` | +1 | 2.628227 | 0.000000 | 0.000000 | [-0.523599, 0.436332] | 11 | 0.6 | 15/1280000 | 0 |
| right_hip_roll | 9 | 11 | `0 9.7964e-12 1` | +1 | 5.608608 | -0.000005 | 0.087266 | [-0.383972, 0.383972] | 11 | 0.6 | 15/1280000 | 0 |
| right_hip_pitch | 10 | 12 | `0 -3.67321e-06 1` | +1 | 5.335892 | 0.523599 | 0.523599 | [-2.108887, 2.079903] | 11 | 0.6 | 15/1280000 | 0 |
| right_knee | 11 | 13 | `0 3.67321e-06 -1` | +1 | 4.522001 | 1.047198 | 1.047198 | [-0.014492, 2.079903] | 11 | 0.6 | 15/1280000 | 0 |
| right_ankle | 12 | 14 | `3.67321e-06 0 1` | +1 | 1.749740 | 0.541052 | 0.575959 | [-1.012291, 1.082104] | 11 | 0.6 | 15/1280000 | 0 |
| tail_yaw | 13 | 4 | `1 0 0` | -1 | 3.371778 | -0.013718 | -0.013718 | [-0.523599, 0.523599] | 11 | 0.6 | 15/1280000 | 0 |

¹ 嘴部数值为目标速率限制 120°/s，单位换算后约 2.094 rad/s。表内小数经舍入，配置文件保存完整精度。

训练目标使用 HOME 加动作增量，基准 Action Scale 取 1.0。VelStand 通过 deployment_coordinate_shift_rad 将训练 HOME 和限位转换到板端坐标。关节角根据本机零位与方向换算。Rotor 与 OutPos 行走的反馈源不同，OutPos 速度差分在 50 Hz 更新，Actor 使用一拍延迟。使用 OutPos 包需同时标定 Rotor 和 OutPos 零点。嘴部不占用策略列。

The serial SDK is configured for 6 Mbaud, 8N1 and uses packet feedback with CRC and motor IDs. The training actuator combines S288 U1 with M6 friction fitting, a 288.35 reduction ratio, a 0.572 N·m modeled output limit and 15–30 ms modeled delay. These values describe the simulation, while position and feedback limits come from the deployment bundle and driver.

[MJCF 和拟合参数](../unirex_rl/src/unirex_rl/robot/unirex) · [VelStand 配置和标定样例](../unirex_deploy/scripts/models/velstand) · [控制和通信驱动](../unirex_deploy/robot_control/arm)
