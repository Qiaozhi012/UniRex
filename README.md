<h1 align="center">UniRex</h1>

<p align="center"><strong>Bipedal Dinosaur Robot</strong><br>
Powered by 15 Unitree S288 servos</p>

<p align="center"><a href="README_CN.md">简体中文</a></p>

<!-- Robot photo: reserved for an approved public image. -->

## Introduction

UniRex is an open-source bipedal dinosaur robot built with Unitree S288 servos. It uses 15 S288 servos as joint actuators, combining bio-inspired mechanical design with reinforcement learning-based motion control to explore the locomotion capabilities and development potential of small legged robots.

Designed for easy replication, flexible development, and open collaboration, UniRex provides a complete development workflow covering mechanical design, hardware assembly, robot modeling, simulation training, and real-world deployment. Developers can build their own robots using the open-source resources, deploy pretrained motion policies, or explore mechanical improvements, motion control algorithms, and robotic applications.

By providing open hardware and software designs alongside a complete development toolchain, UniRex aims to lower the barrier to developing legged robots and offer robotics enthusiasts, researchers, students, and developers an engaging, experimental, and extensible robotics platform.

## Documentation

| Module | Description |
| --- | --- |
| [Mechanical Design](docs/hardware.md) | Bill of materials (BOM) and model files |
| [Hardware setup (中文)](docs/radxa-bringup.zh-CN.md) | OS installation, communication checks, calibration and controller tests |
| [Reinforcement Learning](unirex_rl/README.md) | Robot model (URDF), training tasks, pretrained weights, simulation playback, and ONNX export |
| [Real-World Deployment](unirex_deploy/README.md) | Joint calibration, policy deployment, and gamepad operation |

## Quick Start

Follow these steps to prepare the hardware, assemble and calibrate UniRex, and deploy it on the real robot. The included pretrained policies can be deployed without retraining. Training your own policies is optional.

### 1. Hardware Preparation and 3D Printing

Refer to the [Bill of Materials (BOM)](docs/hardware.md) to prepare the servos, main controller, communication board, power modules, and assembly accessories.

| Main Component | Specification | Quantity |
| --- | --- | ---: |
| Servo | Unitree S288 | 15 |
| Communication board | Unitree communication board | 1 |
| Main controller | Radxa ZERO 3W (2 GB) | 1 |
| Battery | NP-F550 | 1 |
| Controller | Bluetooth gamepad | 1 |
| Mechanical structure | 3D-printed parts | 1 set |

See [Model Files](docs/hardware.md#模型文件) for the STEP assembly and STL printing files. These files are pending release. URDF visualization meshes should not be used directly as manufacturing files.

### 2. Servo ID Assignment, Assembly, and Joint Calibration

Use the official Unitree motor configuration tool to assign servo IDs. Refer to the [S288/J288 Official Quick Start Guide](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start) for instructions.

UniRex servo IDs are assigned as follows:

| ID | Training Joint Name | Joint Description |
| ---: | --- | --- |
| 0 | — | Mouth |
| 1 | `head_yaw` | Head yaw |
| 2 | `head_pitch` | Head pitch |
| 3 | `neck_pitch` | Neck pitch |
| 4 | `tail_yaw` | Tail yaw |
| 5 | `left_hip_yaw` | Left hip yaw |
| 6 | `left_hip_roll` | Left hip roll |
| 7 | `left_hip_pitch` | Left hip pitch |
| 8 | `left_knee` | Left knee |
| 9 | `left_ankle` | Left ankle |
| 10 | `right_hip_yaw` | Right hip yaw |
| 11 | `right_hip_roll` | Right hip roll |
| 12 | `right_hip_pitch` | Right hip pitch |
| 13 | `right_knee` | Right knee |
| 14 | `right_ankle` | Right ankle |

The table is ordered by servo ID, not by policy action vector order.

Complete the mechanical assembly and electrical connections according to the robot design. A fully illustrated assembly guide is coming soon.

After assembly, verify joint installation directions and communication status. Calibrate joint zero positions and directions using the [Zero-Position Reference Image](docs/images/UniRex_board_zero.png) and [Deployment Guide](unirex_deploy/README.md). Each robot must be calibrated individually. The model's q=0 reference pose differs from the HOME standing pose.

Run the onboard calibration tools after configuring the software environment in Step 3. Securely support the robot during initial power-up and calibration to prevent unintended movement.

### 3. Repository Setup, System Flashing, and Real-World Deployment

UniRex uses the Radxa ZERO 3W as its main controller. After flashing the operating system and configuring the basic environment, clone the repository on the board:

```bash
git clone https://github.com/Qiaozhi012/UniRex.git ~/Unirex
cd ~/Unirex/unirex_deploy
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run an offline policy bundle check:

```bash
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check
```

Next, verify hardware communication, calibrate the robot's joints, pair the gamepad, and configure the gamepad control service. PyTorch and CUDA are not required on the board.

See the [Software Setup Guide](docs/install.md#radxa-部署) and [Real-World Deployment Guide](unirex_deploy/README.md) for detailed instructions. See the [Radxa setup guide (中文)](docs/radxa-bringup.zh-CN.md) for flashing instructions.

### 4. Gamepad Control

UniRex supports Bluetooth gamepad control. After deployment and pairing, use the following controls.

| Control | Function |
| --- | --- |
| LB + RB | Enter or exit VelStand motion control mode |
| Left stick up/down | Move forward/backward |
| Left stick left/right | Turn left/right |
| Right stick up/down | Head pitch |
| Right stick left/right | Head yaw |
| LB + A | Toggle sitting and standing once stable |
| LB + B | Perform a bending motion once stable |
| RT | Control mouth opening |

To enter VelStand, release LB and RB for at least 0.25 seconds, then hold both buttons for approximately 0.15 seconds. To exit, release both buttons and then hold them together for approximately 1 second. Disconnecting the gamepad also triggers the exit procedure.

Before the first run, verify servo IDs, joint directions, zero positions, IMU orientation, and communication status. Test with the robot securely supported in a safe environment.

See the [Real-World Deployment Guide](unirex_deploy/README.md) for gamepad pairing, service installation, and complete control instructions.

### 5. Training Your Own Policies (Optional)

#### 5.1 Installation

Install Git and uv on a Linux workstation equipped with an NVIDIA GPU, then run:

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
```

See the [Installation Guide](docs/install.md) for detailed environment setup.

#### 5.2 Velocity Tracking Training

Run the following command to train a velocity tracking policy:

```bash
uv run unirex train velocity --num-envs 4096 --iterations 5000
```

The `--num-envs` argument specifies the number of parallel environments, and `--iterations` specifies the number of training iterations. Training outputs are saved in the `runs/` directory.

#### 5.3 Simulation Validation

Load the trained velocity tracking policy in MuJoCo:

```bash
uv run unirex play velocity --checkpoint /path/to/model_4999.pt --viewer viser
```

Replace the checkpoint path with the actual model file generated during training.

See the [Reinforcement Learning Guide](unirex_rl/README.md) for additional training tasks and configuration details.
