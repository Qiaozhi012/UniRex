<h1 align="center">UniRex</h1>

<p align="center"><strong>Bipedal Dinosaur Robot</strong></p>
<p align="center"><a href="README.md">简体中文</a> · <a href="docs/hardware.md">Parts list</a> · <a href="https://qiaozhi012.github.io/UniRex-Assembly-Lab/">3D Assembly Lab</a> · <a href="docs/assembly.md">Assembly</a> · <a href="docs/radxa-bringup.zh-CN.md">Robot commissioning</a> · <a href="docs/user-guide.en.md">User guide</a> · <a href="unirex_rl/README.md">Simulation and training</a></p>

## Introduction

UniRex is an open-source bipedal dinosaur robot built with Unitree S288 servos. It uses 15 S288 servos as joint actuators, combining bio-inspired mechanical design with reinforcement learning-based motion control to explore the locomotion capabilities and development potential of small legged robots.

Designed for easy replication, flexible development, and open collaboration, UniRex provides a complete development workflow covering mechanical design, hardware assembly, robot modeling, simulation training, and real-world deployment. Developers can build their own robots using the open-source resources, deploy pretrained motion policies, or explore mechanical improvements, motion control algorithms, and robotic applications.

By providing open hardware and software designs alongside a complete development toolchain, UniRex aims to lower the barrier to developing legged robots and offer robotics enthusiasts, researchers, students, and developers an engaging, experimental, and extensible robotics platform.

## Quick start

| Goal | Start here | Outcome |
|---|---|---|
| Prepare the hardware | [Parts list and model files](docs/hardware.md) | Identify the components and servo IDs |
| Assemble the robot | [Assembly guide](docs/assembly.md) | Mechanical assembly and wiring |
| Commission the robot | [Commissioning guide](docs/radxa-bringup.zh-CN.md) | Calibrate the joints, verify the standing pose, and test the controller |
| Operate the robot | [User guide](docs/user-guide.en.md) | Learn gamepad controls, walking, posture actions and shutdown |
| Run a simulation | [Workstation setup](docs/install.md#workstation) | Replay the pretrained walking and recovery policy |

The detailed guides are in Simplified Chinese.

## Hardware and models

Each leg has five actuated joints. Three servos drive the head and neck, one drives the tail, and one drives the jaw. Before assembly, use the [Unitree servo setup tool](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start) to assign the [servo IDs](docs/hardware.md#servo-ids).

| Resource | Use |
|---|---|
| [Assembly files](unirex_model/solidworks/UniRex-SLDPRT.zip) | Download the original SolidWorks file (SLDPRT) |
| [3D printing parts](unirex_model/printing/UniRex-print-parts.zip) | 31 individual STEP files. Print two copies of each part marked `-x2`. |

## Robot assembly

Follow the [assembly guide](docs/assembly.md) for mechanical assembly and wiring. Open [3D Assembly Lab](https://qiaozhi012.github.io/UniRex-Assembly-Lab/) to rotate the model, inspect exploded views and play assembly sequences.

[![UniRex 3D Assembly Lab](docs/images/assembly-lab.jpg)](https://qiaozhi012.github.io/UniRex-Assembly-Lab/)

## Robot commissioning

The onboard computer runs the exported ONNX policy without a training environment.

1. [Flash the OS](docs/radxa-bringup.zh-CN.md#os), connect the USB interface and IMU, and install the deployment software.
2. [Check communication](docs/radxa-bringup.zh-CN.md#comm) with the IMU and all 15 servos.
3. [Calibrate each joint group](docs/radxa-bringup.zh-CN.md#zero), check the direction of each joint, and verify the HOME pose.
4. [Pair the controller](docs/radxa-bringup.zh-CN.md#gamepad) and test its inputs before walking with fall protection.
5. After the walking test, [enable startup and controller reconnection](docs/radxa-bringup.zh-CN.md#autostart).

> [!WARNING]
> Calibrate each robot individually. Support the chassis, allow clearance for joint movement, and keep the servo power cutoff within reach.

The [deployment reference](unirex_deploy/README.md) covers keyboard controls, controller shortcuts, sitting, bending down, and service management.

## Simulation and training

On a Linux workstation with Git, uv, and an NVIDIA driver installed, run the following commands to replay VelStand. No robot connection is required.

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
uv run unirex play velstand --viewer viser
```

Open the URL printed in the terminal. See the [training guide](unirex_rl/README.md) for velocity tracking, stand-up recovery, policy distillation, and ONNX export.

## Licenses

[Training module](unirex_rl/LICENSE) · [Deployment module](unirex_deploy/LICENSE)
