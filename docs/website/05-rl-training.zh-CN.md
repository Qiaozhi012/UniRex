# 强化学习训练

mjlab 和 MuJoCo 提供行走、跌倒起身、VelStand 及其他任务。可下载入口待正式发布，候选仓库已附基准权重。 [训练手册](../../docs/training.md) · [基准权重](../../unirex_rl/checkpoints/README.md)

```mermaid
flowchart LR
  M[MJCF 和任务配置] --> P[PPO 与教师蒸馏]
  P --> C[PT 检查点]
  C --> V[MuJoCo 回放]
  C --> E[ONNX 导出与数值对照]
  E --> D[板端离线校验]
```
