<h1 align="center">UniRex</h1>

<p align="center"><strong>双足恐龙机器人</strong></p>
<p align="center"><a href="README.md">English</a> · <a href="docs/hardware.md">硬件与模型</a> · <a href="docs/radxa-bringup.zh-CN.md">安装与调试</a> · <a href="unirex_rl/README.md">仿真与训练</a></p>

UniRex 是一款采用 15 个宇树 Unitree S288 舵机的开源双足恐龙机器人。Radxa ZERO 3W 在板端运行预训练策略，控制双腿、头颈和尾部。嘴部由独立通道控制。

随附的 VelStand 策略支持行走、转向和跌倒恢复。开发者可以直接部署预训练策略，也可以在 MuJoCo 中回放动作、修改模型并训练新策略。

## 快速开始

| 开发目标 | 起点 | 完成后 |
|---|---|---|
| 准备硬件 | [物料清单与模型文件](docs/hardware.md) | 核对部件规格、舵机编号和接线 |
| 调试已组装的机器人 | [Radxa 安装与调试指南](docs/radxa-bringup.zh-CN.md) | 完成关节标定、站姿验证和手柄试走 |
| 在计算机上运行仿真 | [工作站环境配置](docs/install.md#workstation) | 使用随附权重回放行走与跌倒恢复 |

## 硬件与模型

双腿各有 5 个主动关节，头颈有 3 个，尾部和嘴部各有 1 个。组装前，使用[宇树舵机调试助手](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start) 按[舵机编号表](docs/hardware.md#servo-ids)设置 ID。

| 资源 | 用途 |
|---|---|
| [URDF 与网格](unirex_model/unirex_description/) | 查看连杆、关节和装配关系 |
| [MuJoCo 模型](unirex_rl/src/unirex_rl/robot/unirex/) | 检查动力学参数和仿真姿态 |
| [STEP 与 STL 发布状态](docs/hardware.md#models) | 核对装配模型和打印文件是否可用 |

## 实机调试

首次安装按以下顺序进行。主控板直接运行 ONNX 策略，无需安装训练环境。

1. [烧录系统](docs/radxa-bringup.zh-CN.md#os)，连接通信模块与 IMU，安装部署软件。
2. [检查通信](docs/radxa-bringup.zh-CN.md#comm)，确认 15 个舵机和 IMU 均有反馈。
3. [分组标定](docs/radxa-bringup.zh-CN.md#zero)，逐轴核对方向，再验证 HOME 站姿。
4. [配对手柄](docs/radxa-bringup.zh-CN.md#gamepad)，完成只读输入测试后，在防跌保护下试走。

> [!WARNING]
> 每台机器人都需要独立采集零点。首次驱动关节前应固定机身，确认运动空间充足，并确保能够立即切断舵机电源。

[实机控制手册](unirex_deploy/README.md)说明了键盘控制、手柄组合键、坐站、弯腰和服务管理。

## 仿真与训练

在已安装 Git、uv 和 NVIDIA 驱动的 Linux 工作站上执行以下命令，使用随附的 VelStand 权重回放。仿真无需连接机器人。

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
uv run unirex play velstand --viewer viser
```

在浏览器中打开终端显示的地址。有关速度跟踪、跌倒起身、策略蒸馏和 ONNX 导出，参见[仿真与训练手册](unirex_rl/README.md)。

## 许可

[训练模块许可证](unirex_rl/LICENSE) · [部署模块许可证](unirex_deploy/LICENSE)
