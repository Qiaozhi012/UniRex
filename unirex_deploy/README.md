# UniRex Deploy

将本目录复制到 Radxa。Python 依赖单独安装，板端无需训练项目、PyTorch 或 CUDA。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/run_unirex_radxa.py
```

默认包为蒸馏的 VelStand 3999。`models/walk` 包含行走 4999，`models/standup` 包含单项起身 4999。当前机器的转子 q=0 标定随包提供，换机器人时按实际机械参考位置重新采集。内置 IMU 安装配置为 yaw +90°。

```bash
# 固定 HOME
.venv/bin/python scripts/run_unirex_radxa.py --home

# 行走
.venv/bin/python scripts/run_unirex_radxa.py --bundle scripts/models/walk --run

# VelStand 跌倒恢复
.venv/bin/python scripts/run_unirex_radxa.py --run --recovery-test

# 只验证 ONNX、动作顺序和配置
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check

# ID 9 单电机标零示例
BUNDLE=scripts/models/velstand
.venv/bin/python scripts/calibrate_unirex_s288.py \
  --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" \
  --port /dev/ttyACM0 --motor-id 9 --position-source rotor --capture-seconds 2
```

在 Radxa 安装 `systemd/unirex-gamepad.service` 后，开机进入空闲。连接后先松开 LB 和 RB 至少 0.25 秒，再按住两键约 0.15 秒进入 VelStand。退出时先松开两键，再按住两键 1 秒。断连也会触发退出，运行器在收尾时尝试发送零力矩和零增益。遥控服务使用常规 VelStand 运行检查。

左摇杆纵向控制前后速度（前进最高 0.21 m/s，后退最高 0.28 m/s），横向控制转向（±0.70 rad/s）。右摇杆纵向控制头部俯仰（±0.50 rad），横向控制头部偏航（±0.70 rad）。摇杆死区为 8%，回中后命令归零。

可在 Radxa 上读取摇杆和扳机输入，并模拟切换状态。

```bash
python3 scripts/diagnose_unirex_gamepad.py
```

安装并启用服务的命令如下。

```bash
sudo bash scripts/install_unirex_gamepad_service.sh
```

使用 bluetoothctl 配对、信任并连接手柄。默认按 Xbox Wireless Controller 名称识别。需要指定设备并自动重连时，在服务的 [Service] 配置中设置 Environment=UNIREX_GAMEPAD_ADDRESS=手柄蓝牙地址，然后重新加载并重启服务。

VelStand 中站稳后按 LB+A 坐下，松开后再按一次 LB+A 起立。坐站期间右摇杆控制头部俯仰和左右转动，站稳后自动回到 VelStand。起立 4 秒超时会直接交给 VelStand 恢复。

VelStand 中站稳后按 LB+B，执行一次约 4 秒的弯腰并自动回到 VelStand。VelStand 和弯腰过程中，RT 按下多少，嘴巴就开到标定行程的对应比例。松开 RT 对应闭嘴，按到底对应标定的张嘴位置。ID 0 的端点保存在 `~/.config/unirex/mouth_zero.json`。重新采集零位后需要重新标定张嘴端点。

```bash
# 使用前先退出 VelStand 并停止遥控服务
sudo systemctl stop unirex-gamepad.service

# 查看 ID 0 当前反馈并采集当前位置为 0°
.venv/bin/python scripts/control_unirex_mouth.py --capture-zero

# 移动嘴部舵机到相对零位的角度，范围限制在 ±5°，动作结束后卸力
.venv/bin/python scripts/control_unirex_mouth.py --angle-deg 2

# 再次查看 ID 0 位置和相对零位角度
.venv/bin/python scripts/control_unirex_mouth.py

# 恢复手柄服务
sudo systemctl start unirex-gamepad.service
```

### Walking v2 的 OutPos 观测标定

在同一台已完成 Rotor 标定的 UniRex 上，将待采集关节置于**板端模型坐标的 q=0 参考姿态**。这个零位与站立 HOME 有区别。OutPos 与 Rotor 按同一关节正方向换算，可逐轴用已知方向的小幅手动运动核对。以下命令使用零增益读取 OutPos，将 14 个输出零点加入现有 Rotor 标定的独立副本。可用 `--motor-id` 或 `--group` 分次完成。

```bash
python scripts/calibrate_unirex_s288.py --outpos-from-rotor scripts/models/walk/calibration.json --output unirex_outpos_calibration.json
```

训练目录导出的 `velocity_outpos_bundle` 可通过 `scripts/deploy_unirex_s288_real.py --bundle <目录> --check` 离线校验。实机运行时用 `--calibration unirex_outpos_calibration.json` 指定双零点标定，或使用已将该文件打包的部署包。目标转换、PD、跟随误差和 11 rad/s 速度保护使用原 Rotor 坐标。日志的 `qdot_outpos_policy_obs` 记录实际输入 Actor 的输出端差分速度。
