# V1.0 发布检查表

| 验收项 | 文件路径 | 优先级 | 状态 | 已验证 | 人工 | 阻塞发布 |
|---|---|---|---|---|---|---|
| 工程审查和候选分支 | OPEN_SOURCE_AUDIT.md、OPEN_SOURCE_PLAN.md | P0 | 完成 | 是 | 否 | 否 |
| 双语 README、用户路线及官网七栏目 | README.md、README_CN.md、docs/website/ | P0 | 候选稿完成 | 本地链接已检查 | 官网定稿 | 是，待官方链接和发布审批 |
| 最终 BOM、CAD、结构编号和制造参数 | hardware/ | P0 | 模板与索引完成 | 待实物核对 | 是 | 是 |
| 装配说明和线束图 | assembly/、hardware/electrical/ | P0 | 框架完成 | 待实物核对 | 是 | 是 |
| 关节映射和模型加载 | docs/robot-model.md、VALIDATION_REPORT.md | P0 | 离线完成 | 是 | 本机校准 | 实机部分待验收 |
| 训练入口与导出 | docs/training.md、unirex_rl/ | P0 | 基准权重与 CPU 导出已验证 | 部分，完整训练未重跑 | 权重定版 | 是 |
| ONNX 部署与系统配置 | unirex_deploy/、docs/deployment.md | P0 | 离线检查完成 | 部分，Radxa 安装未重跑 | 是 | 是 |
| 固件、改 ID、急停和故障测试 | docs/deployment.md、MANUAL_TODO.md | P0 | 等待板型及固件确认 | 否 | 是 | 是 |
| 许可证与转发范围 | THIRD_PARTY_NOTICES.md | P0 | 现有提示已汇总 | 待审批 | 是 | 是 |
| 演示和拍摄 | MEDIA_CHECKLIST.md | P1 | 已有仿真演示 | 仓库文件可读 | 拍摄正式素材 | 否 |
| 第二仿真器闭环验证 | sim2sim/README.md | P2 | 已记录要求 | 否 | 视工具链而定 | 否 |

[P0 人工待办](MANUAL_TODO.md) · [离线验证结果](VALIDATION_REPORT.md)
