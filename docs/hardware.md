# UniRex 硬件与模型

组装前请核对物料规格和舵机编号。完成[整机安装](assembly.md)后，请按[实机调试指南](radxa-bringup.zh-CN.md)检查通信并标定关节。

<a id="models"></a>
## 模型文件

| 文件 | 用途 | 发布状态 |
|---|---|---|
| [URDF](../unirex_model/unirex_description/urdf/unirex.urdf) | 查看连杆和关节定义 | 已提供 |
| [MuJoCo MJCF](../unirex_rl/src/unirex_rl/robot/unirex/robot_unirex_s288_full.xml) | 仿真与策略训练 | 已提供 |
| [整机 STEP](../unirex_model/step/UniRex-assembly.zip) | 查看整机装配关系，含 `konglong.STEP` | 已提供 |
| [SolidWorks 原文件](../unirex_model/solidworks/UniRex-SLDPRT.zip) | 用 SolidWorks 打开 `konglong.SLDPRT` | 已提供 |
| [3D 打印件](../unirex_model/printing/UniRex-print-parts.zip) | 31 个独立 STEP 文件 | 已提供 |

下载打印件 ZIP 并解压，将各零件导入支持 STEP 的切片软件。文件名带 `-x2` 的零件各打印两件，带 `_left` 和 `_right` 的零件分别对应左右两侧。鞋底文件为 `sole_TPU-x2.STEP`。

仿真网格用于可视化和碰撞计算，未经打印验证。

## 物料清单（BOM）

| 类别 | 部件 | 规格或型号 | 数量 | 参考单价（元） | 小计（元） |
| --- | --- | --- | --- | ---: | ---: |
| 驱动 | 舵机 | 宇树 Unitree S288 | 15 个 | 159 | 2385 |
| 驱动 | 单总线串口转 USB 模块 | 宇树单总线串口转 USB 模块 | 1 块 | 99 | 99 |
| 结构 | 机身 3D 打印件 | 整机结构，自行打印耗材预算 | 1 套 | 80 | 80 |
| 计算与感知 | 主控板 | Radxa ZERO 3W，2 GB | 1 块 | 179 | 179 |
| 计算与感知 | IMU | LSM6DSV6XTR | 1 个 | 30 | 30 |
| 计算与感知 | 摄像头 | PRI Zero V1.3 Camera | 1 个 | 66 | 66 |
| 计算与感知 | ToF 模块 | VL53L5X V2 | 1 个 | 50 | 50 |
| 存储 | microSD 卡 | 32 GB | 1 张 | 80 | 80 |
| 音频 | 麦克风、扬声器 | 麦克风与扬声器 | 1 套 | 30 | 30 |
| 遥控 | 游戏手柄 | 支持蓝牙 | 1 个 | 80 | 80 |
| 供电 | 电池 | NP-F550 | 1 块 | 40 | 40 |
| 供电 | 电池取电板 | NP-F550 电池取电板 | 1 块 | 23 | 23 |
| 供电 | 降压模块 | UBEC 5 V / 3 A | 1 个 | 18 | 18 |
| 线材 | PH2.0 连接线 | 3 pin | 1 批（若干） | 15 | 15 |
| 线材 | 杜邦线 | 公对母、母对母 | 1 批（若干） | 10 | 10 |
| 线材 | 双 Type-C 软排线 | USB-C 转 USB-C | 1 根 | 10 | 10 |
| 装配 | 轴承 | 22 × 16 × 4 mm | 5 个 | 5 | 25 |
| 装配 | 内六角螺丝 | M2，长度 4–10 mm | 1 批（若干） | 20 | 20 |
| 装配 | 热熔螺母 | M2 × 2 × 3 mm | 1 批（若干） | 10 | 10 |
| **合计** | | | | | **3,250** |

以上价格仅供预算参考。

下一步：[整机安装指南](assembly.md)（待补充）

<a id="servo-ids"></a>
## 舵机编号

使用[宇树舵机调试助手](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start)逐个设置舵机 ID。同一总线上的 ID 必须唯一。左右方向以机器人自身为准。嘴部独立控制，策略控制其余 14 个关节。

| ID | 关节标识 | 中文名称 |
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

### 零位参考

![UniRex 关节零位示意图](images/UniRex_board_zero.png)

按[分组标定步骤](radxa-bringup.zh-CN.md#zero)采集各关节的机械零位。标定完成并核对关节方向后，再切换到 [HOME 站姿](radxa-bringup.zh-CN.md#home)。
