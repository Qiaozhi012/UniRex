<h1 align="center">UniRex</h1>

<p align="center"><strong>A Bipedal Dinosaur Robot</strong><br>
Powered by 15 Unitree S288 servos</p>

<p align="center"><a href="README_CN.md">简体中文</a></p>

<!-- Main visual: insert an approved photograph of the complete robot here. -->

## Overview

UniRex is a compact dinosaur-shaped robot for experimenting with reinforcement learning and bipedal locomotion. Each leg has five driven joints. The policy also controls four joints across the head, neck and tail, while a separate servo opens and closes the mouth.

The repository includes robot models, mjlab training tasks, baseline checkpoints and ONNX policies for Radxa. VelStand combines velocity tracking and fall recovery in one policy. Manufacturing CAD and a part-level bill of materials are pending.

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
