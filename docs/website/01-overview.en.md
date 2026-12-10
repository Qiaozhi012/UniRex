# Overview

UniRex is a small bipedal dinosaur robot powered by 15 Unitree S288 servos. Its models, reinforcement learning tasks, baseline policies and onboard interfaces support research from simulation through deployment.

| Parameter | Candidate configuration |
|---|---|
| Actuators | 15 S288 servos |
| Simulation model mass | 772 g |
| Policy cycle | 20 ms |
| Baseline policy | 63 observations, 14 actions |
| Onboard computer | Radxa, model pending confirmation |

VelStand combines walking and fall recovery. The gamepad also supports sit and stand transitions, bending, and head and mouth control.

**Hero image, hardware video and official GitHub address pending.** The linked clip is from the UniRex simulation demonstrations. [Walking demonstration](../../UniRex_policy_videos/01_velocity.mp4)

```mermaid
flowchart LR
  R[Models and tasks] --> T[mjlab training]
  T --> W[Normalized ONNX policy]
  W --> A[Radxa runtime]
  A <--> S[S288 servos]
  I[I²C IMU] --> A
  G[Bluetooth gamepad] --> A
```
