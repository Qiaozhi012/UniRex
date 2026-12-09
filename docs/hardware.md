# 主要物料清单（BOM）

| 部件 | 数量 | 规格或用途 |
|---|---:|---|
| S288 策略关节执行器 | 14 | 双腿 10 轴、头颈 3 轴、尾部 1 轴 |
| 嘴部执行器 | 1 | S288 总线 ID 0，单独标定闭合与张开端点 |
| Radxa 单板计算机 | 1 | 运行 Linux 和 ONNX Runtime，连接串口、I²C 和蓝牙手柄 |
| LSM6DSV16X 惯性测量单元 | 1 | I²C 接口，安装后核对传感器轴向 |
| 电机总线接口与线束 | 1 套 | Linux 默认串口设备为 /dev/ttyACM0 |
| 机身与传动组件 | 1 套 | 躯干、双腿、头颈、嘴部及尾部，连杆外形见 URDF 网格 |
| 供电组件与紧固件 | 1 套 | 电池、配电、连接器及装配五金 |
| 蓝牙手柄 | 1 | 遥控模式使用 Xbox Wireless Controller |

本表按功能组件列示。Radxa 板卡具体型号、电池容量、线束引脚及紧固件尺寸尚待补齐。仿真执行器采用 7.5 V 参考电压，实机供电规格以各器件额定值为准。

## 安装与关节编号

1. 依据 [URDF 和连杆网格](../microrex-5deg-2/microrex-5deg-2) 核对左右侧与各关节轴向。
2. 按下表配置总线 ID。左右腿均按照髋偏航、髋侧摆、髋俯仰、膝、踝的顺序排列。
3. 固定头部电子组件并核对 IMU 安装方向。部署包默认航向安装偏移为 +90°。
4. 支撑机身，按部署文档逐轴采集编码器零点并检查运动方向。

| 部位 | 电机 ID |
|---|---|
| 嘴、头偏航、头俯仰、颈俯仰、尾偏航 | 依次为 0 至 4 |
| 左腿 | 5 至 9 |
| 右腿 | 10 至 14 |

![头部电子组件位置](images/UniRex_head_electronics_location.png)

[电子盒示意](images/UniRex_head_electronics_box.png) · [零位参考图](images/UniRex_board_zero.png) · [部署关节配置](../unirex_deploy/scripts/models/velstand/robot_config.json)
