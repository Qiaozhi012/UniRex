# UniRex

**An Open-Source Bipedal Dinosaur Robot Powered by 15 Unitree S288 Servos**

[简体中文](README_CN.md)

UniRex is a small bipedal robot designed for reproducible locomotion research. Each leg has five active joints. Four policy-controlled joints articulate the head, neck and tail. The mouth uses a separate calibrated servo channel.

The software connects MuJoCo and mjlab training to normalized ONNX policy execution on Radxa. The repository provides the simulation model, training tasks, baseline checkpoints, board-side servo and IMU interfaces, and calibration tools.

| Parameter | Candidate configuration |
|---|---|
| Actuators | 15 Unitree S288 servos, including the mouth |
| Baseline simulation mass | 772 g |
| Physics step / policy rate | 5 ms / 50 Hz |
| Baseline policy | 63 observations, 14 actions |
| Onboard interfaces | S288 serial bus, LSM6DSV16X over I²C, optional Bluetooth gamepad |
| Physical dimensions and electrical ratings | Pending hardware confirmation |

VelStand combines velocity tracking and fall recovery. The gamepad controller also provides sit and stand transitions, a bending motion, head commands and mouth control. The clips below show simulation. Hardware acceptance and final policy selection are tracked for V1.0.

[Walking](UniRex_policy_videos/01_velocity.mp4) · [Standing up](UniRex_policy_videos/02_standup.mp4) · [Fall recovery](UniRex_policy_videos/03_velstand.mp4) · [Sitting and standing](UniRex_policy_videos/04_sitstand.mp4) · [Bending](UniRex_policy_videos/05_ground_pick.mp4)

| Start here | Resources |
|---|---|
| Build and operate | [Quick start](docs/quick-start.md) · [Installation](docs/install.en.md) · [Hardware and BOM](hardware/README.md) · [Assembly](assembly/README.md) · [Deployment](docs/deployment.md) |
| Train and evaluate | [Training](docs/training.md) · [Checkpoints](unirex_rl/checkpoints/README.md) · [Simulation validation](sim2sim/README.md) |
| Develop | [Joint mapping](docs/robot-model.md) · [Developer guide](docs/developer-guide.md) · [Contributing](CONTRIBUTING.md) |

This branch is the V1.0 release candidate. Final CAD and part-level BOM, validated wiring, firmware instructions and the release hardware acceptance record are pending. Current terms and attribution are documented per module. Cite the project and the revision used. [Third-party notices](THIRD_PARTY_NOTICES.md) · [Citation](CITATION.cff) · [Release checklist](RELEASE_CHECKLIST.md)
