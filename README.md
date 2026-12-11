<h1 align="center">UniRex</h1>

<p align="center"><strong>A Bipedal Dinosaur Robot</strong><br>
Powered by 15 Unitree S288 servos</p>

<p align="center"><a href="README_CN.md">简体中文</a></p>

<!-- Main visual: insert an approved photograph of the complete robot here. -->

## Overview

UniRex is an open-source bipedal dinosaur robot built around 15 Unitree S288 servos. It combines bio-inspired mechanical design with reinforcement learning for motion control to explore what small legged robots can do and how they can be developed further.

Designed to be easy to reproduce, adapt and share, UniRex provides a complete workflow from mechanical design, hardware assembly and robot modeling to training in simulation and deployment on the physical robot. Developers can use the open-source resources to build their own robot and deploy pretrained motion policies. They can also modify the mechanical design, research new motion control algorithms and develop their own robotic applications.

By sharing the complete hardware and software designs and development toolchain, UniRex aims to make legged robotics easier to get started with. It gives hobbyists, researchers, students and developers a platform to experiment with, extend and enjoy.

## Documentation

| Module | Start here |
| --- | --- |
| [Overview](#overview) | Project scope and the control workflow. |
| [Mechanical Design](docs/hardware.md) | Component list, servo IDs and mounting references. |
| [Assembly and Setup](docs/install.md) | Workstation and Radxa setup, calibration and initial checks. |
| [Robot Description](microrex-5deg-2/microrex-5deg-2) | ROS URDF, link meshes and visualization configuration. |
| [RL Training](unirex_rl/README.md) | Training tasks, checkpoints, replay and ONNX export. |
| [Deployment](unirex_deploy/README.md) | Policy bundles, offline checks and gamepad controls. |
| [Developer Guide](unirex_rl/src/unirex_rl/tasks) | Task configurations and reward implementations. |

## Quick start

From the repository root on a Linux workstation, follow the [installation guide](docs/install.md#训练工作站) to prepare the environment, then replay the included VelStand policy in MuJoCo.

```bash
cd unirex_rl
uv sync --locked --python 3.12
uv run --locked unirex play velstand --viewer viser
```
