# V1.0 候选仓库验证报告

验证日期为 2026-12-10。使用候选代码、现有 Python 3.12 训练环境和已有部署依赖进行本地验证。模型推理、导出和回放在 CPU 上执行。

| 验证项 | 结果 | 文件路径 | 优先级 | 人工 | 阻塞 |
|---|---|---|---|---|---|
| Python 源码、JSON 及部署 Shell 语法 | 通过 | unirex_rl/、unirex_deploy/ | P0 | 否 | 否 |
| 依赖锁定 | uv lock --check 通过。全新训练环境安装待复测 | unirex_rl/uv.lock | P1 | 否 | 否 |
| 现有单元测试 | 训练 2 项、部署 11 项通过 | unirex_rl/tests/、unirex_deploy/tests/ | P0 | 否 | 否 |
| 模型加载 | 三个运行时 MJCF 均编译。ROS URDF 网格路径齐全，转换 package URI 后可导入 MuJoCo | microrex-5deg-2/、unirex_rl/src/unirex_rl/robot/ | P0 | 否 | 否 |
| 关节映射 | 三套 MJCF 的主动轴顺序和 ID 对应与五个部署包一致。标定样例 ID 和坐标文件哈希通过 | docs/robot-model.md、unirex_deploy/scripts/models/ | P0 | 本机标定 | 否，实机另验 |
| 基准权重 | 三份 PT 的 SHA-256 与清单一致，均由 CLI 加载并导出 | unirex_rl/baseline.json | P0 | 最终权重选型 | 是 |
| PyTorch 与新导出 ONNX | 各 16 组输入通过。Walking、StandUp、VelStand 最大绝对误差依次约为 1.19e-7、1.49e-7、1.19e-7 | unirex_rl/src/unirex_rl/export.py | P0 | 否 | 否 |
| 新旧机器人配置 | Walking、StandUp、VelStand 的新导出配置与随附包逐字段对照，差异仅在记录的模型档案哈希 | unirex_deploy/scripts/models/ | P0 | 定版后冻结模型哈希 | 是 |
| 板端离线命令 | 五个现有包和三个新导出包通过 `--check`，63→14、动作顺序和配置通过 | unirex_deploy/scripts/deploy_unirex_s288_real.py | P0 | 否 | 否 |
| CPU 仿真闭环 | VelStand 基准权重完成单段 MicroDuck “no” 无视频回放 | unirex_rl/src/unirex_rl/emotion_replay.py | P1 | 否 | 否 |
| 文档本地链接与版本目录 | 候选文档相对链接、Git 暂存差异检查通过 | README.md、docs/ | P0 | 外部正式链接 | 是 |
| ROS 启动、CUDA 完整训练及独立第二仿真器 | 未验证 | sim2sim/README.md | P2 | 视工具链而定 | 否 |
| Radxa 安装、舵机测试、标定、故障保护和烧录 | 未验证 | docs/deployment.md | P0 | 是 | 是 |

复现离线核心流程时，在工作站分别运行以下命令。导出目录须尚未存在。

```bash
(cd unirex_rl && uv lock --check && uv run --locked python -m unittest discover -s tests)
(cd unirex_rl && uv run --locked unirex export velstand --device cpu --output ./validation_velstand)
(cd unirex_rl && uv run --locked python -m unirex_rl.emotion_replay no --no-video --device cpu --output ./validation_replay)
(cd unirex_deploy && .venv/bin/python -m unittest discover -s tests)
(cd unirex_deploy && .venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check)
```

停止、串口通信超时、姿态和校准的实机验收按 [部署验收](docs/deployment.md) 执行。验证结论仅适用于上述基准。
