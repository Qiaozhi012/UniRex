# 装配指南 · Assembly Guide

下表指定装配文档的记录顺序。实物装配顺序、扭矩与线束走向以 V1.0 硬件复核结果为准。图位按文件名登记在[拍摄清单](../MEDIA_CHECKLIST.md)。

| 阶段 / Stage | 需确认与记录的内容 / Details to document | 图位 / Photo |
|---|---|---|
| 1. 物料及工具 / Parts and tools | BOM 版号、工具规格、部件编号 / BOM revision, tools and part numbers | 01-parts.jpg |
| 2. 零件检查 / Inspection | 左右件、尺寸与公差、螺纹、运动件间隙 / handed parts, dimensions, threads and clearances | 02-inspection.jpg |
| 3. 单舵机 / Servo setup | 逐个确认 ID、通信与旋转方向，登记固件及测试工具 / record ID, response, direction and firmware | 03-servo-id.jpg |
| 4. 双腿 / Legs | 髋、膝、踝轴向和安装基准，走线避开夹点 / joint axes, mounting references and cable clearance | 04-legs.jpg |
| 5. 躯干、头颈、尾部 / Trunk, head and tail | 舵盘、传动件、尾部关节和板卡固定位置 / horns, linkages, tail joints and board mounts | 05-body.jpg |
| 6. 整机装配 / Integration | 编号对应、紧固件、支撑位置与全行程检查 / fasteners, support points and travel checks | 06-integration.jpg |
| 7. 电气连接 / Wiring | 电压域、引脚、极性、拉力释放、独立断电位置 / voltage domains, pinout, polarity and power isolation | 07-wiring.jpg |
| 8. 零位 / Zero reference | 每轴 q=0 姿态、Rotor 与 OutPos 标定记录 / per-joint mechanical references and calibration records | 08-zero.jpg |
| 9. 方向和限位 / Direction and limits | 低增益逐轴检查条件及实测行程 / supervised low-gain checks and measured travel | 09-travel.jpg |
| 10. 首次上电 / First power-on | 支撑机身，检查反馈、静止 IMU、停机与断电 / support the robot and verify feedback, IMU and shutdown | 10-first-power.jpg |

[硬件清单与电气资料](../hardware/README.md) · [模型和关节表](../docs/robot-model.md) · [板端部署与验收](../docs/deployment.md)
