# 强化学习训练 · RL Training

候选基线使用 Python 3.12、PyTorch 2.9.1、mjlab 1.3.0、MuJoCo 3.10.0 和 Warp 1.12.0。Linux 训练工作站应具备 NVIDIA GPU 和与锁定 wheel 匹配的驱动。Linux aarch64 的 PyTorch 使用 CUDA 12.9 索引。CUDA 版本以 `torch.version.cuda` 为准。已查看的开发工作站配置为 RTX 4090 24 GB。4096 环境实验的成本随任务、驱动和训练阶段变化，V1.0 完整训练耗时和硬件下限待统一测量。

| 任务 | 训练目标与奖励重点 | 权重 |
|---|---|---|
| velocity | 平移及转向速度跟踪、步态接触、姿态及关节约束 | 基准 PT |
| velocity_outpos | Walking 的输出端观测变体 | 需独立训练 |
| standup | 倒地恢复及站稳、机身高度和直立姿态 | 基准 PT |
| velstand | 行走和起身教师蒸馏，加 PPO 训练 | 基准 PT |
| sitstand | 坐下及起立，带头部指令 | 随附部署 ONNX |
| ground_pick | 按相位弯腰、回站 | 随附部署 ONNX |
| ball_kick | 仿真右脚踢球 | 需独立训练 |

VelStand Actor 按顺序读取角速度 3、投影重力 3、相对 HOME 关节角 14、关节速度 14、上拍动作 14、速度指令 3、头部指令 3、机身指令 6、尾部相位 2，共 63 维。Critic 额外观测以任务配置为准。策略每 20 ms 输出 14 个关节位置动作，物理步长 5 ms。训练配置包含任务相关接触参数、扰动和背隙，默认基线包含头部板卡位置随机化。奖励权重、观测噪声与域随机化事件见相应任务文件。

Training, replay and export share the CLI below. The baseline table lists available weights. Policy replay and export select a model snapshot beside the supplied checkpoint when one exists. For resumed VelStand experiments, preserve the matching teachers and model snapshot.

```bash
cd unirex_rl
uv sync --locked --python 3.12
uv run --locked unirex train velocity --num-envs 64 --iterations 5
uv run --locked unirex play velstand --viewer viser
uv run --locked unirex export velstand --device cpu --output ./velstand_bundle
```

Use `--checkpoint` with replay or export to select another trusted checkpoint. During training it selects a resume checkpoint. `--velocity-teacher` and `--standup-teacher` specify VelStand teachers. Export stores the policy, manifest, configuration and optional calibration after a numerical check. The repository includes MuJoCo validation and ONNX parity, with closed-loop evaluation in a second physics engine pending.

[训练命令及模型配置](../unirex_rl/README.md) · [任务配置及奖励](../unirex_rl/src/unirex_rl/tasks) · [基准权重](../unirex_rl/checkpoints/README.md) · [策略验证](../sim2sim/README.md)
