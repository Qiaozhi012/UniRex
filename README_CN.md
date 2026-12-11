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

| 模块 | 文档入口 |
| --- | --- |
| [项目简介](#项目简介) | 项目范围与控制流程。 |
| [机械结构](docs/hardware.md) | 功能级物料清单、舵机编号和安装参考。 |
| [安装教程](docs/install.md) | 工作站和 Radxa 环境、标定与初次检查。 |
| [机器人模型](microrex-5deg-2/microrex-5deg-2) | ROS URDF、连杆网格及可视化配置。 |
| [强化学习训练](unirex_rl/README.md) | 训练任务、基准权重、回放和 ONNX 导出。 |
| [实机部署](unirex_deploy/README.md) | 策略包、离线校验和手柄操作。 |
| [开发者指南](unirex_rl/src/unirex_rl/tasks) | 任务配置及奖励实现。 |

## 快速开始

在 Linux 工作站上，按 [安装指南](docs/install.md#训练工作站) 准备环境，然后从仓库根目录运行以下命令，在 MuJoCo 中回放随附的 VelStand 策略。

```bash
cd unirex_rl
uv sync --locked --python 3.12
uv run --locked unirex play velstand --viewer viser
```
