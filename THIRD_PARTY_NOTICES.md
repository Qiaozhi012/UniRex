# 第三方组件 · Third-Party Notices

| 组件 / Component | 使用范围与来源 / Scope and source | 许可状态 / License status |
|---|---|---|
| 本地训练和部署代码 | 两子模块已有许可证文本。 [unirex_rl](unirex_rl/LICENSE) · [unirex_deploy](unirex_deploy/LICENSE) | 子模块保留 Apache-2.0 文本。整库许可待批准 |
| mjlab、MuJoCo、Warp、PyTorch、ONNX Runtime、RSL-RL | 环境、仿真、张量计算、PPO 和推理。依赖版本和来源见 [uv.lock](unirex_rl/uv.lock) | 安装依赖时适用各上游条款，若重新分发需核验 |
| BAM | 执行器摩擦模型。Git 版本锁在 uv.lock。 [Rhoban/bam](https://github.com/Rhoban/bam) | 依赖许可与拟合数据来源随发布范围复核 |
| MicroDuck 情绪动作 | 上游快照、关键帧、声音、视频及工具。 [快照说明](unirex_rl/MICRODUCK_EMOTIONS.md) | 数据集元数据标注 Apache-2.0。媒体和工具的转发范围待负责人确认 |
| S288/UniArmL1 通信和既有任务迁移 | 串口接口、历史部署工具及任务实现。 [驱动目录](unirex_deploy/robot_control/arm) | 逐文件确认衍生来源及上游署名 |
| ROS 模型导出 | package.xml 声明 BSD，具体条款和原始作者随 CAD 版本确认 | 待核对对应许可证文本 |
| CAD、演示及照片 | 结构文件、机器人描述及素材 | 作者、版本、可再分发范围待确认 |

The candidate preserves the existing module notices. Repository-wide licensing and redistribution of derivative code, CAD and media are subject to project approval.
