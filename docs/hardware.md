# UniRex 物料清单（BOM）

以下数量按一台 UniRex 计算。

| 类别 | 部件 | 规格或型号 | 数量 |
| --- | --- | --- | ---: |
| 驱动 | 舵机 | 宇树 Unitree S288，14 个用于策略控制、1 个用于嘴部 | 15 个 |
| 驱动 | 通讯板 | 宇树通讯板 | 1 块 |
| 结构 | 机身 3D 打印件 | 整机结构，见下方制造文件 | 1 套 |
| 计算与感知 | 主控板 | Radxa ZERO 3W，2 GB | 1 块 |
| 计算与感知 | IMU | LSM6DSV6XTR | 1 个 |
| 计算与感知 | 摄像头 | PRI Zero V1.3 Camera | 1 个 |
| 计算与感知 | ToF 模块 | VL53L5X V2 | 1 个 |
| 音频 | 麦克风、扬声器 | 麦克风与扬声器 | 1 套 |
| 遥控 | 游戏手柄 | 支持蓝牙 | 1 个 |
| 供电 | 电池 | NP-F550 | 1 块 |
| 供电 | 电池取电板 | NP-F550 电池取电板 | 1 块 |
| 供电 | 降压模块 | 降压模块 | 1 个 |
| 线材 | PH2.0 连接线 | 3 pin | 若干 |
| 线材 | 杜邦线 | 公对母、母对母 | 若干 |
| 线材 | USB-C 转 USB-C | 软排线 | 1 根 |
| 装配 | 轴承 | 22 × 16 × 4 mm | 5 个 |
| 装配 | 内六角螺丝 | M2，长度 4–10 mm | 若干 |
| 装配 | 热熔螺母 | M2 × 2 × 3 mm | 若干 |

BOM 记录样机的 IMU 型号 LSM6DSV6XTR。仓库中的 [部署驱动](../unirex_deploy/robot_control/imu/lsm6dsv16x.py) 使用 LSM6DSV16X，实机芯片丝印与驱动兼容性待核对。

## 整机制造文件

| 文件 | 状态 |
| --- | --- |
| 整机装配 STEP | 待上传 |
| 整机打印零件 STL 包 | 待上传 |

仓库已有的 [URDF 连杆网格](../microrex-5deg-2/microrex-5deg-2/meshes) 用于模型描述，整机制造文件在取得原始导出后补充下载入口。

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
