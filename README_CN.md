<h1 align="center">UniRex</h1>

<p align="center"><strong>双足恐龙机器人</strong><br>
由 15 个宇树 Unitree S288 舵机驱动</p>

<p align="center"><a href="README.md">English</a></p>

<!-- 整机主视觉：在此插入经确认可公开的实机照片。 -->

## 项目简介

UniRex 是一款基于Unitree S288 舵机开发的开源双足恐龙机器人。整机采用 15 个 S288 舵机作为关节驱动单元，将仿生机械结构与强化学习运动控制相结合，探索小型足式机器人的运动能力与开发潜力。

UniRex 以易于复刻、灵活开发和开放共享为设计理念，提供从机械结构、硬件组装、机器人模型、仿真训练到实机部署的完整开发流程。开发者可以通过开源资料自主搭建机器人，直接部署预训练运动策略，也可以根据自身需求开展机械结构改进、运动控制算法研究及机器人应用开发。

通过开放完整的软硬件设计与开发工具链，UniRex 旨在降低足式机器人的研发与实践门槛，为机器人爱好者、科研人员、学生及开发者提供一个具有趣味性、实验性和可扩展性的机器人开发平台。

## 文档导航

| 模块 | 内容说明 |
| --- | --- |
| [机械结构](docs/hardware.md) | 物料清单（BOM）、制造文件及舵机编号 |
| [安装教程](docs/assembly.md) | 机器人机械组装与硬件安装（待补充） |
| [强化学习训练](unirex_rl/README.md) | 机器人模型（URDF）、训练任务、预训练权重、仿真回放及 ONNX 导出 |
| [实机部署](unirex_deploy/README.md) | 关节标定、策略部署及手柄操作 |

## 快速开始

按照以下步骤完成 UniRex 的硬件准备、组装、标定及实机部署。使用随附的预训练策略无需重新训练；自主训练为可选步骤。

### 1. 物料准备与结构件打印

根据 [物料清单（BOM）](docs/hardware.md) 准备舵机、主控板、通讯板、供电模块及装配配件。

| 主要部件 | 规格 | 数量 |
| --- | --- | ---: |
| 舵机 | Unitree S288 | 15 |
| 通讯板 | 宇树通讯板 | 1 |
| 主控板 | Radxa ZERO 3W（2 GB） | 1 |
| 电池 | NP-F550 | 1 |
| 遥控器 | 蓝牙游戏手柄 | 1 |
| 机械结构 | 3D 打印件 | 1 套 |

整机 STEP 与 STL 打印文件的发布状态见 [制造文件](docs/hardware.md#整机制造文件)。目前制造文件尚待上传，请勿将 URDF 可视化网格直接视为生产文件。

### 2. 舵机编号、整机组装与关节标定

使用宇树官方电机调试助手设置舵机 ID，具体操作参见 [S288/J288 官方快速入门文档](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start)。

UniRex 的舵机 ID 分配如下：

| ID | 训练关节英文名 | 中文名称 |
| ---: | --- | --- |
| 0 | — | 嘴部 |
| 1 | `head_yaw` | 头部偏航 |
| 2 | `head_pitch` | 头部俯仰 |
| 3 | `neck_pitch` | 颈部俯仰 |
| 4 | `tail_yaw` | 尾部偏航 |
| 5 | `left_hip_yaw` | 左髋偏航 |
| 6 | `left_hip_roll` | 左髋侧摆 |
| 7 | `left_hip_pitch` | 左髋俯仰 |
| 8 | `left_knee` | 左膝关节 |
| 9 | `left_ankle` | 左踝关节 |
| 10 | `right_hip_yaw` | 右髋偏航 |
| 11 | `right_hip_roll` | 右髋侧摆 |
| 12 | `right_hip_pitch` | 右髋俯仰 |
| 13 | `right_knee` | 右膝关节 |
| 14 | `right_ankle` | 右踝关节 |

ID 0 为独立控制的嘴部舵机，不参与强化学习运动策略；ID 1–14 对应训练及部署的 14 个主动关节。表格按舵机 ID 排列，并非策略动作向量顺序。

按照整机结构完成机械组装及电气连接。完整图文装配教程待补充。

组装后须核对各关节安装方向及通信状态，并按照 [零位参考图](docs/images/UniRex_board_zero.png) 和 [部署手册](unirex_deploy/README.md) 进行零位及方向标定。每台机器人应独立采集零位，模型 q=0 参考姿态与 HOME 站立姿态不同。

板端标定工具需要在第 3 步完成软件环境配置后运行。首次上电及标定期间应可靠支撑机身，避免意外运动。

### 3. 项目获取、系统烧录与实机部署

UniRex 使用 Radxa ZERO 3W 作为主控。完成主控系统烧录及基础环境配置后，在板端获取项目代码：

```bash
git clone https://github.com/Qiaozhi012/UniRex.git ~/Unirex
cd ~/Unirex/unirex_deploy
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

执行策略包离线检查：

```bash
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check
```

随后完成硬件通信检查、本机关节标定、手柄配对及遥控服务配置。板端无需安装 PyTorch 或 CUDA。

详细步骤见 [软件环境配置](docs/install.md#radxa-部署) 和 [实机部署手册](unirex_deploy/README.md)。完整系统镜像烧录教程待补充。

### 4. 实机遥控

UniRex 支持蓝牙游戏手柄控制。完成部署及配对后，按下表操作。

| 按键 | 功能 |
| --- | --- |
| LB + RB | 进入或退出 VelStand 运动控制模式 |
| 左摇杆上下 | 前进与后退 |
| 左摇杆左右 | 左右转向 |
| 右摇杆上下 | 头部俯仰 |
| 右摇杆左右 | 头部偏航 |
| LB + A | 站稳后切换坐下与起立 |
| LB + B | 站稳后执行弯腰动作 |
| RT | 控制嘴部张开程度 |

进入 VelStand：先松开 LB 和 RB 至少 0.25 秒，再同时按住两键约 0.15 秒。退出时先松开两键，再同时按住约 1 秒。手柄断连也会触发退出流程。

首次运行前确认舵机编号、关节方向、零位、IMU 安装方向及通信状态正确，并在可靠支撑及安全环境下测试。

手柄配对、服务安装及完整按键说明见 [实机部署手册](unirex_deploy/README.md)。

### 5. 自主训练（可选）

#### 5.1 安装配置

在配备 NVIDIA GPU 的 Linux 工作站上安装 Git 和 uv，并执行以下命令：

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
```

详细环境配置见 [安装指南](docs/install.md)。

#### 5.2 速度跟踪训练

运行以下命令进行速度跟踪训练：

```bash
uv run unirex train velocity --num-envs 4096 --iterations 5000
```

其中，`--num-envs` 为并行环境数量，`--iterations` 为训练迭代次数。训练结果保存在 `runs/` 目录下。

#### 5.3 仿真验证

在 MuJoCo 中加载训练好的速度跟踪策略：

```bash
uv run unirex play velocity --checkpoint /path/to/model_4999.pt --viewer viser
```

将检查点路径替换为实际训练生成的模型文件路径。

更多训练任务及配置说明见 [强化学习训练手册](unirex_rl/README.md)。
