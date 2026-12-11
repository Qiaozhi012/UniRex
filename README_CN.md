<h1 align="center">UniRex</h1>

<p align="center"><strong>双足恐龙机器人</strong><br>
由 15 个宇树 Unitree S288 舵机驱动</p>

<p align="center"><a href="README.md">English</a></p>

<!-- 整机主视觉：在此插入经确认可公开的实机照片。 -->

## 项目简介

UniRex 是一款小型双足恐龙机器人，用于探索基于强化学习的双足运动控制。双腿各有 5 个驱动关节，头颈和尾部另有 4 个关节由策略控制，嘴部由独立舵机开合。

仓库包含机器人模型、mjlab 训练任务、基准权重和面向 Radxa 的 ONNX 策略。VelStand 在同一个策略中实现速度跟踪和跌倒恢复。制造用 CAD 和零件级物料清单仍在准备中。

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
