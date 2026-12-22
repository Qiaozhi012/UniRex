# UniRex 实机控制手册

首次使用请先完成 [实机调试](../docs/radxa-bringup.zh-CN.md)。以下命令使用本机已标定的 VelStand 策略包。更换机器人后须重新采集零位并验证方向。

## 准备控制环境

每次登录 Radxa 后执行以下命令。

```bash
cd ~/Unirex/unirex_deploy
source .venv/bin/activate
export BUNDLE="$PWD/scripts/models/velstand"
```

> [!WARNING]
> 只允许运行一个控制程序。使用前台命令或重新标定前，先支撑机身，退出运动控制。若已安装手柄服务，执行 `sudo systemctl stop unirex-gamepad.service`。测试期间保持防跌保护，确保能立即切断舵机电源。

## 验证配置与站姿

先检查策略、关节顺序和标定文件。

```bash
python scripts/deploy_unirex_s288_real.py --bundle "$BUNDLE" --check
python scripts/stand_unirex_s288.py --config "$BUNDLE/robot_config.json" --calibration "$BUNDLE/calibration.json" --check
```

检查通过后，执行以下命令驱动关节进入 HOME。确认姿态与[站姿验证步骤](../docs/radxa-bringup.zh-CN.md#home)一致。支撑机身，按 Ctrl+C 退出后再选择控制方式。

```bash
python scripts/run_unirex_radxa.py --bundle "$BUNDLE" --home
```

## 键盘控制

```bash
python scripts/run_unirex_radxa.py --bundle "$BUNDLE" --run
```

| 按键 | 功能 |
|---|---|
| W / S | 增大或减小前向速度，每次 0.1 m/s，范围 ±0.4 m/s |
| A / D | 向左或向右调整转向角速度，每次 0.1 rad/s，范围 ±1 rad/s |
| X 或空格 | 将速度指令归零，保持策略运行 |
| Ctrl+C | 退出控制程序 |

## 手柄控制

已完成配置？直接查看[使用手册与手柄按键速查](../docs/user-guide.zh-CN.md)。

按[手柄配对与测试步骤](../docs/radxa-bringup.zh-CN.md#gamepad)连接设备。先运行输入诊断，确认按键和摇杆映射正确，按 Ctrl+C 退出。

```bash
python scripts/diagnose_unirex_gamepad.py
```

启动前台控制程序，等待手柄指令。

```bash
python scripts/unirex_gamepad_supervisor.py
```

| 操作 | 功能 |
|---|---|
| 待机时松开 LB 和 RB 至少 0.25 秒，再同时按住约 0.15 秒 | 进入 VelStand |
| 运行时松开 LB 和 RB，再同时按住 1 秒 | 退出运动控制，返回待机 |
| 左摇杆纵向 | 前进最高 0.21 m/s，后退最高 0.28 m/s |
| 左摇杆横向 | 转向，范围 ±0.70 rad/s |
| 右摇杆纵向 / 横向 | 头部俯仰 ±0.50 rad / 偏航 ±0.70 rad |
| 站稳后按 LB+A | 坐下，松开后再次按下起立 |
| 站稳后按 LB+B | 执行一次约 4 秒的弯腰动作，随后返回 VelStand |
| RT | 在嘴部两端点均已标定时，按压深度控制开度 |

摇杆死区为 8%，回中后指令归零。手柄断连会触发退出，程序尝试将力矩和增益归零。退出前请支撑机身。

### 开机启动

退出前台程序后，可安装手柄服务。服务启动后进入待机状态。

```bash
sudo bash scripts/install_unirex_gamepad_service.sh
systemctl status unirex-gamepad.service --no-pager
journalctl -fu unirex-gamepad.service
```

## 维护与标定

### 单关节重新标定

以左踝 ID 9 为例。停止控制程序并备份标定文件，将关节置于[机械零位](../docs/hardware.md#servo-ids)，采集期间保持静止。

```bash
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" --port /dev/ttyACM0 --motor-id 9 --position-source rotor --capture-seconds 2
```

重新检查关节方向及 HOME 站姿。

### 嘴部零位

停止控制程序，将嘴部置于闭合参考位置。先读取 ID 0 的反馈，确认位置后再采集零位。

```bash
python scripts/control_unirex_mouth.py
python scripts/control_unirex_mouth.py --capture-zero
```

端点文件位于 `~/.config/unirex/mouth_zero.json`。重新采集零位后需重新标定张嘴端点。仅采集闭合位置无法确定 RT 的完整行程。

### 输出端位置标定（OutPos）

在同一台已完成 Rotor 标定的 UniRex 上，将待采集关节置于**板端模型坐标的 q=0 参考姿态**。请勿在 HOME 站姿下采集零位。OutPos 与 Rotor 按同一关节正方向换算，可逐轴用已知方向的小幅手动运动核对。以下命令使用零增益读取 OutPos，将 14 个输出零点加入现有 Rotor 标定的独立副本。可用 `--motor-id` 或 `--group` 分次完成。

```bash
python scripts/calibrate_unirex_s288.py --outpos-from-rotor "$BUNDLE/calibration.json" --output unirex_outpos_calibration.json
```

训练目录导出的 `velocity_outpos_bundle` 可通过 `scripts/deploy_unirex_s288_real.py --bundle <目录> --check` 离线校验。实机运行时用 `--calibration unirex_outpos_calibration.json` 指定双零点标定，或使用已将该文件打包的部署包。目标转换、PD、跟随误差和 11 rad/s 速度保护使用原 Rotor 坐标。日志的 `qdot_outpos_policy_obs` 记录实际输入 Actor 的输出端差分速度。
