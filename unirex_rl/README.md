# UniRex RL

新训练默认使用 2026-12-04 真机 Walking 验证的 772 g MJCF 和 S288 U1 + M6 执行器参数。Walking、StandUp 和 GroundPick 共用转子侧反馈。12 个被动铰链的 Backlash 区间按关节方向平移 2°，各区间仍有 4° 总行程，头部左右转和尾部舵机保持原区间。62.8 g 的头部板卡沿前后方向随机移动，范围向后 1 cm 至向前 2 cm。各任务保留自己的接触配置。观测为 63D，动作 14D，策略以 50 Hz 运行。

| 任务 | 并行环境 | 轮数 | 随附检查点 |
|---|---:|---:|---|
| velocity | 2048 | 5000 | model_4999.pt |
| standup | 2048 | 5000 | model_4999.pt |
| velstand | 2048 | 4000 | model_3999.pt |

[baseline.json](baseline.json) 保存随附历史检查点的哈希。VelStand 默认使用随附的行走、起身教师，并以行走教师的 actor、critic、归一化器和 PPO 优化器作为初始状态。可用 `--velocity-teacher` 和 `--standup-teacher` 显式选择新训练好的教师。

```bash
uv sync --locked
uv run unirex train velocity --num-envs 64 --iterations 5
uv run unirex train standup --num-envs 64 --iterations 5
uv run unirex train ground_pick --num-envs 64 --iterations 5
uv run unirex train velstand --num-envs 64 --iterations 5

uv run unirex train velocity
uv run unirex train standup
uv run unirex train ground_pick
uv run unirex train velstand

uv run unirex play velstand
uv run unirex play velocity --checkpoint /path/to/model_4999.pt --viewer viser
uv run unirex export velstand --output ./exported_velstand \
  --calibration ../unirex_deploy/scripts/models/velstand/calibration.json
```

训练在 `runs/` 下保存每次运行的环境配置、PPO 参数、冻结模型和教师。ONNX 使用 mjlab 的标准导出接口内置观测归一化，并在导出时对照 PyTorch 推理。代码是从已验证任务的完整配置和执行路径提取的，训练与推理参数可在 `src/unirex_rl/tasks/` 中查阅。

### Microduck 情绪动作

使用随附 VelStand 权重在 MuJoCo 连续回放官方关键帧，并输出带原声视频、关节状态和安全统计。运行命令、坐标换算和特殊动作支持范围见 [Microduck 情绪动作回放](MICRODUCK_EMOTIONS.md)。

### Walking v2（OutPos）

`velocity_outpos` 使用 50 Hz 输出端位置和差分速度。Actor 延用 Walking 一拍速度延迟，Critic 使用当前采样。复位时清零该环境的速度历史。姿态与限位奖励评价输出端，动作和电机超速仍使用 Rotor 坐标。两个 Walking 任务可分别训练、回放、导出。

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
