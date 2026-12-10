# 策略仿真验证 · Policy Simulation

1. 使用训练手册中的 `unirex play`，加载与权重匹配的模型快照，在 MuJoCo 中回放。
2. 使用 `unirex export` 导出 ONNX。导出器以 16 组观测对照 PyTorch 与 ONNX 输出，包含归一化。
3. 使用部署入口的 `--check` 核验包的输入输出、动作顺序和运行配置。
4. 在采用第二仿真器时，复核轴向、惯量、接触、背隙、控制周期和反馈延迟，再记录跨仿真闭环回放。

The provided workflow covers MuJoCo replay and PyTorch-to-ONNX numerical checks. Closed-loop tests in a second physics engine remain pending.

[训练手册](../unirex_rl/README.md) · [验证结果](../VALIDATION_REPORT.md)
