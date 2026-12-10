# 基准权重 · Baseline Checkpoints

[baseline.json](../baseline.json) 记录任务、路径、训练轮数、种子与 SHA-256。行走采用 Rotor 观测，起身用于跌倒恢复，VelStand 组合行走与恢复。下列文件可通过统一 CLI 默认加载。

| 任务 / Task | Checkpoint |
|---|---|
| velocity | [model_4999.pt](velocity/model_4999.pt) |
| standup | [model_4999.pt](standup/model_4999.pt) |
| velstand | [model_3999.pt](velstand/model_3999.pt) |

Use the matching task ID and model snapshot for externally supplied checkpoints. OutPos walking has a separate observation contract. The December 10 level-HOME experiments require their own model snapshot and checkpoint selection.
