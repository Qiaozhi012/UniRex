# RL Training

mjlab and MuJoCo support walking, standing up, VelStand and additional tasks. The candidate includes baseline weights. The official download endpoint is pending release. [Training guide](../../docs/training.md) · [Baseline checkpoints](../../unirex_rl/checkpoints/README.md)

```mermaid
flowchart LR
  M[MJCF and task configs] --> P[PPO and teacher distillation]
  P --> C[PT checkpoint]
  C --> V[MuJoCo replay]
  C --> E[ONNX export and parity check]
  E --> D[Offline deployment check]
```
