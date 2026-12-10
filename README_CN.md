# UniRex

[English](README.md)

UniRex 是采用 15 个宇树 S288 舵机的双足恐龙机器人，面向运动控制研究与二次开发。双腿各有 5 个主动关节，头颈和尾部共有 4 个策略控制关节，嘴部由独立通道控制。训练端使用 MuJoCo 与 mjlab，在工作站上完成策略训练、回放和 ONNX 导出；部署端使用 Radxa、板载姿态估计和 S288 执行器完成闭环控制。

## 项目内容

| 模块 | 内容 |
|---|---|
| [硬件与物料](hardware/README.md) | 主要物料、关节编号、板卡安装参考 |
| [安装教程](docs/install.md) | 工作站环境、Radxa 软件安装与首次上电检查 |
| [强化学习](unirex_rl/README.md) | 772 g 动力学模型、训练任务、基准权重、仿真回放和策略导出 |
| [实机部署](unirex_deploy/README.md) | ONNX 策略包、编码器标定、手柄控制和动作切换 |
| [机器人描述](microrex-5deg-2/microrex-5deg-2) | URDF、连杆网格与可视化配置 |

## 运动能力

VelStand 在同一策略中实现速度跟踪与跌倒恢复。手柄模式支持坐下、起立、弯腰、转头和嘴部开合。基准策略接收 63 维观测，以 50 Hz 输出 14 维关节动作。训练端另提供输出端编码器观测的行走任务和踢球仿真任务。

**仿真演示**　[行走](UniRex_policy_videos/01_velocity.mp4) · [起身](UniRex_policy_videos/02_standup.mp4) · [行走中恢复](UniRex_policy_videos/03_velstand.mp4) · [坐站](UniRex_policy_videos/04_sitstand.mp4) · [弯腰](UniRex_policy_videos/05_ground_pick.mp4)

## 相关项目

[MicroDuck S288](https://github.com/Qiaozhi012/microduck-s288) · [Unitree Qmini](https://github.com/unitreerobotics/Qmini) · [Unitree UniArmL1](https://github.com/unitreerobotics/UniArmL1)

训练与部署软件的许可条款分别见 [训练模块许可证](unirex_rl/LICENSE) 和 [部署模块许可证](unirex_deploy/LICENSE)。

## V1.0 候选版
| 参数 | 候选配置 |
|---|---|
| 舵机 | 15 个 Unitree S288 |
| 策略与物理周期 | 20 ms / 5 ms |
| 基准观测与动作 | 63 维 / 14 维 |
| 板端接口 | S288 串口、LSM6DSV16X I²C、蓝牙手柄 |

772 g 为当前基准动力学模型的质量。实机尺寸、量产物料和供电参数待硬件定版。V1.0 最终权重、实机验收及素材授权见[发布检查表](RELEASE_CHECKLIST.md)。引用本项目请注明使用的提交版本。 [引用信息](CITATION.cff)

[三类用户快速入门](docs/quick-start.md) · [装配指南](assembly/README.md) · [关节与接口](docs/robot-model.md) · [开发者指南](docs/developer-guide.md) · [验证报告](VALIDATION_REPORT.md)
