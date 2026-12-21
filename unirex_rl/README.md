# UniRex 仿真与训练

按[工作站安装步骤](../docs/install.md#workstation)配置环境。以下命令均在 `unirex_rl/` 目录执行。使用随附权重回放时无需重新训练。

## 回放预训练策略

```bash
uv run unirex play velstand --viewer viser
```

在浏览器中打开终端显示的地址。将 `velstand` 替换为 `velocity` 或 `standup` 可分别测试行走和起身。使用本地图形窗口时指定 `--viewer native`。

## 任务与检查点

| 任务 | 并行环境 | 轮数 | 随附检查点 |
|---|---:|---:|---|
| velocity | 2048 | 5000 | model_4999.pt |
| standup | 2048 | 5000 | model_4999.pt |
| velstand | 2048 | 4000 | model_3999.pt |

[baseline.json](baseline.json) 记录随附检查点的哈希值。VelStand 使用 63 维观测，以 50 Hz 输出 14 个关节目标。默认速度跟踪任务采用转子侧反馈，背隙总行程为 4°。各任务配置见 [tasks](src/unirex_rl/tasks/)。

## 训练

首次运行可先验证环境。

```bash
uv run unirex train velocity --num-envs 64 --iterations 5
```

根据目标选择训练命令。各次运行的配置、模型和检查点保存在 `runs/` 下。

```bash
uv run unirex train velocity
uv run unirex train standup
uv run unirex train velstand
```

VelStand 默认使用随附的速度跟踪和起身教师。若要蒸馏新训练的策略，请将以下两个路径替换为实际检查点。蒸馏从速度跟踪教师的 actor、critic、归一化器和 PPO 优化器状态开始。

```bash
uv run unirex train velstand --velocity-teacher runs/velocity_example/model_4999.pt --standup-teacher runs/standup_example/model_4999.pt
```

## 回放与导出自定义策略

将 `checkpoint` 替换为实际文件路径，选择尚未创建的导出目录。命令中的任务名须与检查点一致。

```bash
checkpoint=runs/velstand_example/model_3999.pt
uv run unirex play velstand --checkpoint "$checkpoint" --viewer viser
uv run unirex export velstand --checkpoint "$checkpoint" --output ./exported_velstand
```

导出随附的 VelStand 时可省略 `--checkpoint`。导出器将观测归一化写入 ONNX，并比对 ONNX 与 PyTorch 的推理结果。导出目录包含 `policy.onnx`、`manifest.json` 和 `robot_config.json`。可用 `--calibration` 附加目标设备的标定文件。部署前请按[实机指南](../docs/radxa-bringup.zh-CN.md)核对关节零位和方向。

## 扩展任务

`ground_pick`、`sitstand` 和 `ball_kick` 分别用于弯腰拾取、坐站和踢球。回放或导出这些任务时需通过 `--checkpoint` 指定对应权重。

[Microduck 情绪动作回放](MICRODUCK_EMOTIONS.md)介绍了如何在 MuJoCo 中回放关键帧并输出带音频的视频及关节数据。

### 输出端位置反馈（OutPos）

`velocity_outpos` 使用 50 Hz 输出端位置和差分速度。Actor 的速度观测延迟一个控制周期，Critic 使用当前采样。复位时清零该环境的速度历史。姿态与限位奖励评价输出端，动作和电机超速仍使用 Rotor 坐标。

```bash
uv run --locked unirex train velocity_outpos --num-envs 2048 --iterations 5000
```

结果写入 `runs/velocity_outpos_<时间戳>/`。将下列路径换为本次训练目录。

```bash
run_dir='runs/velocity_outpos_<时间戳>'
uv run --locked unirex play velocity_outpos --checkpoint "$run_dir/model_4999.pt"
uv run --locked unirex export velocity_outpos --checkpoint "$run_dir/model_4999.pt"
```

导出器会验证 ONNX 与带归一化器的 PyTorch 策略的数值一致性。实机使用同时含 Rotor 和 OutPos 零点的标定文件，导出时可用 `--calibration` 打包。
