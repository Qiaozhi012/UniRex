# 贡献指南 · Contributing

提交缺陷时提供任务或策略包名称、模型版本、运行环境、最小复现步骤和脱敏日志。模型变更须说明关节名、局部轴向、零点、HOME、限位和既有策略的兼容情况。部署变更须记录离线检查和实机验收范围。

Keep code changes focused. For policy changes, report the model snapshot, observation and action contract, seed and checkpoint hash. Document changes to coordinate conventions or calibration together with the affected bundles.

```bash
(cd unirex_rl && uv run --locked python -m unittest discover -s tests)
(cd unirex_deploy && .venv/bin/python -m unittest discover -s tests)
```

[开发者指南](docs/developer-guide.md) · [验证报告](VALIDATION_REPORT.md)
