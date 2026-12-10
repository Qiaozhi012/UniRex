# 实机部署与验收 · Deployment and Acceptance

部署端使用带串口、I²C 接口的 Linux Radxa 主控，当前由 Python 和 CPU ONNX Runtime 推理。具体板型、系统镜像、S288 固件版本、改 ID 软件及编译烧录流程待 V1.0 硬件确认。训练工作站无需连接机器人。

1. 按安装手册准备 Python 环境并使用 `--check` 核对策略包。记录 ONNX、配置和权重哈希。
2. 按接线图核对电源、串口及 IMU。单个接入舵机确认 ID 和通信，再按关节表接入全机。
3. 固定机身，逐轴置于模型 q=0 参考，采集本机零位并核对轴向、反馈和限位。方向测试会驱动电机，须获得实机操作授权。随包示例标定用于离线检查。
4. 核对启动所用的策略包和标定，控制场地留出运动范围并由现场人员掌握断电方式。保持机身静止，等待 IMU 初始化。
5. 依次记录上电、静止、低速运动、停止、手柄断连及通信故障表现。使用 `journalctl -u unirex-gamepad.service -b` 查看服务日志，控制日志位于运行目录的 logs/unirex_s288/ 下。

Start with an offline bundle check, then confirm wiring, IDs and per-unit calibration on supported hardware. Perform direction tests only with the robot supported and with authorization. Use the gamepad instructions in the deployment module. Capture the exact policy bundle, controller settings and shutdown behavior during hardware acceptance.

| 检查项 / Check | 当前实现及边界 / Implementation and limits |
|---|---|
| 手柄停止 / Gamepad stop | 松开后长按 LB+RB 退出。断连触发退出，程序清理尝试发送零力矩和零增益。独立硬件急停待实机确认 |
| 通信 / Communications | 驱动请求串口反馈，检查包和反馈，并启用舵机命令超时位。具体固件超时与断连卸力时间待计量 |
| 限位 / Joint limits | 使用策略包限位及目标处理逻辑。14 轴 VelStand 默认反馈超速阈值为 11 rad/s |
| 姿态 / Attitude | 校验 IMU 新鲜度和数值。恢复策略会允许大倾角，VelStand 关闭机身角速度和跟随误差中止，恢复测试还放宽温度、推理耗时和恢复时限，应按模式验收 |
| 数值 / Numerical | 检查观测和动作维度及有限性，异常进入退出流程 |
| 频率 / Timing | 策略与命令循环目标均为 50 Hz，板端实际时延与超时需随固件和系统验证 |

[安装步骤](install.md) · [详细命令与手柄控制](../unirex_deploy/README.md) · [关节与标定来源](robot-model.md) · [电气资料](../hardware/electrical/README.md)
