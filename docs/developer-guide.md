# 开发与故障排查 · Developer Guide

修改机构时，同步核对 MJCF 关节名、轴向、限位、惯量、碰撞体与 URDF。仅编辑 URDF 可视化文件不会更新训练动力学。使用独立模型目录并通过 `--model-dir` 装载，重新导出时保持关节映射、训练 HOME 和板端坐标平移一致。

新增任务时，在 tasks 下实现训练与回放配置、奖励和智能体参数，登记任务入口。更改观测、动作顺序、归一化或反馈源时，成组更新导出元数据、部署读取器及校准配置，并采用新的兼容标识。

For mechanical changes, update the simulation dynamics and joint declarations together. For policy changes, keep the checkpoint, model snapshot, observation contract and deployment configuration under the same version. Retain the sample hashes and record which tests ran.

| 现象 / Symptom | 检查 / Check |
|---|---|
| 找不到 checkpoint | 非基准任务传 `--checkpoint`，同时保留 params/unirex_model / Supply a checkpoint and its model snapshot |
| ONNX 维度或顺序错误 | 检查 manifest、配置哈希、63→14 契约及 Rotor/OutPos 版本 / Check the contract and feedback source |
| IMU 无数据或倾角异常 | 检查 I²C 权限、地址、轴向与 +90° 样机航向偏置 / Verify permissions, address and mounting |
| 找不到手柄 | 检查蓝牙连接、设备名称、input 权限和指定地址 / Verify pairing, device name and input permissions |
| 模型启动后姿态异常 | 退出并检查方向、限位、坐标平移及本机 q=0 / Stop and inspect calibration and coordinate offsets |
| 能否用 Rotor 权重直接做 OutPos 回放 | OutPos 使用独立训练权重和双零点 / Use an OutPos checkpoint with dual-zero calibration |

[贡献指南](../CONTRIBUTING.md) · [发布限制](../RELEASE_CHECKLIST.md) · [关节与接口](robot-model.md)
